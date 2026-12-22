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

**Verified** (phase 4: the frames decode to the words with the tiles of the battle scenes). They are ordinary frames, one 16x16
sprite per letter. Phase 1 missed them because a frame's tile numbers are relative: each object adds its own tile offset.

| Frames | Words | Tile offset |
|---|---|---|
| type 0E, 00-05 | BATTLE, START!, HURRY UP!, そこまで！, ひきわけー, パーツルーレット | +0x80 in battle, +0x40 on stage screens |
| type 0E, 06 | STOP! after the parts roulette (state 0A of the object, `81:DA31`, sets animation 6; read from the code) | +0x80 |
| type 0D | nP WIN! | |
| type 1B, 04-05 | ステレオ, モノラル | +0x40 |
| type 10, 05 | スカ, the blank of the parts roulette; 00-04 are its other pictures | +0x40 |
| types 25, 26, 27 | the part that was won: ビーダーブレード, パワーウィング, ジャイアントボム, each with ＯＮ！; type 28 is "????? ON!" | +0x100 |
| type 36, 23-29 | スカ on the sign in a dud egg (`$46` = 2), the same three sprites in all seven frames | +0x120 |
| type 2F, 08-0B | お し ま い on the ending's bombs; 04-07 and 0C-0F are the same letters in two other sizes | +0x100 |

- Changing a word's length means editing its frame, which `image.py` can grow and move. No code patch is needed.
- **Trap:** stage screens draw PERFECT! with frame 0E/05, the one that is パーツルーレット in battle. A new letter layout for one
  changes the other.

Spawn table at `81:8D23`, 8 bytes per spawn id: type first, frame variant last. `16` = 0E/1, `17` = 0E/2, `18-1B` = 0D/0-3,
`1C` = 0E/3, `1E` = 0E/4. (The variant is an animation number, not the frame number.) Callers: `80:B166`, `81:D986`, `81:D782`.

Which sheet an object type loads: word table at `81:96AC` (type to entry; FFFF = none, 8001 = the scene's own sheet), entries at
`CB:0207` (4 bytes: block count, 24-bit pointer). The parts roulette stops at `7E:0E16` (0 blade, 1 bomb, 2 wing, 4 "?????", 5
blank; compared at `81:F162`); `81:D73D` runs the messages for 180 frames. Eggs: stages 24 and 40 (screens 37, 47).

## Staff roll (verified: the whole roll was recorded, and the script parses to its end byte)

Script at `82:C66D`, 4-byte records, read by the type `32` spawner around `82:C585`:

| First byte | Record |
|---|---|
| line id | show frame `id` of type 32; delay; tile offset (08 = +0x100); 00 (object field `$46`) |
| `FD` | wait `delay` |
| `FE` | load glyph sheet n (last byte, 1-based) from the pointer list at `82:C826`; delay |
| `FF` | end |

A line id is an animation of type 32 (3 bytes: frame, delay, FF), not a frame number. Frames with bit 0x10 set use tile offset
+0x100. Loader `82:C5F1` puts sheet k in slot k % 16, VRAM word 2000 + slot * 200 (2 packed blocks); the first sheets come from
the screen's own load. `tools/script.py` rebuilds this (`staff_layout`), and all 58 lines read as in the survey.

Line ids run 00-3A; `38` is never shown. Each sheet replaces a slot of sprite tiles, so a line's frame only reads right while its own sheets are loaded. The roll
lasts about 13700 frames, then the game resets to the Hudson logo.
