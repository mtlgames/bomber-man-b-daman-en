# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started). `build/bdaman_en.sfc` still shows Japanese labels: every `en` in `script/` is empty. The
  name entry and the five default names are English already (2026-12-22).
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`, guard and input proven.
  - Phase 1, recon (2026-12-22): notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`.
    - **The game has no text strings** except player names. All text is tiles: 218 label records, 35 background sets
      and sprites. `docs/re/graphics.md` is the full script (80 rows plus the staff roll).
  - Phase 2, debug tool (2026-12-22): `tools/debug/regen.py` passes: 133 scenes from a cold boot, two stress saves (with 8-letter
    names), and all 125 records in the record viewer. How each variant is picked: `docs/re/screens.md`.
  - Phase 3, identity build (2026-12-22): `tools/image.py` splits the ROM into parts and pointers and packs it back byte for byte.
    Parts can grow, move and be added; `tools/debug/shuffled.py` proves the pointers in the emulator.
  - Phase 4, extract (2026-12-22): `script/*.json` holds all 224 labels as text, made by `tools/script.py`.
  - Phase 5, font, engine and marker build (2026-12-22): `tools/boxcheck.py` passes. How it works: `docs/re/english.md`.
    - Font: Jersey 10, proportional, drawn into tiles by the build (D10). Player names have 8 letters (D11, D12).
    - Every box was found whole in the marker build's shots (`docs/boxes.tsv`), but for two default lines that another record always
      covers (`COVERED` in `tools/boxcheck.py`).
    - The staff roll was played from start to end in English with every line at full width.
    - A draft with plausible English for all labels fits. It is a scratch file (`work/draft.py`), not the translation.
- **Next:** phase 6. Fill `en` in `script/*.json` for all labels, one line per box. The survey's rows (`docs/re/graphics.md`) and the
  script are the same text, so there is no separate graphics work.
  - Set up `tools/batches.py` from the skill for the JSON files, and briefs for translators with the box widths.
  - Widths are in pixels: a letter is about 7 with its gap. `build.py` names every line that doesn't fit, with both widths.
    `tools/boxcheck.py --keep` checks the English without a new tour.
- **Rules for the English that the build enforces** (`docs/re/english.md`):
  - Same map, same English: 6D/6E, AB/AC, the ribbon of set 20/27_0/28_0, the answers in A0/A3.
  - `map_31` and `map_33` stay empty: the whole line belongs into `map_32` and `map_34`.
  - The staff roll is English as a whole or not at all.
- **Tight boxes:** the ending's bombs hold one letter each (four letters, as お し ま い); "battle over" 64 px and "battle draw" 80 px;
  stadium banner 48 px; score tables 16 px ("pts" in the tiny font); certificate comment 168 px.
- **For later phases:**
  - README must say that ranking names in a save of the Japanese game show wrong (D11).
  - The scenes `victory_3p` and `victory_4p` have broken sprites on the original ROM too: the warp skips the player setup.
  - Demo bubbles are timed by the demo, so a scene's frame budget holds after the redraw. If a scene misses after a code
    change, check its shots first, then its budget in `scenes.tsv`.
- **Research:** no earlier English patch turned up, but romhacking.net could not be read (403), so that is unconfirmed.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
