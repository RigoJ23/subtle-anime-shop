# What the agents are learning

Each agent appends at most one short entry per run, only when it learned something or changed how it works.
Newest at the top. Format:

```
## YYYY-MM-DD · <agent>
- Learned: <one line, with the evidence, e.g. "tags with 'japanese wall art' got 3x the views of 'anime room decor' (12 vs 4 views/wk)">
- Changed: <one line: what it will do differently, and where it wrote that down (file + section)>
```

Rules: a lesson must come from real data (sales, views, rejections, errors), never a guess.
A process change that touches a hard rule in CLAUDE.md, prices, or anything buyer-visible beyond tags/descriptions goes to the owner first (Pending Approval, type "process change").
Lasting changes go into the agent's own playbook section in `data/playbooks/<agent>.md`, so the next run actually uses them.

---

## 2026-12-06 · artist
- Learned: store-manager rejected Island House (rule 2) because the amber orb with four red stars plus pink red-roofed house, turtle and golden tailed cloud together copied series elements; a style-guide "telltale detail" (stars in orbs) was still read as a reproduced icon.
- Changed: no star markings on orbs and no series-specific color/shape combos for houses or clouds; use plain shapes plus number/color nods instead (data/playbooks/artist.md).

## 2026-11-30 · artist
- Learned: `python scripts/images.py render` failed with "cannot import name '_imaging' from 'PIL'" (default `python` is 3.11 but the installed Pillow is built for 3.13); `/usr/bin/python3` (3.13) rendered both designs fine.
- Changed: render with `/usr/bin/python3 scripts/images.py render ...` if plain `python` hits the PIL import error (data/playbooks/artist.md).

## 2026-11-30 · artist
- Learned: owner feedback on the first test-run pieces (Desert Glow, Three Posts): too bare to tell which anime they're from, and every piece so far uses the same navy/sage colors.
- Changed: style-guide.md now has a palette library with a rotate rule and a "subtle but recognizable" rule (hero subject + 2–3 fan clues); artist.md and store-manager.md check both (concept.md gains palette_family and fan_clues).

## 2026-11-29 · setup
- Learned: Printify provider costs differ a lot for 16x20 ($14.64 Today's Graphics vs $19.69 Sensaria); Sensaria would fail the 20% floor at $36.
- Changed: provider fixed to Today's Graphics in data/config.json; store-manager re-checks costs from the API each time it prices.
