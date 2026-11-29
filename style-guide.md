# SubtleAnimeArt style guide

Built from the 3 Collection 01 originals (`art/originals/`): Straw Hat Adrift, Village Ramen Stand and World Tree.
Every new piece must look like it belongs on the same wall as these three.

## The one-sentence idea
A quiet, almost empty Japanese-print-style scene where **one small object or place** is the only clue. Someone who's never seen the show sees a calm landscape. A fan smiles.

## Canvas and frame
| Item | Spec |
|---|---|
| Aspect | 11:14 portrait (3300×4200 at 300 DPI), 16x20 is 4:5 (4800×6000) |
| Outer frame | Flat cream `#EDE3CF` border on all 4 sides: **6.7% of the width** (222 px at 3300 wide, 323 px at 4800 wide) |
| Inner edge | Thin dark keyline (~4 px at 3300 wide) around the art panel, in the darkest tone of the scene |
| Art panel | One full-bleed scene inside the frame; no rounded corners, no drop shadows |

For 16x20 the panel is recomposed for 4:5, not stretched. Extend the background texture and keep the subject at the same relative position.

## Palette
Each piece picks **one dominant field color** (≈60% of the panel), plus cream linework and at most **two warm accents**.

| Role | Hex | Used in |
|---|---|---|
| Cream (frame, linework, sky) | `#EDE3CF` / soft `#DCD7C3` | all |
| Deep teal-navy (sea) | `#173D47`, shadow `#123843` | Adrift |
| Night navy | `#1E2A40`, `#263149` | Ramen Stand |
| Sage / forest | `#426450`, `#325543`, deep `#1C352A` | World Tree |
| Muted plum-grey (ground, shadows) | `#433D46` | Ramen Stand |
| Straw / lantern gold (accent) | `#D8B567`, `#ECC887` | hat, stall glow |
| Seal red / rose (accent) | `#A33B30`, dark `#832D24` | seal, hat band, lantern |
| Dusty grey-green (mid line) | `#9AA197`, `#76837A` | waves, mist |

Rules: no pure black, no pure white, no saturated primaries, no gradients except soft radial glows (moon, lantern), at ≤25% opacity.

## Linework and texture
- The background is **built from fine parallel or concentric cream lines** at low contrast: wavy horizontal lines (sea), straight horizontal lines (night sky), stacked contour lines (mountains, hills), concentric circles (foliage, ripples, moon halo).
- Line weight: ~3–5 px at 3300 wide, uniform. Rounded caps.
- Shapes are flat fills with at most one darker shade for volume. No outlines on the main subject except where needed for readability.
- Texture repeats carry the "mood". The subject is plain and clean against them.

## Composition
- **One subject**, small to medium (10–35% of panel height), placed off-center on a thirds line. Lots of open space.
- Strong horizon or vertical axis (sea horizon, village roofline, tree trunk).
- Optional tiny secondary detail for scale or story (birds, a small figure, steam), never more than one.

## Signature mark (every piece)
- Top-right corner of the panel: a **vertical 2–3 character kanji title** in cream (serif, e.g. Noto Serif CJK JP), ~4% of panel width per character.
- Directly below it, a small **red hanko seal** square (`#A33B30`) with a cream inner square outline.
- The kanji are a *generic* word describing the scene (漂流 "adrift", 屋台 "food stall", 世界樹 "world tree"), **never** a character name, title or in-show term.

## The "subtle" rule (what makes a good concept)
Good: an object or place fans recognise, drawn as an ordinary thing: a straw hat on the sea, a ramen stall at night, a giant tree above the clouds.
Bad: characters, faces, silhouettes of characters, logos, symbols or crests, signature outfits on a person, text from the show, exact recreations of an in-show frame or of official art.

Test: describe the piece in one sentence **without** any anime word. If a non-fan would just call it "a nice Japanese-style print of X", it passes.

## Anime idea bank (internal only)
- One Piece: lone hat (used), wanted-poster wall in the wind, a small ship's figurehead silhouette on the horizon, a barrel floating, a lighthouse at the edge of a stormy sea.
- Naruto: ramen stall (used), village rooftops under a full moon, a lone training post with three logs, a cliff with carved stone faces as abstract shapes, a swirl in a cup of tea.
- Dragon Ball Z: seven glowing orbs half-buried in desert sand, a small domed capsule house on an island, a cloud just big enough to ride, a lone tower piercing the clouds, a pink island house by the sea.
- Hunter x Hunter: world tree (used), a fishing rod on a quiet island dock, a lone exam-hall tower, a pair of skateboard and yo-yo shapes on a bench, a giant rooted house in the trees.

## File and naming conventions
- Internal: `art/originals/<n>_<Anime>_<Concept>_<size>.png` (anime names OK).
- Buyer-facing: `<ConceptInPascalCase>_<size>.png`, e.g. `StrawHatAdrift_11x14.png`. Must pass `scripts/ipcheck.py`.
- Print files: RGB PNG, 300 DPI tag, sRGB, ≤ 20 MB (Etsy digital file limit). Web image: 2000 px long side, JPG q90.
