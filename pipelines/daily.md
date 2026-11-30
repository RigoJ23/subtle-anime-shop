# Daily run: 7:00 am Pacific

Prompt for the daily cloud scheduled task. Read `CLAUDE.md`, then do `pipelines/_setup.md` → Start.
Keep it small: most days there is nothing to publish and no messages.

## 1. Publishing: done by GitHub Actions, not here
The workflow `.github/workflows/live.yml` (10am Pacific) publishes rows the owner marked `Approved`, marks `Rejected` designs in the catalog,
and sets rows to `Published` or `Blocked – margin`. Don't run any publish, activate or set-description commands.
Just read the *Pending Approval* tab and mention any `Blocked – margin` rows in the email (step 4).

## 2. order-checker subagent
## 3. customer-support subagent
## 4. Email the owner only if something needs them
Send one short email to `REPORT_EMAIL` **only if** there's at least one of: an urgent customer draft, an order flag,
a blocked publish, a failed step, or an Etsy login problem. Subject `SubtleAnimeArt: <n> thing(s) need you`, and one bullet each with a link.
If an agent changed its process today (new `data/learnings.md` entry), add one line per change, but only when the email is going out anyway. Learnings alone never trigger an email; they roll up into the weekly email.
Also list what was published today (with live links), if anything. No email on a quiet day. In DRY_RUN, create a draft instead of sending.

Finish with `pipelines/_setup.md` → Finish.
