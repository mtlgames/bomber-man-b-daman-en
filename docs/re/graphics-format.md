# Tile graphics

## Packed blocks (verified: 1446 blocks unpack and repack; `tests/test_recon.py`)

16 tiles per block, stored one bitplane after another (4 planes; 2 or 8 for the 2bpp and 8bpp loaders). Each plane is
128 bytes (16 tiles x 8 rows), coded as control bytes: `00` ends the plane; else low 6 bits = count n, top 2 bits:

| Top bits | Meaning |
|---|---|
| 00 | n literal bytes follow |
| 40 | n times `00` |
| 80 | n times `FF` |
| C0 | n times the next byte |

Unpackers: `80:9CD3` (2bpp), `80:9BB1` and `80:9D38` (4bpp), `80:9C42` (8bpp); source pointer in direct page `$5F-$61`.
Blocks follow each other with no header, and loaders read a number of blocks from a start address, so a redrawn block
that grows takes the whole load it belongs to with it. `tools/image.py` does that: it knows the loads below, moves the
part and rewrites its pointers.

`tools/gfx.py` repacks all 1446 blocks byte for byte (`tests/test_identity.py`). The original packer's quirk: a literal
stops at a run only if the run's first 3 bytes lie inside the literal's 63-byte window.

## Who loads what (verified: counts read from the code; all 123 scenes play the same with every part moved)

Every pointer is 24-bit, in a table. `CD:0000` is a directory of twelve pointers to tables; `CB:0000` is one for sprites.

| Table | Entries | Blocks loaded in a row |
|---|---|---|
| `CD:0024`, `CD:00E4` | 64 + 64 | 1 (`82:E2F3`) |
| `CD:0BB9` | 47 background sheets; screen header bytes `0C-0E` hold index + 1 | 16 (`80:BE20`); 32 if bit 7 is set (no screen does) |
| the same, entries 27-29 and 40 | screens 17 and 93, fixed in code, 8bpp | 32 = 16 of 8bpp (`80:BF00`, `80:BF11`) |
| the same, entry 34 | screen 1A's fourth sheet, fixed in code (`80:BEEA`) | 16 |
| `CB:001E` | 42 staff-roll sheets; the last two belong to objects (`81:97E3`) | 2 (`82:C662`); 6 for the last two |
| `CB:009C` | 19 records of 19 bytes: screen id, six pointers (0 = none); `FF` ends | 8 each (`80:E0F1`) |
| `CB:0207` | 62 entries: count, pointer | **twice** the count (`80:E46D`) |

Loads overlap: name entry reads 16 blocks starting inside the one-block lists, and the staff roll opens with two loads of
8 blocks that each cover four of its 2-block sheets. Sheets `0BDC47` and `0C3AC1` (16 blocks each) have no pointer in these tables.

Runs of packed 4bpp blocks (`tools/gfx_sweep.py`): 040000-047C92, 0528E1-054F3C, 062525-06C72D, 070D8A-07F66E,
080000-08F985, 092400-09FF86, 0BD613-0BED34, 0C23E0-0CD802, 0D0FC3-0DC555.

## Raw 2bpp fonts (verified: found byte for byte in VRAM)

Loaded to BG3 tiles at VRAM word `7000`. Glyphs are 16x16 (4 tiles).

| ROM | Used by | Contents |
|---|---|---|
| `02107D` | stages, pause, screen 99 | PREVIEW!, digits, てん, ビーダーランキング, つづける, リトライ, 最高記録, then an 8x8 debug charset |
| `01538E` | level select, save question, ALL CLEAR | どのレベルで遊ぶ, セーブするしない, 消していいですか, はい, PAUSE |
| `01598E` | options (second part of the same area) | |
| `03A99B` | file select confirm boxes (type 06 code at `81:D3DC`) | いですか消してはえ？最初からプレイま |

Other raw uploads: `C6:C73D`-`C6:D95D` ($300 each, animated backdrop frames, to VRAM `6000`/`6180`).

## Tools

- `tools/gfx_where.py`: which ROM block each tile of a label, background or sprite comes from.
- `tools/gfx_sweep.py OUT --sheets`: contact sheets of every packed block.
- `tools/image.py`: the ROM as parts and pointers; edit, grow or move a part and pack. `stats` lists the kinds.
- `tools/debug/shuffled.py`: plays every scene with all parts moved, to catch a pointer `image.py` misses.
