# SubtleAnimeArt shop agents

A team of Claude Code subagents that runs the SubtleAnimeArt Etsy shop from Claude's cloud on two schedules, while your PC is off.

- Rules every agent follows: [`CLAUDE.md`](CLAUDE.md)
- House style: [`style-guide.md`](style-guide.md)
- Agents: [`.claude/agents/`](.claude/agents): researcher, artist, store-manager, listing-creator, order-checker, customer-support
- Schedules: [`pipelines/weekly.md`](pipelines/weekly.md) (Sunday 8am Pacific), [`pipelines/daily.md`](pipelines/daily.md) (7am Pacific)
- Helpers: [`scripts/`](scripts) (Etsy v3, Printify, pricing, images, IP check, sales ledger)
- Tracker: Google Sheet **SubtleAnimeArt – Shop Tracker** (tabs: Pending Approval, Catalog, Sales, Weekly Summary)

## How approval works
1. The weekly run makes new pieces, prices them, creates the Printify product (saved, **not** published) and the Etsy digital listing (**draft**), then adds a row to **Pending Approval** with Status `Waiting`.
2. You look at it and change Status to `Approved` or `Rejected`.
3. The next daily run publishes only the `Approved` rows: Printify → Etsy for the physical listing, activates the digital draft, swaps in the plain art photo, adds the cross-links, and sets the row to `Published`.

Nothing else ever goes live by itself. Tag and description tweaks on live listings are allowed; title, photo and price changes come to you as Pending Approval rows.

## Live steps (GitHub Actions)
Claude's cloud runs only prepare things. Everything that writes to Etsy or Printify runs in GitHub Actions:
[`.github/workflows/live.yml`](.github/workflows/live.yml) → `scripts/live.py`, daily at 10am Pacific, or on demand (Actions tab → **Live shop steps** → Run workflow).
1. Renews the Etsy login and saves the new token to the Token Store sheet.
2. New designs: Printify product (saved), margin check with real costs, Etsy digital **draft**, Pending Approval row `Waiting`.
3. Rows you marked `Approved`: published, cross-linked, row set to `Published`. Nothing else goes live.

If a step fails, GitHub emails you, and the run page shows a short summary.

**One-time setup** (repo → Settings → Secrets and variables → Actions → New repository secret):
- `ETSY_API_KEY`: `keystring:shared_secret` (same value as the cloud environment)
- `ETSY_KEYSTRING`: your keystring
- `PRINTIFY_TOKEN`: your Printify API token
- `GOOGLE_SERVICE_ACCOUNT_JSON`: the full JSON key of a Google service account. Make one in Google Cloud Console (new project → enable **Google Sheets API** → IAM → Service accounts → Create → Keys → Add key → JSON), then share **both** sheets (Shop Tracker and Token Store) with the service account's email as **Editor**.

## DRY_RUN
`DRY_RUN=true` (the default if it's not set) does everything except publish, post or email. It logs each skipped action to `data/logs/YYYY-MM-DD.jsonl`. Emails become Gmail drafts. The scheduled tasks say `DRY_RUN=false` in their prompt once you're ready.

## Etsy login, in plain words
- Etsy gives the agents a **pass that lasts 1 hour** (access token) and a **renewal ticket that lasts 90 days** (refresh token).
- Every time the agents renew, Etsy hands back a **new renewal ticket**, and the old one should be treated as used up.
- The cloud runs can't edit their own secret settings, so the latest ticket has to live somewhere they can both read and write. That's a separate, private Google Sheet, **SubtleAnimeArt – Token Store** (one cell, `token!A2`). Only you can see it. Never share it.
- Each run reads the ticket from that sheet, renews it, and writes the new ticket back right away. Daily runs keep it fresh, so you only log in again if the shop goes 90 days with no runs, or if a save fails (the daily email will tell you).
- Your Etsy **shared secret** never goes in the sheet or the repo. It lives only in the cloud environment's settings (`ETSY_API_KEY`), so a leaked ticket alone can't call the API.

One-time login (after the keys are added):
```bash
python scripts/etsy.py auth-url
```
Open the printed link, approve, and paste the address you land on back into chat. It's a `localhost` page that won't load, which is expected. Claude then runs `python scripts/etsy.py exchange --code "<that address>"` and saves the ticket to the Token Store.

## Keys checklist (one time)
1. **Printify**: done. The API token is saved as a network secret for `api.printify.com` in the cloud environment **subtle-anime-shop**.
2. **Etsy app**: at etsy.com/developers → Your Apps, check the app is **active** (personal access is enough for your own shop). Add this callback URL: `https://localhost:3003/oauth/redirect`.
3. **Etsy key**: add the environment variable `ETSY_API_KEY` = `keystring:shared_secret` (both from Your Apps, joined by a colon) in the environment's settings. Don't save it as a network secret for `api.etsy.com`: the cloud proxy then removes the login token from Etsy requests.
4. **Etsy keystring**: add the environment variable `ETSY_KEYSTRING` = your keystring (that's the public client ID, not the secret).
5. **Report email**: add the environment variable `REPORT_EMAIL` = the address for reports.
6. **Google**: nothing to add. The runs use the Gmail, Google Sheets and Google Drive connectors attached to the scheduled tasks.
7. Do the one-time Etsy login above.

## Cloud environment
- Environment: **subtle-anime-shop** (personal).
- Allowed domains: `api.etsy.com`, `api.printify.com`. Package registries and connector (MCP) hosts are allowed by the environment's toggles. No Google API domains are needed because Google goes through the connectors. You'd only need `oauth2.googleapis.com`, `sheets.googleapis.com` and `gmail.googleapis.com` if you switched to raw Google API keys.
- `www.etsy.com` is **not** needed in the cloud. The login page opens in your own browser.
- Setup script: installs `cairosvg` and Japanese fonts for the artist.

## Plan usage
- Scripts do the API work and print short JSON, so agents never read raw API dumps or full-size PNGs.
- Routine agents run on Sonnet. The artist uses the session's default model.
- Daily runs on a quiet day are one sheet read, one Printify call, one Etsy call and one Gmail search, with no email.
- About 1 weekly run + 1 daily run fits a normal Claude plan. If you hit limits, drop the artist to 1 piece a week (`artist.designs_per_week` in `data/config.json`).

## Running things by hand
```bash
python scripts/launch.py check
```
```bash
python scripts/pricing.py margin --price 29 --cost 13.03
```
```bash
python scripts/printify.py providers
```
```bash
python scripts/ipcheck.py --catalog
```
