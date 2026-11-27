# Performance Nutrition Signal Harvest

**A weekly research habit, with the searching done for you.**

Hi from Alfie 👋 I built Signal Harvest to help you spot useful developments in performance nutrition without spending hours searching. This open-source version helps you choose your sources, gather evidence and keep a readable weekly brief on your own laptop.

It runs as a **Codex skill**. Codex reviews and explains the evidence; a small Python helper collects candidates and saves the HTML archive. It is not an unattended news classifier or a hosted service.

## Start here — no coding experience needed

1. Download this repository using **Code → Download ZIP**, then extract it. Keep the whole folder, including the hidden `.agents` folder. Alternatively, clone it with Git.
2. Open the extracted folder as a project in **Codex desktop**. Start a new chat in that project.
3. Paste: **“Use $pn-signal-harvest to help me get set up. Start with the welcome walkthrough.”**
4. Follow the chat. It helps you check Python, connect your own Firecrawl account, choose sources and create a local findings folder.

If Codex does not discover the skill, ask: “Read `.agents/skills/pn-signal-harvest/SKILL.md` in this project and guide me through setup.” Restart the project chat after installing. No system-wide installation is required. For other skill-capable apps, copy the entire skill folder into that app's documented skills location; scheduling and discovery differ between apps and are not tested here.

### What you need

- Codex with local file and command access, and Python **3.10+** ([download Python](https://www.python.org/downloads/)). Windows users can use `py -3` where the examples say `python3`.
- Your own [Firecrawl account](https://www.firecrawl.dev/) and API key from its dashboard. Live searches use your credits; check your plan before running. No OpenAI API key is needed by these scripts; your Codex plan is separate.
- An internet connection for harvesting. Saved HTML briefs open offline.

**Never paste an API key into chat or a GitHub issue.** The walkthrough opens a local terminal where you enter it privately. Keys stay in your findings folder, outside this repository. An environment variable is also supported. The credential file is plain text on disk, not a vault; use a private local folder and your device's normal access protections.

## What you get

- A friendly, step-by-step chat setup.
- Editable search queries covering research, products, safety, jobs and practitioner insight.
- A rolling seven-day evidence window, explicit scores and source links.
- A dated HTML brief and an archive homepage. No web server, newsletter account, Slack, Notion or Obsidian required.
- Honest coverage reporting: quiet searches, failed pages and unverified dates remain visible.

The default sources and exact queries are in [the source catalogue](.agents/skills/pn-signal-harvest/references/sources.json). Search is discovery, not exhaustive monitoring. LinkedIn and Instagram feeds are **not** collected; public job-search results provide only partial coverage. Certification claims must be checked against the exact product or batch. Research summaries are evidence notes, not individual clinical advice.

## Local commands

Run from the repository folder. The chat can run everything except entering your secret.

```sh
python3 .agents/skills/pn-signal-harvest/scripts/harvest.py init --folder "~/Documents/Signal Harvest"
python3 .agents/skills/pn-signal-harvest/scripts/harvest.py key --folder "~/Documents/Signal Harvest"
python3 .agents/skills/pn-signal-harvest/scripts/harvest.py sources --folder "~/Documents/Signal Harvest"
python3 .agents/skills/pn-signal-harvest/scripts/harvest.py collect --folder "~/Documents/Signal Harvest" --max-queries 1
```

Then ask Codex to review the candidates using the skill and render the brief. `collect` deliberately does not turn unverified search results into findings. The default full run is capped at eight queries with five results per query. It uses search with page extraction; costs depend on Firecrawl's current pricing. Errors are not automatically retried.

To preview the design without credentials or network calls:

```sh
python3 .agents/skills/pn-signal-harvest/scripts/harvest.py demo --folder "~/Documents/Signal Harvest Preview"
```

Open the printed `index.html` path in your browser. Demo findings are clearly fictional and stored separately from live briefs.

## Your folder

```text
Signal Harvest/
  config.json          your source choices, audience and watchlist
  .env                 optional local Firecrawl credential; never share
  candidates/          dated raw search snapshots
  reviewed/            evidence reviewed by your agent
  briefs/              dated HTML briefs and structured findings
  index.html           archive homepage
```

Raw snapshots can contain third-party text and personal information from public pages. Keep them local. Do not commit your findings folder. Only search queries and requested URLs go to Firecrawl; the helper does not upload your local archive. Codex reads selected findings to perform the review under your app's data settings.

## Make it weekly

After a successful first brief, ask Codex: **“Schedule $pn-signal-harvest weekly for this project.”** The walkthrough asks your day, time and timezone, confirms the output folder, and uses the app's scheduler if available. Scheduling is optional and is not silently enabled by installation. Local runs require the host app's documented availability conditions; keep your laptop awake, online and the app available at the scheduled time. Verify the first scheduled run. See [the scheduling guide](.agents/skills/pn-signal-harvest/references/scheduling.md).

## Development and checks

```sh
python3 -m unittest discover -s tests -v
```

No third-party Python packages are required. Tests use fake API responses and temporary folders; they spend no credits. Live Firecrawl access must be smoke-tested with the user's own account during onboarding.

Based on the signal-harvesting method developed by Alfie Gordon. Distributed under the [MIT licence](LICENSE). Contributions should include no credentials, private findings, personal account IDs or environment-specific paths.

Setup references: [Codex skills](https://developers.openai.com/codex/skills) · [Firecrawl search](https://docs.firecrawl.dev/features/search).
