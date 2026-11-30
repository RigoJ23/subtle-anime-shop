# Shared start / finish steps (used by weekly.md and daily.md)

## Start
1. `cd` to the repo root. `git pull --ff-only origin main`.
2. Tools: `python -m pip install -q -r requirements.txt` (use `python -m pip`, not bare `pip`, so the packages go to the same Python the scripts run on) and, if `fc-list | grep -qi "CJK"` fails, `apt-get install -y -q fonts-noto-cjk` (weekly only, needed by the artist).
3. Mode: export `DRY_RUN` exactly as the scheduled-task prompt says (default `true`). Print it in the run log.
4. Etsy login (skip if `ETSY_KEYSTRING` is not set; then Etsy steps report "Etsy not connected yet"):
   a. Read the refresh token with the Google Sheets connector: `get_values(spreadsheetId=<google.token_sheet_id>, range="token!A2")`.
   b. Write it to `.secrets/etsy_token.json` as `{"refresh_token": "<value>"}` (the file is gitignored, chmod 600).
   c. `python scripts/etsy.py refresh`.
   d. If the output says `save_to_token_store: true`, get the new refresh token with `python scripts/etsy.py token-for-store` and
      **immediately** write it back with `update_values(range="token!A2:B2", values=[[<token>, <ISO time>]])`.
      This happens even in DRY_RUN: it's housekeeping, not publishing. If the write fails, retry once, then
      include "Etsy token not saved, login may be needed" in the email to the owner.
   e. Never echo, log or commit the token.

## Finish
1. `git add data art pipelines` (`art/buyer/` and `.secrets/` stay out because they're gitignored) then `git commit -m "<weekly|daily> run YYYY-MM-DD"` and push to `main`
   (retry with `git pull --rebase` on conflict). Never commit `.secrets/` or `.env`.
2. Append a 3-line summary to `data/logs/runs.md`.
