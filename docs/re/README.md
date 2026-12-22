# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `graphics.md` | **the survey: every Japanese element on screen, with its source** | complete; checked by `tests/test_recon.py` |
| `text.md` | encoding (player names), debug strings, pointer formats | verified |
| `memory.md` | ROM layout, free space, text ranges, save RAM | verified; edited stages not mapped |
| `screens.md` | screen ids, debug tool, what picks each variant, headers, background sets | verified |
| `tilemaps.md` | the 218 label and window records | verified |
| `graphics-format.md` | packed tiles, which table loads how many blocks, raw fonts | verified; `tests/test_identity.py` |
| `sprites.md` | object types, frames, battle labels, staff roll | verified |
| `english.md` | what the English build changes: lettering, tiles, names, sprites, staff roll | verified; `tools/boxcheck.py` |
| `tools/writes.py` (docstring), `tbl/writes.tsv` | where the English build may write, and the code its hooks skip | verified; `tests/test_writes.py` |
| `tools/script.py` (docstring) | the script format: labels as text, their sources, the alphabet `tbl/jp.tsv` | verified; `tests/test_script.py` |
