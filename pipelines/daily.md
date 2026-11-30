# Daily run: 7:00 am Pacific

Prompt for the daily cloud scheduled task. Read `CLAUDE.md`, then do `pipelines/_setup.md` → Start.
Keep it small: most days there is nothing to publish and no messages.

## 1. Publish what the owner approved
Read the *Pending Approval* tab (Sheets connector). Act **only** on rows whose Status cell is exactly `Approved`
(typed by the owner). Ignore `Waiting`, `Rejected` and anything else. For rows marked `Rejected`, set the catalog status to `rejected` and leave the listings unpublished.

For each Approved **new design** row (in DRY_RUN, every step below only logs what it would do):
1. Margin gate: `python scripts/pricing.py margin --price <p> --cost <real cost from printify.py costs>` for both sizes. If either fails the floor, don't publish; set Status to `Blocked – margin` and tell the owner.
2. Physical: `python scripts/printify.py publish --product <printify_product_id> --design <slug>`.
   Then poll `python scripts/printify.py product --product <id>` (every 30s, up to 10 min) until `external.id` (the Etsy listing id) appears. Save it as `etsy_physical_listing_id`.
3. Photo: `python scripts/etsy.py replace-photo --listing <physical id> --image <files.web>` (plain art, no mockups).
4. Digital: `python scripts/etsy.py activate --listing <etsy_digital_listing_id>`.
5. Cross-links: `python scripts/launch.py crosslink --design <slug> --physical-url https://www.etsy.com/listing/<phys> --digital-url https://www.etsy.com/listing/<dig>`
   then `etsy.py set-description` on both listings with the two files, and `printify.py set-description` on the product with the physical file.
6. Catalog: status `live`, ids, links, `published_at`. Sheet: Status → `Published`, add the row to the *Catalog* tab
   (Design, Slug, Anime (internal), Physical link, Digital link, 11x14, 16x20, Digital, Printify product, Published).

For Approved **change** rows (title / photo / price change), apply exactly the proposed "after" value.
A price change must pass `pricing.py check-change` and `pricing.py margin`. Then set Status to `Done`.

## 2. order-checker subagent
## 3. customer-support subagent
## 4. Email the owner only if something needs them
Send one short email to `REPORT_EMAIL` **only if** there's at least one of: an urgent customer draft, an order flag,
a blocked publish, a failed step, or an Etsy login problem. Subject `SubtleAnimeArt: <n> thing(s) need you`, and one bullet each with a link.
If an agent changed its process today (new `data/learnings.md` entry), add one line per change, but only when the email is going out anyway. Learnings alone never trigger an email; they roll up into the weekly email.
Also list what was published today (with live links), if anything. No email on a quiet day. In DRY_RUN, create a draft instead of sending.

Finish with `pipelines/_setup.md` → Finish.
