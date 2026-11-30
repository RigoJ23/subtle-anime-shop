# SubtleAnimeArt style guide

Built from the 3 Collection 01 originals (`art/originals/`): Straw Hat Adrift, Village Ramen Stand and World Tree.
Every new piece must look like it belongs on the same wall as these three: same frame, linework style, kanji and seal. The color family changes from piece to piece (see Palette).

## The one-sentence idea
A quiet, minimalist Japanese-print-style scene built around **one hero object or place**, with a few small supporting details from the same world. Someone who's never seen the show sees a calm landscape. A fan recognizes the series in a few seconds and smiles.

## Canvas and frame
| Item | Spec |
|---|---|
| Aspect | 11:14 portrait (3300×4200 at 300 DPI), 16x20 is 4:5 (4800×6000) |
| Outer frame | Flat cream `#EDE3CF` border on all 4 sides: **6.7% of the width** (222 px at 3300 wide, 323 px at 4800 wide) |
| Inner edge | Thin dark keyline (~4 px at 3300 wide) around the art panel, in the darkest tone of the scene |
| Art panel | One full-bleed scene inside the frame; no rounded corners, no drop shadows |

For 16x20 the panel is recomposed for 4:5, not stretched. Extend the background texture and keep the subject at the same relative position.

## Palette
What stays the same on every piece (this is what makes them belong on one wall): the cream frame `#EDE3CF`, cream linework, the dark keyline, the kanji title and the red seal `#A33B30`.
What **changes** from piece to piece: the scene's color family. Don't let the shop turn into all navy and sage.

Each piece picks **one palette family** below: one dominant field color (≈60% of the panel), one or two supporting tones, cream linework, and at most **two accents**. The accents may come from the series' world (see "Fan clues").

| Family | Field / support | Good for |
|---|---|---|
| Deep sea (used: Adrift) | teal-navy `#173D47`, shadow `#123843`, grey-green `#9AA197` | ocean, harbors, rain |
| Night (used: Ramen Stand, Desert Glow) | night navy `#1E2A40`, `#263149`, plum-grey `#433D46` | moonlit scenes, lantern light |
| Forest (used: World Tree, Three Posts) | sage `#426450`, forest `#325543`, deep `#1C352A` | woods, hills, villages |
| Sunrise | apricot `#E3A77B`, peach `#F0C9A6`, dusty rose `#C98A7D`, warm brown `#6B4A3E` | dawn skies, islands, cliffs |
| Autumn | rust `#B5643C`, ochre `#C9973F`, bark `#5A3B2E`, sage accent `#7E8B6A` | leaves, festivals, training grounds |
| Dusk | lavender `#8E86A8`, mauve `#B49AA6`, slate `#4E5670`, rose accent `#D49A9A` | twilight, towers, quiet streets |
| Snow | ice blue `#B9CBD3`, fog `#DCE3E3`, slate blue `#5B7482`, pine `#3F5A54` | mountains, winter villages |
| Desert noon | sand `#D9BE8F`, terracotta `#B9714F`, sky `#8FB3BF`, shadow `#7A5A45` | deserts, wastelands, ruins |
| Spring | blossom `#E7B7BE`, pale green `#B9C9A3`, moss `#6F8A5B`, cream sky | gardens, rooftops, rivers |
| Storm | steel `#56656E`, charcoal-teal `#2E3D42`, foam `#C7D0CC`, lightning gold `#E2C46B` | battles implied by weather, seas |

Rules:
- **Rotate.** Don't use the same family as either of the last 2 designs in `data/catalog.json` (and the 2 pieces in one run must use different families). Record the family in `concept.md`. New families are welcome if they follow the rules below; add them to this table.
- Still muted and print-like: no pure black, no pure white, no neon or fully saturated primaries. Gradients only as soft radial glows (sun, moon, lantern), at ≤25% opacity, or a gentle 2-3 band sky.

## Linework and texture
- The background is **built from fine parallel or concentric cream lines** at low contrast: wavy horizontal lines (sea), straight horizontal lines (night sky), stacked contour lines (mountains, hills), concentric circles (foliage, ripples, moon halo).
- Line weight: ~3–5 px at 3300 wide, uniform. Rounded caps.
- Shapes are flat fills with at most one darker shade for volume. No outlines on the main subject except where needed for readability.
- Texture repeats carry the "mood". The subject is plain and clean against them.

## Composition
- **One hero subject** (the main clue), small to medium (10–35% of panel height), placed off-center on a thirds line. Lots of open space still matters: minimal, not empty.
- **Plus 2–3 supporting fan clues** (see below) worked into the setting: in the background, the landscape, small props, the sky. They should be small and calm, but there.
- Strong horizon or vertical axis (sea horizon, village roofline, tree trunk).
- A tiny secondary detail for scale or story is fine (birds, steam, a far-off ordinary figure with no signature outfit or hair).

## Signature mark (every piece)
- Top-right corner of the panel: a **vertical 2–3 character kanji title** in cream (serif, e.g. Noto Serif CJK JP), ~4% of panel width per character.
- Directly below it, a small **red hanko seal** square (`#A33B30`) with a cream inner square outline.
- The kanji are a *generic* word describing the scene (漂流 "adrift", 屋台 "food stall", 世界樹 "world tree"), **never** a character name, title or in-show term.

## The "subtle but recognizable" rule (what makes a good concept)
Goal: a non-fan sees a calm, pretty Japanese-style print. **A fan names the series within a few seconds**, without needing the title. The first two designs from the test run (one plain tower of orbs on a dune, three bare posts in a field) were too bare: the owner couldn't tell where they came from. Aim for a richer world.

### Fan clues (use 3–4 per piece, counting the hero subject)
Draw from the series' world, never its people or branding:
- **Iconic places**, as landscapes: a famous village skyline, a cliff, an island, a tower, a tree, a road, a ship's deck seen as architecture.
- **Iconic objects and props**, as ordinary things in our flat style: hats, orbs, food, tools, weapons laid down (no one holding them), vehicles, houses, signs without words.
- **Telltale but generic details** of those objects: e.g., small red stars inside amber orbs, a seat swing hanging from a tree, a straw hat with a red band, a trail of shuriken-shaped leaves. Shapes like stars, swirls, spirals, clouds and leaves are fine as long as they are not the show's emblem.
- **Color pairings** strongly tied to the series, used as the accents (e.g., orange + blue, orange + black, green + yellow).
- **Numbers and arrangements**: seven of something, four stars, three logs, a ring of rocks.
- **Moments of setting**: weather, time of day or environment fans connect to a famous arc, without recreating a frame.

### Still not allowed (copyright and trademark)
Characters, faces, character silhouettes or poses, signature hair or outfits on any figure, logos, crests and emblems (village symbols, pirate flags, company logos, licenses, insignia), text or symbols from the show, exact recreations of an in-show frame, a poster or official art, and anything traced. If it would only make sense as a copy of something specific, it's out.

### Two tests (both must pass)
1. **Non-fan test**: describe the piece in one sentence with no anime words. A non-fan should call it "a nice Japanese-style print of X".
2. **Fan test**: list the clues. A fan should be able to guess the series from them. If you can only list one clue, it's too bare: add more.

## Anime idea bank (internal only)
Each idea is a hero subject plus fan clues. Mix and match; never repeat a used hero subject.
- **One Piece**: lone hat on the sea (used). A tavern-style dock with a pirate-style ship (a simple lion-like prow in our own shapes) among moored boats, a barrel and a straw hat on a crate. Wanted-poster-shaped blank papers blowing over a harbor town with a lighthouse. A tangerine orchard on a hillside village by the sea. A giant tree library on an island under a fiery sky.
- **Naruto**: ramen stall at night (used); three training posts (used, too bare). Village rooftops under a full moon with a carved-faces cliff as abstract rock shapes and a red water tower. A swing hanging from a tree by an academy-style building at sunset. A huge stone valley with two waterfalls and two giant statue shapes as abstract pillars (no faces). A bowl of ramen with a fish-cake swirl beside a scroll and three kunai-shaped leaves.
- **Dragon Ball Z**: seven orbs on a dune (used, too bare). Seven amber orbs with small red stars resting on a rocky wasteland, a cracked crater, a small round capsule-style dome house. A pink island house with a palm tree and a turtle on the sand. A tall lookout tower piercing the clouds with a golden cloud drifting by. An orange-and-blue paired color sky over a grassy plain with a lone flying-nimbus cloud.
- **Hunter x Hunter**: world tree (used). A fishing rod and a small boat at a quiet island dock with a whale-shaped island on the horizon. A skateboard and a yo-yo on a bench below a towering arena tower. A giant sky arena in fog with an airship. A whale island cottage with a fox-bear's paw prints in the snow.

## File and naming conventions
- Internal: `art/originals/<n>_<Anime>_<Concept>_<size>.png` (anime names OK).
- Buyer-facing: `<ConceptInPascalCase>_<size>.png`, e.g. `StrawHatAdrift_11x14.png`. Must pass `scripts/ipcheck.py`.
- Print files: RGB PNG, 300 DPI tag, sRGB, ≤ 20 MB (Etsy digital file limit). Web image: 2000 px long side, JPG q90.
