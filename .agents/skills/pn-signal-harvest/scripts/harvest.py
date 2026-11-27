#!/usr/bin/env python3
"""Local Signal Harvest helper. Python 3.10+, standard library only."""
import argparse
from datetime import date, datetime, timedelta, timezone
import getpass
import html
import json
import os
from pathlib import Path
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
STATES = {'ok', 'partial', 'failed', 'disabled', 'skipped'}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, data):
    """Atomic file replacement; never truncate an existing brief on failure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.writing-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def init(folder):
    # Keep personal data out of any checkout, including global skill installs.
    if any((p / '.git').exists() for p in [folder, *folder.parents]):
        raise ValueError('Choose a findings folder outside any Git repository.')
    if any((p / '.agents/skills/pn-signal-harvest/scripts/harvest.py').resolve() == Path(__file__).resolve()
           for p in [folder, *folder.parents]):
        raise ValueError('Choose a findings folder outside the downloaded project.')
    if folder == HERE or HERE in folder.parents or folder in HERE.parents:
        raise ValueError('Choose a separate findings folder, outside the installed project.')
    folder.mkdir(parents=True, exist_ok=True)
    for name in ('candidates', 'reviewed', 'briefs'):
        (folder / name).mkdir(exist_ok=True)
    if not (folder / 'config.json').exists():
        write(folder / 'config.json', read(HERE.parent / 'references/sources.json'))
    if not (folder / '.gitignore').exists():
        write(folder / '.gitignore', '*\n')
    rebuild_index(folder)
    return folder / 'index.html'


def config(folder):
    value = read(folder / 'config.json')
    sources = value['sources']
    ids = [s['id'] for s in sources]
    if len(ids) != len(set(ids)) or 'social-feeds' in ids:
        raise ValueError('Source IDs must be unique and cannot use social-feeds.')
    for source in sources:
        if not all(isinstance(source.get(k), str) and source[k].strip() for k in ('id', 'lane', 'query')):
            raise ValueError('Each source needs an id, lane and query.')
        if not isinstance(source.get('enabled'), bool):
            raise ValueError('Each source needs an enabled boolean.')
    return value


def key(folder):
    if not sys.stdin.isatty():
        raise ValueError('Run key in your own interactive terminal; never pass secrets through chat.')
    config(folder)
    secret = getpass.getpass('Your Firecrawl API key (hidden): ').strip()
    if not secret or any(c.isspace() for c in secret):
        raise ValueError('The key must be nonempty and contain no whitespace.')
    target = folder / '.env'
    if target.exists():
        answer = input('Replace the existing local key? [y/N] ').strip().lower()
        if answer != 'y':
            return
    write(target, 'FIRECRAWL_API_KEY=' + secret + '\n')
    target.chmod(0o600)
    print('Saved locally. The key was not printed. Windows users: keep this folder private to your account.')


def get_key(folder):
    secret = os.environ.get('FIRECRAWL_API_KEY', '').strip()
    if not secret and (folder / '.env').exists():
        for line in (folder / '.env').read_text(encoding='utf-8').splitlines():
            if line.startswith('FIRECRAWL_API_KEY='):
                secret = line.partition('=')[2].strip()
                break
    if not secret:
        raise ValueError('Firecrawl key missing. Use the private key command or FIRECRAWL_API_KEY.')
    return secret


def api(folder, endpoint, payload):
    req = urllib.request.Request('https://api.firecrawl.dev/v2/' + endpoint,
        data=json.dumps(payload).encode(), headers={'Authorization': 'Bearer ' + get_key(folder),
                                                  'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            value = json.load(response)
    except urllib.error.HTTPError as exc:
        # Never print response bodies or request headers: they may echo credentials.
        raise ValueError(f'Firecrawl HTTP {exc.code}; check account, credits or rate limits. No automatic retry.') from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise ValueError('Firecrawl network/response failure. No automatic retry.') from None
    if value.get('success') is not True:
        raise ValueError('Firecrawl did not report success. Check the dashboard; no automatic retry.')
    return value.get('data')


def canonical(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ('http', 'https') or not parts.hostname or parts.username or parts.password:
        raise ValueError('Source links must be HTTP(S) URLs without embedded credentials.')
    params = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
              if not k.lower().startswith('utm_') and k.lower() not in ('fbclid', 'gclid')]
    return urllib.parse.urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path,
                                   urllib.parse.urlencode(params), ''))


def collect(folder, maximum=None):
    cfg = config(folder)
    get_key(folder)  # Fail before writing a misleading empty collection.
    maximum = maximum if maximum is not None else cfg.get('max_queries', 8)
    limit = cfg.get('results_per_query', 5)
    if type(maximum) is not int or not 1 <= maximum <= 20 or type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError('Use 1–20 queries and 1–10 results per query.')
    now = datetime.now(timezone.utc)
    result = {'collected_at': now.isoformat(), 'run_date': date.today().isoformat(),
              'candidates': [], 'coverage': []}
    used = 0
    for source in cfg['sources']:
        row = {k: source[k] for k in ('id', 'lane', 'query')}
        row.update(count=0, status='disabled', note='Disabled in your configuration.')
        if source['enabled'] and used >= maximum:
            row.update(status='skipped', note='Outside this run’s query budget.')
        elif source['enabled']:
            used += 1
            try:
                data = api(folder, 'search', {'query': source['query'], 'limit': limit,
                    'tbs': 'qdr:w', 'scrapeOptions': {'formats': ['markdown']}})
                if not isinstance(data, dict) or not isinstance(data.get('web'), list):
                    raise ValueError('Unexpected Firecrawl search shape; expected data.web. No findings inferred.')
                items = data['web']
                failed = 0
                for item in items:
                    meta = item.get('metadata') or {}
                    status = meta.get('statusCode')
                    usable = type(status) is int and 200 <= status < 300 and bool(item.get('markdown'))
                    failed += not usable
                    result['candidates'].append({'source_id': source['id'], 'query': source['query'],
                        'title': item.get('title', ''), 'url': item.get('url', ''),
                        'status_code': status, 'metadata': meta,
                        'markdown': item.get('markdown', '') if usable else '',
                        'evidence_status': 'needs_date_and_editorial_review' if usable else 'unverified_or_failed_page'})
                row.update(status='partial' if failed else 'ok', count=len(items),
                           note=f'{failed} page extractions missing/failed; verify separately.' if failed else 'Search succeeded. Dates and claims still require review.')
            except ValueError as exc:
                row.update(status='failed', note=str(exc))
        result['coverage'].append(row)
    result['coverage'].append({'id':'social-feeds', 'lane':'Social feeds', 'query':'Not configured',
                              'status':'disabled', 'count':0, 'note':'LinkedIn and Instagram feeds are not collected.'})
    output = folder / 'candidates' / (now.strftime('%Y-%m-%dT%H%M%S-%f') + '.json')
    write(output, result)
    print(output)
    if all(r['status'] in ('failed', 'skipped', 'disabled') for r in result['coverage']):
        raise ValueError('No search completed successfully. Coverage saved; do not claim a successful harvest.')
    return output


def scrape(folder, url):
    url = canonical(url)
    data = api(folder, 'scrape', {'url':url, 'formats':['markdown']})
    if not isinstance(data, dict):
        raise ValueError('Unexpected scrape response.')
    status = (data.get('metadata') or {}).get('statusCode')
    if type(status) is not int or not 200 <= status < 300 or not data.get('markdown'):
        raise ValueError('Source page failed or lacks a verified HTTP status/content; extraction discarded.')
    output = folder / 'candidates' / ('evidence-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S-%f') + '.json')
    write(output, {'url':url, 'data':data})
    print(output)


CSS = '''*{box-sizing:border-box}body{margin:0;background:#f4f3ef;color:#202a2a;font:17px/1.65 system-ui,sans-serif}main{max-width:1050px;margin:auto;padding:56px 26px}header{border-top:5px solid #306b58;padding-top:28px;margin-bottom:38px}h1{font-size:clamp(2.1rem,5vw,3.8rem);line-height:1.1;letter-spacing:-.045em;margin:16px 0}h2{margin-top:42px;line-height:1.25}h3{font-size:1.4rem;line-height:1.3;margin:12px 0}a{color:#245d4c;text-underline-offset:3px}article,.panel{background:#fff;border:1px solid #dce1db;border-radius:14px;padding:26px;margin:18px 0}.eyebrow,.tag{font-size:12px;font-weight:750;letter-spacing:.09em;text-transform:uppercase}.tag{display:inline-block;color:#245d4c;background:#e8f0e9;padding:5px 10px;border-radius:5px}.muted{color:#556462}p{max-width:78ch}.lead{font-size:1.15rem}dl{display:grid;grid-template-columns:150px 1fr;gap:10px}dt{font-weight:700}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;vertical-align:top;padding:14px 10px;border-bottom:1px solid #dce1db}code{overflow-wrap:anywhere;font-size:12px}.table-wrap{overflow-x:auto}footer{margin-top:48px;border-top:1px solid #cdd5cd;padding-top:20px;font-size:14px}.banner{background:#fff0c7;padding:15px;border-radius:8px}@media(max-width:600px){main{padding:28px 16px}article{padding:18px}dl{display:block}dd{margin-bottom:16px}}@media print{body{background:white}main{padding:0}article{break-inside:avoid}a{color:inherit}}'''


def esc(value):
    return html.escape(str(value), quote=True)


def page(title, body):
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>' + esc(title) + '</title><style>' + CSS + '</style></head><body><main>' + body + '<footer>Performance Nutrition Signal Harvest · Created from your local evidence archive · A project by Alfie Gordon</footer></main></body></html>'


def rebuild_index(folder):
    entries = []
    for path in sorted((folder / 'briefs').glob('*.json'), reverse=True):
        brief = read(path)
        entries.append('<article><span class="tag">' + esc(brief['run_date']) + '</span><h2><a href="briefs/' + esc(path.stem) + '.html">Weekly brief</a></h2><p>' + esc(brief['summary']) + '</p><p class="muted">' + str(len(brief['findings'])) + ' verified findings</p></article>')
    body = '<header><div class="eyebrow">Your weekly research habit</div><h1>Performance nutrition.<br>Signals worth your time.</h1><p class="lead">Your local archive of findings, evidence and practical implications.</p></header>'
    body += ''.join(entries) or '<div class="panel"><h2>Your first brief belongs here.</h2><p>Ask your assistant to run the signal harvest. Each completed brief will appear in this archive.</p></div>'
    write(folder / 'index.html', page('Signal Harvest · Your archive', body))


def render(folder, data, demo=False):
    cfg = config(folder)
    run = date.fromisoformat(data['run_date'])
    start = run - timedelta(days=6)
    if run > date.today():
        raise ValueError('Run date cannot be in the future.')
    if not isinstance(data.get('summary'), str) or not data['summary'].strip():
        raise ValueError('A brief needs an honest summary, including if no findings qualify.')
    expected = {s['id']:s for s in cfg['sources']}
    expected['social-feeds'] = {'query':'Not configured'}
    coverage = data.get('coverage', [])
    if len(coverage) != len(expected) or {r['id'] for r in coverage} != set(expected):
        raise ValueError('Coverage must include every configured source exactly once, plus social-feeds.')
    for row in coverage:
        if row['status'] not in STATES or type(row['count']) is not int or row['count'] < 0:
            raise ValueError('Invalid coverage status or count.')
        if row['query'] != expected[row['id']]['query']:
            raise ValueError('Coverage must preserve the configured query.')
    keys, urls = set(cfg.get('rejected_event_keys', [])), set()
    for old in (folder / 'briefs').glob('*.json'):
        for item in read(old)['findings']:
            keys.add(item['event_key'])
            urls.add(canonical(item['url']))
    kept = []
    rejected = list(data.get('rejections', []))
    for item in data['findings']:
        for field in ('title','url','published_date','date_evidence','event_key','lane','summary',
                      'why_it_matters','evidence','caveats','score_reason'):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError('Finding needs nonempty ' + field)
        published = date.fromisoformat(item['published_date'])
        url = canonical(item['url'])
        score, status = item['score'], item['status_code']
        if type(score) is not int or not -2 <= score <= 12 or type(status) is not int:
            raise ValueError('Invalid finding score or HTTP status.')
        reason = None
        if not start <= published <= run:
            reason = 'Publication date outside the seven-day window.'
        elif not 200 <= status < 300:
            reason = 'Source page did not return success.'
        elif score < 4:
            reason = 'Below the minimum relevance score.'
        elif item['event_key'] in keys or (url in urls and not str(item.get('development','')).strip()):
            reason = 'Previously covered/rejected event or repeated URL without a new development.'
        if reason:
            rejected.append({'title':item['title'], 'reason':reason})
            continue
        item = dict(item, url=url)
        keys.add(item['event_key'])
        urls.add(url)
        kept.append(item)
    kept.sort(key=lambda item:item['score'], reverse=True)
    cleaned = dict(data, findings=kept, rejections=rejected)
    banner = '<p class="banner">DEMO — fictional examples, not real findings. No API calls were made.</p>' if demo else ''
    body = banner + '<header><div class="eyebrow">Performance nutrition / Weekly brief</div><h1>Signals worth<br>your attention.</h1><p class="muted">' + esc(start) + ' — ' + esc(run) + ' · ' + str(len(kept)) + (' finding' if len(kept) == 1 else ' findings') + '</p><p class="lead">' + esc(data['summary']) + '</p><a href="../index.html">← All weekly briefs</a></header>'
    for label, lo, hi in [('Look at this',8,12),('Worth a look',6,7),('Keep an eye on',4,5)]:
        group = [item for item in kept if lo <= item['score'] <= hi]
        if group:
            body += '<h2>' + label + '</h2>'
        for item in group:
            body += '<article><span class="tag">' + esc(item['lane']) + ' · ' + str(item['score']) + '/12</span><h3>' + esc(item['title']) + '</h3><p>' + esc(item['summary']) + '</p><dl>'
            for title, field in [('Why it matters','why_it_matters'),('Evidence','evidence'),('Keep in mind','caveats'),('Score explained','score_reason'),('Date verified','date_evidence')]:
                body += '<dt>' + title + '</dt><dd>' + esc(item[field]) + '</dd>'
            if item.get('development'):
                body += '<dt>What changed</dt><dd>' + esc(item['development']) + '</dd>'
            body += '</dl><a rel="noreferrer" href="' + esc(item['url']) + '">Read the original source</a><p class="muted">Published ' + esc(item['published_date']) + '</p></article>'
    if not kept:
        body += '<div class="panel"><h2>No verified findings cleared the bar.</h2><p>This may reflect a quiet week or incomplete coverage. See the source report below.</p></div>'
    body += '<h2>Where we looked</h2><p>Search coverage is partial, not a complete view of the industry.</p><div class="table-wrap"><table><thead><tr><th scope="col">Source</th><th scope="col">Status</th><th scope="col">Candidates</th><th scope="col">Exact search & notes</th></tr></thead><tbody>'
    for row in coverage:
        body += '<tr><td>' + esc(row['lane']) + '<br>' + esc(row['id']) + '</td><td>' + esc(row['status']) + '</td><td>' + str(row['count']) + '</td><td><code>' + esc(row['query']) + '</code><br>' + esc(row['note']) + '</td></tr>'
    body += '</tbody></table></div>'
    if rejected:
        body += '<h2>Left out, and why</h2><ul>' + ''.join('<li><strong>' + esc(r['title']) + '</strong> — ' + esc(r['reason']) + '</li>' for r in rejected) + '</ul>'
    stem = str(run) + '-' + datetime.now(timezone.utc).strftime('%H%M%S-%f')
    output = folder / 'briefs' / (stem + '.html')
    write(output, page('Signal Harvest · ' + str(run), body))
    write(output.with_suffix('.json'), cleaned)
    rebuild_index(folder)
    return output


def demo(folder):
    # A separate preview directory cannot pollute the live archive or duplicate memory.
    folder = folder / 'demo-preview'
    init(folder)
    cfg = config(folder)
    coverage = [dict(id=s['id'], lane=s['lane'], query=s['query'], status='skipped', count=0,
                     note='Offline demo; no search was performed.') for s in cfg['sources']]
    coverage.append(dict(id='social-feeds',lane='Social feeds',query='Not configured',status='disabled',count=0,note='Not collected.'))
    item = {'title':'Example: a new fuelling resource for team-sport practitioners',
            'url':'https://example.org/fictional-resource','published_date':str(date.today()),
            'date_evidence':'Fictional date for this layout demonstration.','status_code':200,
            'event_key':'fictional-demo-' + datetime.now().isoformat(), 'development':'Fictional example only.',
            'lane':'Practice','summary':'This is invented sample content showing how a verified finding would appear.',
            'why_it_matters':'A short explanation connects the development to the reader’s work.',
            'evidence':'Real briefs include specific supporting facts and original source links.',
            'caveats':'This example is fictional. It must not be quoted as news.',
            'score':8,'score_reason':'Demonstration score only: timeliness, relevance, practice value and a useful visual.'}
    output = render(folder, {'run_date':str(date.today()),'summary':'DEMO: a preview of your weekly brief. All sample content is fictional.',
                            'findings':[item], 'coverage':coverage, 'rejections':[]}, demo=True)
    print(output)
    print(folder / 'index.html')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['init','key','sources','collect','scrape','render','demo'])
    parser.add_argument('--folder', required=True, help='Private findings folder outside the repository')
    parser.add_argument('--max-queries', type=int)
    parser.add_argument('--input', type=Path)
    parser.add_argument('--url')
    args = parser.parse_args()
    folder = Path(args.folder).expanduser().resolve()
    try:
        if args.command == 'init':
            print(init(folder))
        elif args.command == 'key':
            key(folder)
        elif args.command == 'sources':
            cfg = config(folder)
            print('Audience:', cfg['audience'], '| Region:', cfg['region'])
            for source in cfg['sources']:
                print(f"\n{source['id']} [{source['lane']}] {'ON' if source['enabled'] else 'OFF'}\n{source['query']}\n{source.get('purpose','')}")
        elif args.command == 'collect':
            collect(folder, args.max_queries)
        elif args.command == 'scrape':
            if not args.url:
                parser.error('scrape requires --url')
            scrape(folder, args.url)
        elif args.command == 'render':
            if not args.input:
                parser.error('render requires --input')
            print(render(folder, read(args.input)))
            print(folder / 'index.html')
        else:
            demo(folder)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        # No API response bodies or authentication headers are included in errors.
        print('Unable to complete: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
