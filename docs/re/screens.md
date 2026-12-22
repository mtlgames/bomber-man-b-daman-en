# Screens

**Verified** by warping to each id kind from a cold boot (`tools/debug/tour.py`).

- Main loop: `80:8116` starts the screen whose id is in `7E:117B`, with a parameter in `7E:117F`. Boot sets id 10.
- Warp: write the id at the first pass through `80:8116` (`tools/debug/warp.lua`). Any screen opens in about 130 frames,
  drawn by about 250. Ids `00-A3` are valid; `A4` and up are garbage.
- Leftover debug menu: `80:80F9` calls `JSL 83:8000`, which runs the menu at `83:8018`. L and R change the screen id;
  `FB-FF` open bomb entry edit, move type edit, debug data, sound test, explosion parameters. **Verified** as code and
  strings; not opened in the emulator (the warp does the job).

| Id | Screen |
|---|---|
| 01 | character select (duel) |
| 02 09 | certificate: 02 fixed check version, 09 real |
| 03 08 | ranking: 03 check version, 08 real |
| 04 | options |
| 05 07 | level select: duel, normal |
| 06 | results (normal) |
| 0A 0D 0E 1C | victory: 2P, 3P, 4P, 1P |
| 0B | edit mode |
| 0C | play an edited stage |
| 0F | COM level |
| 10 11 | Hudson logo, JBA logo |
| 12 | file select |
| 13 17 88 | battle stage 1, 2, demo |
| 14 15 | battle rules, number of players |
| 16 | score board |
| 18 1D 9E A0 | character select: battle, normal, others |
| 19 | level certification (normal) |
| 1A | name entry |
| 1B | my B-Daman |
| 1E | title |
| 1F | custom parts |
| 20-83 | normal stages 1-100 (00 is also a stage) |
| 84-87 | stages of the attract demo |
| 89-8F | plain stages |
| 90 | empty lead-in after a duel; goes on to 09 by itself |
| 91 | duel result message |
| 92 94-98 | tutorial demos |
| 93 | intro with spotlights, then the title |
| 99 | B-Der ranking (ladder of ranks) |
| 9A | playable ending |
| 9B | staff roll |
| 9C | "You can not use a mouse with this game." |
| 9D | master's score message, then parts change |
| 9F | encouragement message, then title |
| A1 A3 | level score; A3 also asks to save |
| A2 | master's score message, then save |

## Debug tool and what picks each variant (verified: every one has a proof shot)

`python -X utf8 tools/debug/regen.py` opens every scene of `tools/debug/scenes.tsv` from a cold boot (state and shot in
`work/states/`), loads the stress saves, and draws every text record with the viewer. `scenes.lua` says how a scene is
reached; `warp.lua`'s header has the single-scene and viewer commands.

| Value | Picks |
|---|---|
| `0DB1` rank 0-9 | certificate name and comment (read at `82:ACCC`), level-certified pieces (table `81:B1CF`) |
| `7E:207A`, `7E:207C` | duel scores: 1P wins, 2P wins (record 40), draw (41, 42); compared at `81:B282` |
| `0E0B` battle clock, seconds | `0F` HURRY UP!, `2D` skull roulette if `0E17`, `00` そこまで！ then win or ひきわけ |
| `0E49`+n, `0E22`+n | points in the round, rounds won |
| `0E12` `0E13` `0E14` `0E17` | battle rules: rounds, time, custom parts, skull roulette |
| `0E14` on, match not over | パーツルーレット after a won round (`81:D782`) |
| `0D76` bit 40 | endless mode: 最高記録 at the stage start (`82:E4E7`) |
| `0D7D` | stage preview on (`FF`) or off |
| `30:6098-9A` | used file slots: score shown, restart and clear prompts |

The viewer repoints the per-frame call at `80:8237` to a stub in blank ROM (`80:EF00`), which calls `80:CF66` with any
record id. Records with no caller in the game (09, 0A, 45) can be seen only this way.

## Screen header and backgrounds (verified: 24 screens' uploads compared by `tools/screens.py check`)

`CD:0000` points to a table of 24-bit header pointers, one per id. Header bytes `$02` and `$03` are background sets
(1-based, 0 = none; read at `80:BB05`): 13-byte entries in the table that `CD:0015` points to (`CD:0C9A`). The entry's
first 24-bit pointer leads to a layer list: width, height, VRAM word address, 16-bit address in the same bank, ended by
a zero byte. The maps are raw tilemap words. `tools/screens.py list` prints them; `render` draws them.
