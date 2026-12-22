# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started; its warp already works). Last build: unmodified copy of the ROM (2026-12-22).
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`, guard and input proven.
  - Phase 1, recon (2026-12-22): notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`.
    - **The game has no text strings** except player names. All text is tiles: 218 label records, 35 background sets
      and sprites. `docs/re/graphics.md` is the full script (80 rows plus the staff roll).
    - Tile packing, record tables, screen headers, sprite frames, name encoding and free space are known.
- **Next:** phase 2.
  - `tools/debug/warp.lua` opens any screen id 00-A3 from a cold boot (`tools/debug/tour.py` runs many at once; about
    20 s for 30 screens). Turn it into `tools/debug/scenes.tsv` for `scene_states.py regen`, one scene per survey row.
  - Scenes a plain warp doesn't show: file confirm boxes (`POKE={[0x306098]=1}`, then A), DATA CLEAR box, stage MISS
    (あと…てん), pause, battle end labels (そこまで, ひきわけ, パーツルーレット), the options ALL CLEAR box, every rank and
    comment on the certificate, duel draw and near-miss messages.
  - The "string viewer" of the done-when: here it is a way to draw any tilemap record id in the game.
- **For later phases:**
  - Phase 3 and 4: the script format has to hold tile labels, not strings. An extract is a list of elements with their
    source, and the English side is redrawn tiles plus new tilemaps.
  - Phase 5: battle and stage labels are placed letter by letter in code not traced yet; names hold only 4 letters.
- **Research:** no earlier English patch turned up, but romhacking.net could not be read (403), so that is unconfirmed.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
