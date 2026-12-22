# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Last build: byte-identical to the ROM, taken apart and repacked (2026-12-22).
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`, guard and input proven.
  - Phase 1, recon (2026-12-22): notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`.
    - **The game has no text strings** except player names. All text is tiles: 218 label records, 35 background sets
      and sprites. `docs/re/graphics.md` is the full script (80 rows plus the staff roll).
    - Tile packing, record tables, screen headers, sprite frames, name encoding and free space are known.
  - Phase 2, debug tool (2026-12-22): `tools/debug/regen.py` (about 70 s) passes.
    - 123 scenes reach every survey row from a cold boot; `tests/test_scenes.py` keeps the list and the survey in step.
      States and proof shots: `work/states/<scene>.mss`, `.png`.
    - Record viewer (the "string viewer" of a game without strings): the game's own routine draws any label record;
      all 125 records with text match the ROM in VRAM. Look at its sheets too: wrong tiles pass that check.
    - Save editor `tools/debug/save.py`: two stress saves (full and near-empty) load to level select. No checksum.
    - Corrected in the survey: record 40 is the digit 2 of "2P wins"; MISS shows (n)てん, not あと(n)てん; 最高記録
      belongs to the endless mode. How each variant is picked: `docs/re/screens.md`.
  - Phase 3, identity build (2026-12-22): `tools/image.py` splits the ROM into parts (packed tiles, maps, sprite frames,
    free, raw) and pointers, and packs it back to the original bytes; `build.py` runs through it.
    - All 1446 packed blocks repack exactly. Parts can grow and move into the 105375 free bytes; their pointers follow,
      and unsafe moves are refused (`tests/test_identity.py`).
    - `tools/debug/shuffled.py`: with 2119 parts moved, all 123 scenes give the same shots and tile loads. It covers what
      the scenes load; the other stages use the same tables.
  - Phase 4, extract (2026-12-22): `script/*.json` holds all 224 labels as text (17 files, `en` empty), made by
    `tools/script.py`; format in its docstring. `tests/test_script.py` passes.
    - Every label encodes back to its original bytes, and every survey row, record, set and staff line has its labels.
    - `tools/debug/onscreen.py`: all 681 pieces of Japanese in the 123 scenes are in the script (last run 2026-12-22; not part
      of the check, it needs the 60 s dumps). What it can't see: `docs/re/graphics.md`, "How complete it is".
    - Survey corrected from the decoded text: tutorial line breaks, ひきわけー, パワーウィング, sources of てん and the sprites.
- **Next:** phase 5: decide the font (what the English tiles look like, 8x16 or 16x16, one per screen style), then build
  every label with marker text through `image.unpack()`, edited parts and `pack()`, and measure each box for `boxes.py`.
  `script.py` has `Grid.encode`/`Frame.encode` to write labels; they need an English alphabet beside `tbl/jp.tsv`.
- **For later phases:**
  - Fixed in code, so `image.py` keeps them in place: the raw 2bpp fonts, the staff-roll script, object animations, the
    ranking names. Moving one of these means finding and patching the code that points at it.
  - Battle labels are plain sprite frames, so no code patch is needed to change their length. **Trap:** PERFECT! on stage
    screens uses the same frame as パーツルーレット (`docs/re/sprites.md`).
  - Names hold only 4 letters. The てん after scores are tile words next to code (`01B688`, `01CD6D`): 4x2, can't grow in place.
  - Demo bubbles are timed by the demo, so a scene's frame budget holds after the redraw. If a scene misses after a code
    change, check its shots first, then its budget in `scenes.tsv`.
- **Research:** no earlier English patch turned up, but romhacking.net could not be read (403), so that is unconfirmed.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
