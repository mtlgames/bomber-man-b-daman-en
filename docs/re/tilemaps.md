# Tilemap records (labels and windows)

**Verified** (all 218 parsed; those on toured screens rendered with `tools/tilemaps.py` and compared with the shots).

Table at `80:D20C` (file `00D20C`), 218 records (ids 00-D9) of 7 bytes:

| Bytes | Meaning |
|---|---|
| 2 | VRAM word address of the top-left cell |
| 1 | width in **bytes** (2 per cell) |
| 1 | height in rows |
| 3 | 24-bit pointer to raw SNES tilemap words, row by row |

Data is in `C3:0000-C3:6CAB`, uncompressed. `C3:204E` is one shared blank block: records pointing at it erase a label.

Drawn with the id in A: `JSL 80:CF66` (to `80:D1B5`), or `JSL 80:CF6E` (to `80:D1BA`) with the VRAM address in `$60`.
Most callers are `LDA #id / JSL`; some compute the id from a table base, so a record with no literal caller can still
be used.

Changing a label: the record's width, height, position and pointer are free to change, so a wider English label needs no
code. Exception: with `80:CF6E` the record's own position is not used, so moving the label means patching the caller. Check the erase record paired with it (same address, pointer `C3:204E`): it must cover the new size.
