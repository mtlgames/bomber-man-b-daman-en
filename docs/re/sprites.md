# Objects and sprites

## Objects (verified by hook)

Each object is a $80-byte direct page. Type in `$08`; dispatcher at `81:8223`, handler table `81:94F0` (3 bytes per type,
types 00-48). Spawn: `JSL 81:85C7` with a spawn id in A (numbered differently from the types). `tools/debug/warp.lua`
logs the types alive on a screen (`OBJ`).

| Type | Seen as |
|---|---|
| 06 | file select, players, rules, COM level: digits, ON/OFF, MAN/COM |
| 08 0E 0F 09 0A | battle |
| 15 | master's message screens |
| 16 | victory |
| 18 | parts screen: part pictures, names (frames 08-10) |
| 1B | option values |
| 32 | staff roll line |

## Frames (verified: parts, option values and staff lines render correctly)

`C0:0C49 + type * 6` = 24-bit animation table, 24-bit frame table. A frame table is a list of 24-bit frame pointers. A
frame is a count n, then n entries of 4 bytes: y (signed), x (signed), tile and attribute word. Bit 12 of the word set
= 16x16 sprite, clear = 8x8 (the game turns it into the OAM size bit).

`tools/sprites.py render TYPE OUT.png --ppu PREFIX` draws every frame with a dump's tiles.

Per-screen sprite sheets are listed from `CB:000F`; sheet directory at `CB:0000`.

## Battle and stage labels

BATTLE, START!, パーツルーレット, HURRY UP!, そこまで, ひきわけ, STAGE nn, PERFECT!: one 16x16 sprite per letter. A
search of all frames found none that spells one of these words (PERFECT! not searched), so the code places the letters (**not traced yet**; the letters and their order are verified from
OAM for START!). Find that code before changing word lengths (phase 5).

Where to start looking (**verified** as the calls that make the labels appear; the letter code itself is not read yet):
spawn id `16` is そこまで！ (`80:B166`), `1C` HURRY UP!, `17` ひきわけ and `18-1B` nP WIN! (`81:D986`), `1E`
パーツルーレット (`81:D782`).

## Staff roll (verified: the whole roll was recorded, and the script parses to its end byte)

Script at `82:C66D`, 4-byte records, read by the type `32` spawner around `82:C585`:

| First byte | Record |
|---|---|
| line id | show frame `id` of type 32; delay; x; y |
| `FD` | wait `delay` |
| `FE` | load glyph sheet n (last byte, 1-based) from the pointer list at `82:C826`; delay |
| `FF` | end |

Line ids run 00-3A; `38` is never shown. Each sheet replaces a slot of sprite tiles, so a line's frame only reads right while its own sheets are loaded. The roll
lasts about 13700 frames, then the game resets to the Hudson logo.
