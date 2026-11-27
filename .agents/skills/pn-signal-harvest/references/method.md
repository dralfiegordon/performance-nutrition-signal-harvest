# Evidence and editorial method

Collect signals about performance nutrition, not generic wellness stories. Retain a named organisation, person, product, research study or concrete industry event. Discard advertorial, generic SEO lists, animal nutrition, market-size PR and race coverage without nutrition substance. A reseller listing is not proof of a product launch.

## Verify before ranking

- Check the fetched page's actual HTTP status. A generated extraction from an error page is unusable. Missing status is unverified, not success.
- Read the publication/announcement date from the evidence. It must fall within the seven calendar dates ending on the run date. Search's `qdr:w` is discovery only. Undated indexes, update timestamps without a dated event and first-seen monitor dates do not qualify.
- Prefer the primary paper, hiring organisation, manufacturer announcement or official safety notice. Trace secondary claims back where possible. Clearly distinguish company claims, observational findings and controlled research. Never make up prices, numbers, certifications or quotes.
- Certification applies only to the verified product/batch/scope. Brand-owned sources have a commercial interest. Research is not a treatment recommendation.
- A relevant old paper may explain a new event, but it is context rather than a fresh finding.
- Compare existing brief JSON and `config.json` decisions. Canonicalise tracking URLs; cluster multiple sources covering the same event. Never repeat a rejected event. A material new development needs a new event key and `development` explaining what changed, not a new title for the same story.

## Score transparently

Award 0 or the listed weight, with a short reason for each awarded criterion:

| Criterion | Points |
|---|---:|
| Timely decision or development this week | 2 |
| Relevant to the configured audience | 2 |
| Changes practical understanding or action | 2 |
| Useful visual/chart actually present in evidence | 2 |
| Meaningful product or commercial development | 2 |
| Named entity on the user's watchlist | 1 |
| Corroborated by a distinct source about this event | 1 |

Subtract 2 for related coverage within eight weeks (exact duplicates are excluded, not merely penalised). Keep 4–5 as “Keep an eye on”, 6–7 as “Worth a look”, 8+ as “Look at this”. Scores alone are not editorial judgement: reject weak marketing stories even if their raw score is high, recording the reason. No hype, invented certainty or quota of findings. A thin week is useful output.

## Coverage is part of the brief

Every configured query gets `ok`, `partial`, `failed`, `disabled` or `skipped` plus a note and result count. A successful search with no hits is `ok` with zero results; an error is not zero evidence. Include a social-feeds row marked `disabled` because this version does not ingest LinkedIn/Instagram feeds. Do not claim exhaustive coverage of papers, jobs, certifications or brands.
