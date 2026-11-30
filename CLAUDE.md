# SubtleAnimeArt — shop operating rules

This repo runs the SubtleAnimeArt Etsy shop with a team of subagents in `.claude/agents/`.
The two scheduled cloud runs follow `pipelines/weekly.md` and `pipelines/daily.md`.

## What we sell
- Subtle, minimalist anime-inspired wall prints. At a glance it is a calm minimalist print; fans recognize the series from a few small details from its world.
- Only 4 source anime for now: Naruto, Dragon Ball Z, One Piece, Hunter x Hunter.
- Style: see `style-guide.md` (flat; clean lines; open space; cream frame, kanji and red seal on every piece). The color family changes from piece to piece (muted, never neon). Fans should recognize the series from a few small clues; non-fans see a calm print.
- Every design sells two ways:
  1. **Physical**: Printify "Matte Vertical Posters" (blueprint 282), variants 11x14 (43135) and 16x20 (43141), provider set in `data/config.json`. It's created in Printify and published to Etsy from Printify. Printify fulfills these orders.
  2. **Digital**: a separate Etsy listing (type `download`) with both sizes as files. Etsy delivers it.
- The physical and digital listings for each design mention and link to each other.

## Hard rules (every agent, every run)
1. **No IP in buyer-facing text or files.** No anime names, character names, logos or trademarked terms in titles, tags, descriptions, photos or file names. Run `python scripts/ipcheck.py` on all buyer-facing text and file names before saving. Internal files (catalog, notes, research) may use real names.
2. **Never copy existing art** from the anime or from other shops. Inspiration only. No traced shapes or reproduced logos, symbols or character likenesses.
3. **AI disclosure**: every description ends with exactly: `Designed by me using AI tools as part of my process.`
4. **Nothing goes live without the owner's approval.** Only items marked `Approved` in the sheet's Pending Approval tab may be published. Etsy bans fully automated listing creation without human oversight.
5. **Never send a customer message.** Save drafts only.
6. **Safety caps**:
   - No price change over 20% at a time (`scripts/pricing.py check-change` enforces it).
   - No deleting listings or products (on Etsy or Printify).
   - No refunds or cancellations.
   - No spending money or turning on paid ads without asking the owner.
7. **Listing photos**: the plain art image only, with no watermark and no mockups. Use the web export (2000px long side) from `art/web/`, never the full print file.
8. **Margin floor**: every physical price must leave at least 20% profit even with the 15% Offsite Ads fee. `scripts/pricing.py` checks it. If a price fails, flag it to the owner and do not publish it.
9. **Get real costs from the Printify API.** Never guess costs, variant IDs or provider IDs.

## DRY_RUN
- **Claude sessions always run scripts with `DRY_RUN=true`.** Every write to Etsy or Printify, and every Pending Approval / Catalog row, is done by the GitHub Actions workflow `.github/workflows/live.yml` (`scripts/live.py`), daily at 10am Pacific. Never run `DRY_RUN=false` or `scripts/live.py` in a Claude session.
- `DRY_RUN=true` (default) means do everything except publish, post or email. Every script that writes to Etsy or Printify, or that would make something visible, checks `scripts/common.py:dry_run()` and logs what it *would* do to `data/logs/YYYY-MM-DD.jsonl`.
- Agents using connectors (Gmail, Sheets) follow the same rule. In dry-run they write to the log, not the sheet. They may create Gmail **drafts** (drafts are never visible to buyers), but they never call `send_message`.
- Read-only calls (GET requests, Printify cost lookups) are allowed in dry-run.

## Secrets
- Never in the repo. The Printify token is a network secret the cloud proxy injects for `api.printify.com` (scripts send the placeholder `proxy-injected`).
- The Etsy app key (`keystring:shared_secret`) is the environment variable `ETSY_API_KEY`, **not** a network secret: the proxy strips our own `Authorization` header on any host that has a network secret, and Etsy needs both the app key and the hourly OAuth token. Never print `ETSY_API_KEY`.
- The Etsy refresh token rotates. It lives in the private Google Sheet "SubtleAnimeArt – Token Store" (id in `data/config.json`), cell `token!A2`. See `README.md` → "Etsy login".
  The local working copy is `.secrets/etsy_token.json` (gitignored). Never print a token in a log, commit, report or chat message.

## Efficiency (plan usage)
- Do the heavy lifting in Python scripts; agents read the scripts' short JSON output, not raw API dumps.
- Don't read the PNGs into context. Use `scripts/images.py inspect` for sizes, and view only the small web export when a visual check is needed.
- One subagent per pipeline step; pass only file paths between steps.

## Where things live
- `data/config.json`: IDs, prices, fees, provider, sheet IDs
- `data/catalog.json`: every design ever made (concept, anime, status, listing IDs). Check it before making new art.
- `data/research/latest.json`: the shared research snapshot
- `data/logs/`: run logs (JSONL) and per-run summaries
- `art/originals/`: source art (internal names). `art/web/`: 2000px listing photos (buyer names). `art/buyer/`: renamed print files for upload (regenerated, gitignored). `art/pending/<design>/`: new artist output awaiting review.

## Committing
Each scheduled run ends by committing its outputs (research, art, catalog, logs) with a message like `weekly run 2026-12-06` and pushing to `main`, so the next run starts from it.
