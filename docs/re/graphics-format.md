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
that grows must be moved with its neighbours, or the loader's pointer changed.

`tools/gfx.py` repacks 1433 of the 1446 blocks byte for byte; the other 13 come out a few bytes shorter (the original
packer missed a run). For the identity build keep the original bytes of any block whose tiles didn't change.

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
