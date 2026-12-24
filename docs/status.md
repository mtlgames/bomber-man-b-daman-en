# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (passed 2026-12-23). Version 1.0 was published on 2026-12-24, after a human QA session
  (`humanqa.py`, build `44558a4e`) that ended with no reports. The page's 4 screenshots, taken from that build, are in `docs/screenshots/`.
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`, guard and input proven.
  - Phase 1, recon (2026-12-22): notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`.
    - **The game has no text strings** except player names. All text is tiles: 218 label records, 35 background sets
      and sprites. `docs/re/graphics.md` is the full script (83 rows plus the staff roll).
  - Phase 2, debug tool (2026-12-22): `tools/debug/regen.py` passes: 139 scenes from a cold boot, two stress saves (with 8-letter
    names), and all 125 records in the record viewer. How each variant is picked: `docs/re/screens.md`.
  - Phase 3, identity build (2026-12-22): `tools/image.py` splits the ROM into parts and pointers and packs it back byte for byte.
    Parts can grow, move and be added; `tools/debug/shuffled.py` proves the pointers in the emulator.
  - Phase 4, extract (2026-12-22): `script/*.json` holds all 229 labels as text, made by `tools/script.py`.
  - Phase 5, font, engine and marker build (2026-12-22): `tools/boxcheck.py` passes. How it works: `docs/re/english.md`.
    - Font: Jersey 10, proportional, drawn into tiles by the build (D10). Player names have 8 letters (D11, D12).
    - Every box was found whole in the marker build's shots (`docs/boxes.tsv`), but for two default lines that another record always
      covers (`COVERED` in `tools/boxcheck.py`).
    - The staff roll was played from start to end in English with every line at full width.
  - Phase 6, translation (2026-12-22): all labels in English, `tools/translated.py` passes (lint, tiles, story verdicts).
    - Written by one agent, then reviewed by `claude:claude-opus-5-6:high`: two batch reviews and a story pass of the four
      chapters in `docs/synopsis.md`, repeated after each change until all were `ok`. Minor findings: `docs/polish.md`.
    - Voices: `docs/style-reference.md`. Terms: `glossary.md`. New rulings: D14-D16.
    - The survey's rows (`docs/re/graphics.md`) and the script are the same text. One more redraw: the JBA stamp of the
      certificate, which held half of the old 王 (row 9a, `ART` in `tools/layout.py`; found by the phase review, fixed).
      `tools/debug/beside.py` finds such places; its sheets show no other on the backgrounds. Sprites are not covered by it.
    - The host's ribbon and the stadium banner lost the specks the old letters left; the art around them stays whole (`front` and
      `soft` in `tools/layout.py`).
  - Phase 7, insert and check (2026-12-22): `tools/check.py` passes, now with `tools/writes.py`: the build writes only where a
    label is, and what every pointer leads to is otherwise the same as in the original. It found nothing to fix, so the ROM is
    the one of phase 6. Not covered: the maps of records that became wider, and how anything looks. New places the build pokes
    go into `tbl/writes.tsv`.
  - Phase 8, QA in the emulator (2026-12-22): `tools/qa.py check` passes. It covers every scene and 17 playthroughs
    (`tools/debug/flows.tsv`: tutorial, levels, last level to the ranking, ending, battle, editor, options, files, stress saves),
    each as a sheet with a verdict by `claude:claude-opus-5-6:high`, and `tools/textseen.py`, which finds 462 of the 464 English
    lines in the shots pixel by pixel. The other two never show (`docs/text_unshown.tsv`).
    - Found and fixed: "Time's up!" had overwritten the "!" of HURRY UP!; NO DATA left "ts" beside an erased file; shadows of the
      kana on the ending's bombs; about ten places where text stood off its middle or against a frame. The first two showed only
      in playthroughs, not in warps. Waived findings, with reasons: `docs/polish.md`. New rulings: D17, D18.
    - Not covered: a duel started from the title (the game asks for a second pad, which the routes don't press; its screens were
      reached by warps), and real hardware.
  - Phase 9, release (2026-12-23): `tools/release.py --version 1.0 --force` passes every gate (3-4 min) and writes
    `release/Bomberman_B-Daman_EN_v1.0.zip` (patch and README; `release/` is not in git).
    - Six agent playtests on two release candidates; every line is settled in `docs/bugs.md`. They found five drawings that the
      survey had missed (rows 81-83: the parts messages, the roulette's blank, the sign in a dud egg), all English now. No scene
      had loaded them; `tools/debug/unseen.py` draws what no scene shows, and all of it was looked at.
    - New rulings: D19 (DUD), D20 (Retry stays), D21 (rank).
- **Next:** nothing in the plan. Player reports come in as GitHub issues (`gh issue list --label bug`).
  - Human QA sessions: leave `--strings` off. `build/strings.tsv` holds made-up numbers, not ROM addresses, so the strings a report
    would name, and the tab's count of strings seen, are wrong.
  - The verdicts of the story pass and of the visual QA are in `work/` (not in git). A clone without them needs new passes
    (`tools/translated.py --review`; `tools/qa.py tour`, then `review`) before the checks can succeed.
- **Rules for the English that the build enforces** (`docs/re/english.md`):
  - Same map, same English: 6D/6E, AB/AC, the ribbon of set 20/27_0/28_0, the answers in A0/A3.
  - `map_31` and `map_33` stay empty: the whole line belongs into `map_32` and `map_34`.
  - The staff roll is English as a whole or not at all.
- **Tight boxes:** the ending's bombs hold one letter each (four letters, as お し ま い); "battle over" and "battle draw" 64 px;
  stadium banner 48 px; score tables 16 px ("pts" in the tiny font); certificate comment 168 px.
- **For later phases:**
  - README must say that ranking names in a save of the Japanese game show wrong (D11).
  - The scenes `victory_2p`, `victory_3p` and `victory_4p` have broken sprites on the original ROM too: the warp skips the player setup.
  - Demo bubbles are timed by the demo, so a scene's frame budget holds after the redraw. If a scene misses after a code
    change, check its shots first, then its budget in `scenes.tsv`.
- **Research:** no earlier English patch turned up, but romhacking.net could not be read (403), so that is unconfirmed.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
