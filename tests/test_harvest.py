import copy
from datetime import date, timedelta
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / '.agents/skills/pn-signal-harvest/scripts/harvest.py'
spec = importlib.util.spec_from_file_location('harvest', SCRIPT)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)


class HarvestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / 'findings'
        h.init(self.folder)
        self.cfg = h.config(self.folder)

    def brief(self):
        rows = [dict(id=s['id'],lane=s['lane'],query=s['query'],status='ok',count=1,note='Test fixture.') for s in self.cfg['sources']]
        rows.append(dict(id='social-feeds',lane='Social feeds',query='Not configured',status='disabled',count=0,note='Not collected.'))
        return dict(run_date=str(date.today()),summary='Test summary.',coverage=rows,rejections=[],findings=[dict(
            title='Test finding', url='https://example.org/story?utm_source=test', published_date=str(date.today()),
            date_evidence='Original dated announcement.',status_code=200,event_key='test-event',lane='Research',
            summary='A test finding.',why_it_matters='Relevant to practice.',evidence='Evidence.',caveats='Test only.',
            score=8,score_reason='Four criteria awarded.')])

    def test_freshness_and_failed_pages(self):
        data = self.brief()
        base = data['findings'][0]
        for n, (offset, status) in enumerate([(7,200),(-1,200),(0,403),(6,200)]):
            item = dict(base, published_date=str(date.today()-timedelta(days=offset)),status_code=status,
                        event_key=f'event-{n}',url=f'https://example.org/{n}')
            data['findings'].append(item)
        out = h.render(self.folder,data)
        saved = h.read(out.with_suffix('.json'))
        self.assertEqual(len(saved['findings']),2)
        self.assertEqual(len(saved['rejections']),3)

    def test_dedup_and_genuine_development(self):
        data = self.brief()
        h.render(self.folder,copy.deepcopy(data))
        out = h.render(self.folder,copy.deepcopy(data))
        self.assertEqual(h.read(out.with_suffix('.json'))['findings'],[])
        data['findings'][0].update(event_key='test-event-update',development='New evidence released.')
        out = h.render(self.folder,data)
        self.assertEqual(len(h.read(out.with_suffix('.json'))['findings']),1)

    def test_html_escapes_untrusted_text_and_rejects_script_links(self):
        data = self.brief()
        data['findings'][0]['title']='<script>alert(1)</script>'
        out = h.render(self.folder,data)
        self.assertNotIn('<script>',out.read_text())
        self.assertIn('&lt;script&gt;',out.read_text())
        data['findings'][0]['url']='javascript:alert(1)'
        with self.assertRaises(ValueError): h.render(self.folder,data)

    def test_coverage_cannot_be_omitted_or_rewritten(self):
        data = self.brief()
        data['coverage'].pop()
        with self.assertRaises(ValueError): h.render(self.folder,data)
        data = self.brief()
        data['coverage'][0]['query']='Different search'
        with self.assertRaises(ValueError): h.render(self.folder,data)

    def test_init_preserves_preferences_and_rejects_checkout(self):
        cfg = h.config(self.folder)
        cfg['audience']='My audience'
        h.write(self.folder/'config.json',cfg)
        h.init(self.folder)
        self.assertEqual(h.config(self.folder)['audience'],'My audience')
        (self.folder/'.git').mkdir()
        with self.assertRaises(ValueError): h.init(self.folder/'nested')

    def test_collection_budget_and_failure_evidence(self):
        response = {'web':[{'title':'Bad extraction','url':'https://example.org/bad',
                           'markdown':'Invented extraction','metadata':{'statusCode':403}}]}
        with patch.object(h,'get_key',return_value='test-placeholder'), patch.object(h,'api',return_value=response) as api:
            out = h.collect(self.folder,1)
        saved = h.read(out)
        self.assertEqual(api.call_count,1)
        self.assertEqual(saved['candidates'][0]['markdown'],'')
        self.assertEqual(saved['coverage'][0]['status'],'partial')
        self.assertEqual(saved['coverage'][1]['status'],'skipped')

    def test_all_failed_keeps_health_and_reports_failure(self):
        with patch.object(h,'get_key',return_value='test-placeholder'), patch.object(h,'api',side_effect=ValueError('HTTP 401')):
            with self.assertRaises(ValueError): h.collect(self.folder,1)
        snapshot = h.read(next((self.folder/'candidates').glob('*.json')))
        self.assertEqual(snapshot['coverage'][0]['status'],'failed')
        self.assertEqual(snapshot['candidates'],[])

    def test_demo_is_isolated(self):
        h.demo(self.folder)
        self.assertEqual(list((self.folder/'briefs').glob('*.json')),[])
        output = next((self.folder/'demo-preview/briefs').glob('*.html'))
        self.assertIn('DEMO — fictional',output.read_text())

if __name__ == '__main__':
    unittest.main()
