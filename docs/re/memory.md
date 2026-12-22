# ROM layout, free space, save RAM

HiROM + FastROM, 1 MiB, 8 KiB battery SRAM at `30:6000`. File offset = address `& 0x3FFFFF`. Reset `80:8070`, NMI
`80:8E80`. No copier header, checksum valid. The ROM can grow past 1 MiB (nothing found that checks its size: guess).

## Free space (blank `FF` runs, 105711 bytes; checked blank by `tests/test_recon.py`)

| Start | End |
|---|---|
| 007DB1 | 008000 |
| 00EE86 | 00FFB0 |
| 0166B3 | 018000 |
| 027BC4 | 028000 |
| 02E8CC | 030000 |
| 037C6C | 038000 |
| 03BB10 | 040000 |
| 047D08 | 048000 |
| 04FDF7 | 050000 |
| 05578B | 058000 |
| 05B8E6 | 060000 |
| 06EA5D | 070000 |
| 07FBBE | 080000 |
| 08F995 | 090000 |
| 0AF2D7 | 0B0000 |
| 0BED98 | 0C0000 |
| 0CD812 | 0D0000 |
| 0DF4B6 | 0E0000 |
| 0EE4E7 | 0F0000 |
| 0F7A59 | 0F8000 |
| 0FFC34 | 100000 |

Each ends a bank or half bank, the usual place for padding; that nothing reads them is a **guess** until a poison test.
Leave the first bytes of a run alone if the data before it may end in `FF`. Runs of `00` (0146F3, 0148BF, 0B384F) may be
live data: don't use them.

## Text ranges

| Range | Contents |
|---|---|
| 008845-00886C | default ranking names |
| 030000-036CAB | tilemap records' data (`tilemaps.md`) |
| 00D20C-00D801 | the record table |
| 0A2740-0AF2D6, 050013-05285A, 060013-0627xx, 07000D-070Dxx | background maps (`screens.md`) |
| 01538E, 02107D, 03A99B | raw 2bpp fonts (`graphics-format.md`) |
| 02C66D-02C828 | staff-roll script |
| 03B19B on | debug strings (not translated) |
| the nine packed runs | all other glyphs (`graphics-format.md`) |

## Save RAM (partly verified)

| Offset | Contents |
|---|---|
| 0000 | `00-0F`, then `B_DAMAN Ver 0.1 ` (signature) |
| 0052 | five ranking names, 8 bytes each (`text.md`) |
| 0098-009A | file slot used flags; setting them by hand opens the confirm box (**verified** in game) |
| 028C | last slot chosen |
| 1FF0 | `0F-00` (end signature) |

Scores, options and edited stages are in between, not mapped. No checksum seen: the hand-set flags were accepted while
the game ran (a cold boot with an edited save is not tested).
