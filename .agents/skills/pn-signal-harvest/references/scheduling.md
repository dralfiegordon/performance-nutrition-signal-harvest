# Optional weekly scheduling

Schedule only after the user requests it and setup has completed. Confirm day, local time, timezone, project and findings folder. Use the host app's supported automation tool when present. Inspect existing schedules to avoid duplicates; never modify unrelated schedules. If the app lacks scheduling, say so and provide the manual invocation instead of claiming it is automated.

Suggested recurring prompt (replace folder with the user's local absolute path, never a secret):

> Use the pn-signal-harvest skill from this project. Read the configuration in [findings folder]. Collect within its configured query budget, verify and score only evidence dated in the last seven calendar dates, deduplicate against the saved briefs and decisions, and save the new HTML brief and archive index there. Include every source's coverage status, including failures and skipped lanes. Report the strongest finding, coverage gaps and the local HTML path. Do not publish or send the brief elsewhere. Never print credentials.

The Python collector alone does not produce an editorial brief; the scheduled agent must perform evidence review and rendering. This repository does not install a background service. Local scheduling depends on the app and laptop being available; explain the host's requirements and verify the first run. For missed runs, invoke a current seven-day harvest; do not silently present older catch-up material as this week's news.
