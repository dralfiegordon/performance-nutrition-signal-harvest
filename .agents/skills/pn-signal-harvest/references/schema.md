# Reviewed brief JSON

Create one file under the user's `reviewed/` folder after reading candidates and verifying evidence. All text is plain text, not HTML. URLs must use HTTPS/HTTP with no embedded credentials. Dates are ISO `YYYY-MM-DD`.

```json
{
  "run_date": "2026-11-27",
  "summary": "A concise evidence-based overview, or a clear explanation of an empty/failed harvest.",
  "findings": [
    {
      "title": "A specific verified development",
      "url": "https://example.org/original-announcement",
      "published_date": "2026-11-26",
      "date_evidence": "The original announcement explicitly states its publication date.",
      "status_code": 200,
      "event_key": "organisation-product-launch-2026-11",
      "development": "",
      "lane": "Products",
      "summary": "A factual paraphrase, no more than 50 words.",
      "why_it_matters": "What the configured audience can learn or do.",
      "evidence": "Specific supporting facts from the fetched page, with attribution.",
      "caveats": "Company claim; independent validation not identified.",
      "score": 6,
      "score_reason": "Timeliness +2; audience relevance +2; practical value +2."
    }
  ],
  "coverage": [
    {"id":"products","lane":"Products","query":"The exact configured query", "status":"ok","count":5,"note":"Five candidates fetched; one verified."}
  ],
  "rejections": [
    {"title":"Undated candidate","reason":"No verifiable publication date."}
  ]
}
```

The example is a schema illustration, not publishable evidence. Coverage must include every configured source ID and an additional `social-feeds` row. Copy collection status faithfully; a failed search cannot become `ok` because another query succeeded. Use `partial` when a successful query's page evidence is incomplete. Preserve exact queries. Include disabled and budget-skipped rows. Counts are fetched candidates, not kept findings.

`event_key` is a stable entity + event identifier, consistent across runs and sources. Renderer excludes duplicate canonical URLs or event keys from saved briefs. A genuine new development on an already-used URL must have a new event key AND a nonempty `development` explanation. Editorial review must also catch same-event paraphrases and alternate URLs; deterministic deduplication cannot establish semantic equivalence.

Renderer rejects malformed dates/statuses/URLs and filters stale, future, low-scoring, failed or duplicate items into the displayed rejection list. It never verifies factual truth itself. The agent must inspect the evidence. Use `scrape --url <url>` to retrieve a primary page if the search extraction is missing/failed. This saves a local evidence JSON file without automatically admitting it as a finding.
