# A friendly first run

Start with this welcome, in the chat, not just in a file:

> Hi from Alfie 👋
>
> I built Signal Harvest to help you keep up with performance nutrition—spotting useful research, product launches and industry developments without spending hours searching.
>
> I'll help you install the skill, connect your own Firecrawl account, choose the sources you want to follow, and set up a folder on your laptop.
>
> Your findings will become a weekly HTML brief you can open in your browser, with links to the original sources and an explanation of why each finding matters. Previous briefs will stay in your folder so you can revisit them.
>
> You'll use your own accounts and credentials. None of mine are included.
>
> Let's get you set up. Are you using Codex or Claude, and are you on Mac or Windows?

If their OS/app is already known, acknowledge it and move to the next relevant question. In Claude Code, use `/pn-signal-harvest`; in Codex, use `$pn-signal-harvest`. Do not send Claude users to Codex. Speak as the setup assistant after this attributed welcome; do not impersonate Alfie in subsequent conversation.

## Walkthrough

1. **Skill installation.** Explain that the downloaded project includes the skill in `.agents/skills/pn-signal-harvest`. For Claude Code, the project also includes a native adapter in `.claude/skills/pn-signal-harvest`; keep the entire repository. Open the extracted project in the chosen app and start a fresh chat if it was just installed. In Cowork, first verify local Python execution, folder access and Firecrawl network access; a cloud path is not automatically the laptop path. If these are unavailable, explain the limitation and offer Claude Code rather than claiming setup is complete. If invocation fails, read the skill file explicitly. Do not require a global install. Check Python 3.10+ using `python3 --version` on Mac or `py -3 --version` on Windows; if missing, guide to python.org and wait for installation. No pip packages required.
2. **Make it theirs.** Ask who the brief is for, their region, and which topics/brands matter. Offer sports practitioners as the starting audience and the included five lanes as defaults. Do not silently copy Alfie's watchlist.
3. **Choose a folder.** Suggest `Documents/Signal Harvest` under their own home directory, outside the code repository. Resolve it on their machine. Explain this holds both findings and an optional local credential file. Avoid shared/cloud-synced folders by default. Run `init --folder <absolute-path>`. Save `{ "folder": "<absolute-path>" }` in ignored `signal-harvest.local.json` in the project, so the chat can resume. Update `config.json` with their audience, region, watchlist and source choices. Re-running init preserves files.
4. **Show the sources.** Run `sources` and explain the five lanes in plain language. Show actual domains and exact queries, including broad web searches. Let the user enable/disable and edit them in `config.json`. Explain the eight-query/five-result budget, seven-day discovery filter and limits: search indexing is incomplete, direct social feeds are absent, pages may be blocked. Changes to region should also be reflected in relevant queries, not just the profile field.
5. **Connect Firecrawl.** Link to https://www.firecrawl.dev/ and guide them to their account dashboard's API keys. Explain paid usage without quoting unverified prices. Offer the connected Firecrawl integration for manual verification if present, but the bundled collector needs their local API key. Open a local terminal and give `python3 <script> key --folder <path>` (Windows: `py -3`). The user types the key into a hidden prompt themselves. Never ask them to paste it in chat; never inspect the credential file. Environment variable `FIRECRAWL_API_KEY` is an alternative for users who already manage secrets. Do not put keys in scheduler prompts, command arguments, screenshots or repository files.
6. **First small run.** Explain it consumes credits; ask whether they want the one-query live check or the free offline demo first. With their choice, run `collect --max-queries 1` or `demo`. A successful collection response verifies connectivity, not factual quality. If authentication/credits/network fail, report the safe error and guide them to their account; do not repeatedly retry. Then follow the evidence review and render workflow in SKILL.md. The one-query check must label remaining queries as skipped.
7. **Open the brief.** Show the HTML file and archive homepage. Explain the evidence links, scoring, date window and coverage report. For a demo, explicitly say all example content is fictional. Offer a full live run if only the demo or one-query check has run.
8. **Weekly rhythm.** Once the first live brief works, offer optional weekly scheduling. Ask the day, time and timezone only if they want it. Use scheduling.md. End with their folder path, how to invoke the next harvest and whether a schedule actually exists.
