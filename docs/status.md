# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (not started). Last build: unmodified copy of the ROM (2026-12-22).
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
- **Next:** phase 3: unpack and repack the ROM with no edits, byte-identical, as a test. The packed tile blocks are the
  hard part (`docs/re/graphics-format.md`): a repacker that gives the original bytes, or an identity build that keeps
  untouched blocks as they are and proves the packer by unpacking its own output.
- **For later phases:**
  - Phase 4: the script format has to hold tile labels, not strings. An extract is a list of elements with their
    source, and the English side is redrawn tiles plus new tilemaps.
  - Phase 5: battle and stage labels are placed letter by letter in code not read yet (spawn ids that make them appear:
    `docs/re/sprites.md`); names hold only 4 letters.
  - Demo bubbles are timed by the demo, so a scene's frame budget holds after the redraw. If a scene misses after a code
    change, check its shots first, then its budget in `scenes.tsv`.
- **Research:** no earlier English patch turned up, but romhacking.net could not be read (403), so that is unconfirmed.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
