# Weekly run: Sunday 8:00 am Pacific

Prompt for the weekly cloud scheduled task. Read `CLAUDE.md`, then do `pipelines/_setup.md` → Start.
Run each step as its own subagent (Agent tool with the named `subagent_type`). Pass file paths, not contents.
If a step fails, log it, keep going with the rest, and put the failure in the report.

1. **researcher**: market scan + our stats → `data/research/<date>.md`, `data/research/latest.json`.
2. **artist**: 2 new designs in `art/pending/` (it checks `artist.start_after` itself and skips launch week).
3. **store-manager**: review `art/pending/*`.
   - Rejections with `redo_allowed: true` → run **artist** again for just those slugs, with the reason, then **store-manager** again for just those. (One redo max.)
   - Price the approved pieces.
4. **listing-creator**: copy, Printify product (saved, not published), Etsy digital draft, Pending Approval rows, then the weekly tune-up of live listings.
5. **store-manager**: write the weekly report → `data/logs/weekly-<date>.md`; update the *Weekly Summary* tab (one row: Week, Orders, Revenue, Profit, Margin %, Best, Worst, Waiting for approval, Suggestions).
6. **Weekly email** to `REPORT_EMAIL` (Gmail connector):
   - Subject: `SubtleAnimeArt weekly – <date>: $<revenue> revenue, <n> waiting for you`
   - HTML, short: sales / revenue / profit / margin, best and worst listing, pieces waiting for approval **with their web images inline** (attach `art/pending/<slug>/<Buyer>_web.jpg` as inline attachments), top 3 suggestions, **"What the agents learned this week"** (the `data/learnings.md` entries from the last 7 days, 1 line each: what was learned, what changed; skip the section if empty), a link to the Shop Tracker sheet.
   - In DRY_RUN: create it as a Gmail **draft** instead of sending, and log `would("gmail.send", ...)`.

Finish with `pipelines/_setup.md` → Finish.
Budget: keep the whole run lean. Scripts do the work, agents read summaries, and no PNG is read except the web JPGs being reviewed.
