-- Named scenes for warp.lua. scenes.tsv lists the same names with the RAM flag, frame budget and survey rows.
-- id, param   screen id and parameter (docs/re/screens.md)
-- init        bytes written at the warp, before the screen starts (save RAM: used slots, best scores)
-- poke        bytes written at frame 200
-- at          { {pc, addr, value}, .. } bytes written each time pc runs: values the screen has just computed
-- keys        the scene's own route, from the warp on (warp = frame 124)
-- maps, last  tilemap records that must have been drawn; the one drawn last
-- code, objs  code addresses that must have run; object types that must be alive
local S = {}

-- Character select and my B-Daman
S.char_battle = { id = 0x18, maps = { 0x00 } }
S.char_duel = { id = 0x01, maps = { 0x00 } }
S.char_normal = { id = 0x1D, maps = { 0x00 } }
local OK = "6 a;60 -;"
S.my_body = { id = 0x1B, keys = "300 -;" .. OK, maps = { 0x01 }, last = 0x05 }
S.my_limbs = { id = 0x1B, keys = "300 -;" .. OK:rep(2), maps = { 0x02 }, last = 0x05 }
S.my_face = { id = 0x1B, keys = "300 -;" .. OK:rep(3), maps = { 0x03 }, last = 0x06 }
S.my_sure = { id = 0x1B, keys = "300 -;" .. OK:rep(4), maps = { 0x04 }, last = 0x08 }
S.char_again = { id = 0x1B, keys = "300 -;" .. OK:rep(5), maps = { 0x0B }, last = 0x08 }

-- Certificate: rank ($0DB1) picks the rank name (0C-15) and the comment (72-7B)
for r = 0, 9 do
  S["cert_" .. r] = { id = 0x02, at = { { 0x82AC87, 0x7E0DB1, r } }, maps = { 0x0C + r, 0x72 + r } }
end
S.cert_real = { id = 0x09, maps = { 0x0C } }
S.cert_duel = { id = 0x90, maps = { 0x0C } }  -- 90 is an empty lead-in that goes on to 09 by itself

-- Level certified: rank picks four pieces (table 81:B1CF)
local PIECES = { [0] = 0x2D, 0x2F, 0x30, 0x32, 0x34, 0x35, 0x36, 0x37, 0x3A, 0x3B }
local LINE = { [0] = 0x3C, 0x3C, 0x3C, 0x3C, 0x3D, 0x3D, 0x3D, 0x3E, 0x3E, 0x3F }
for r = 0, 9 do
  S["level_cert_" .. r] = {
    id = 0x19, at = { { 0x81B13A, 0x7E0DB1, r }, { 0x81B166, 0x7E0DB1, r } }, maps = { PIECES[r] }, last = LINE[r],
  }
end

-- Level select and score tables
S.level_normal = { id = 0x07, maps = { 0x43, 0x22 } }
for n = 2, 10, 2 do  -- even levels are on the map's other half
  S["level_" .. n] = { id = 0x07, keys = "300 -;" .. ("6 right;80 -;"):rep(n - 1), maps = { 0x21 + n } }
end
S.level_duel = { id = 0x05, maps = { 0x43, 0x22 } }
S.level_result = { id = 0x06, maps = { 0x22, 0x6D } }
S.level_score = { id = 0xA1, maps = { 0x22, 0x6D } }
S.level_save = { id = 0xA3, maps = { 0xB2 } }

-- Duel result: compare $7E:207A (1P) with 207C
S.duel_win = { id = 0x91, at = { { 0x81B282, 0x7E207A, 9 } }, code = { 0x81B2A6 } }
S.duel_lose = { id = 0x91, at = { { 0x81B282, 0x7E207C, 9 } }, last = 0x40 }
S.duel_draw = { id = 0x91, last = 0x42 }
-- Scores as a real duel has them, 9600 to 8400: the second one's thousands stand right after the word between them
S.duel_points = { id = 0x91, code = { 0x81B2A6 }, at = { { 0x81B1FF, 0x7E207A, 0x80 }, { 0x81B1FF, 0x7E207B, 0x25 },
  { 0x81B1FF, 0x7E207C, 0xD0 }, { 0x81B1FF, 0x7E207D, 0x20 } } }

-- Master's messages
S.master_parts = { id = 0x9D }
S.master_cheer = { id = 0x9F }
S.master_save = { id = 0xA2 }

-- Tutorial demos: one bubble per scene; the frame budget stops while it is up
local DEMO = { [0x92] = { 0x52, 0x53, 0x54, 0x55, 0x56 }, [0x94] = { 0x57, 0x58, 0x59 }, [0x95] = { 0x5A, 0x5B },
  [0x96] = { 0x5C, 0x5D }, [0x97] = { 0x5E, 0x5F }, [0x98] = { 0x60, 0x61, 0x62 } }
for id, bubbles in pairs(DEMO) do
  for _, m in ipairs(bubbles) do S[string.format("demo_%02x", m)] = { id = id, last = m } end
end

-- Rankings
S.ranking = { id = 0x08 }
S.ranking_check = { id = 0x03 }
S.ranking_ladder = { id = 0x99, last = 0x7D }
S.ranking_top = { id = 0x99, last = 0x7D, at = { { 0x82BD51, 0x7E0DB1, 9 } } }  -- ranks 1 to 5

-- Options: the last of six rows is ALL CLEAR
S.options = { id = 0x04 }
S.options_mono = { id = 0x04, keys = "300 -;6 down;30 -;6 down;30 -;6 right;60 -" }
S.options_clear = { id = 0x04, keys = "300 -;6 up;30 -;6 a;60 -", maps = { 0xA0 } }

-- Edit mode: Select steps through the ten tools; the last one asks to save
local TOOL = "20 -;6 select;"
S.edit = { id = 0x0B }
S.edit_speed = { id = 0x0B, keys = "300 -;6 a;200 -" }
local SAVE = "300 -;6 a;120 -;" .. TOOL:rep(9) .. "40 -;6 a;60 -"
S.edit_save = { id = 0x0B, keys = SAVE, maps = { 0x83 } }
S.edit_back = { id = 0x0B, keys = SAVE .. ";5 right;30 -;6 a;200 -", maps = { 0xB0 } }  -- the help text is drawn again

-- Normal stage: pause, GO!, PERFECT!, MISS
S.stage_go = { id = 0x20 }
S.stage_pause = { id = 0x20, keys = "476 -;6 start;60 -", maps = { 0xAB } }
-- Endless mode (bit 40 of $0D76) shows the best record at the stage start
S.stage_best = { id = 0x20, at = { { 0x82E4E7, 0x7E0D76, 0x40 } }, maps = { 0xB8 } }
S.stage_perfect = { id = 0x20, keys = "976 -;4 a;200 -" }
S.stage_miss = { id = 0x20, keys = "950 -;70 left;4 a;200 -" }
-- Stage 40: the striped egg holds a sign instead of a dinosaur (object type 36 with 2 in $46)
S.stage_egg = { id = 0x47, keys = "886 -;70 left;12 -;6 a;200 -", objs = { 0x36 } }

-- File select: $30:6098-9A used flags
local USED = { [0x306098] = 1, [0x306099] = 1, [0x30609A] = 1 }
S.file_empty = { id = 0x12, maps = { 0xBE, 0xBD } }
S.file_used = { id = 0x12, init = USED }
S.file_restart = { id = 0x12, init = USED, keys = "300 -;6 a;60 -", maps = { 0xBF } }
S.file_clear = { id = 0x12, init = USED, keys = "300 -;6 up;60 -;6 a;60 -", maps = { 0xBB } }
S.file_clear_ask = { id = 0x12, init = USED, keys = "300 -;6 up;60 -;6 a;60 -;6 a;60 -", maps = { 0xC3 } }

-- Battle set-up
S.rules = { id = 0x14 }
S.players = { id = 0x15 }
S.com_level = { id = 0x0F }
-- Name entry: the bottom row holds the three page tabs
local TABS = "330 -;" .. ("5 down;25 -;"):rep(9)
S.name_hiragana = { id = 0x1A }
S.name_katakana = { id = 0x1A, keys = TABS .. ("5 right;25 -;"):rep(2) .. "5 a;60 -" }
S.name_latin = { id = 0x1A, keys = TABS .. ("5 right;25 -;"):rep(3) .. "5 a;60 -" }
-- The English build's 8 letters: ABCDEabc; three erased and one typed; END, which leads on to the ranking
local TYPED = "330 -;" .. ("6 a;20 -;5 right;25 -;"):rep(8)
local FIXED = TYPED .. ("6 b;20 -;"):rep(3) .. "6 a;20 -;"
S.name_typed = { id = 0x1A, keys = TYPED .. "60 -" }
S.name_fixed = { id = 0x1A, keys = FIXED .. "60 -" }
S.name_done = { id = 0x1A, keys = FIXED .. "5 up;25 -;5 right;25 -;6 a;400 -" }

-- Custom parts: down picks head, body, feet, ball; right steps through that slot's parts
for row, count in ipairs({ 2, 3, 2, 2 }) do
  for col = 1, count do
    S[string.format("part_%d_%d", row, col)] = {
      id = 0x1F, objs = { 0x18 }, keys = "330 -;" .. ("5 down;30 -;"):rep(row - 1) .. ("5 right;40 -;"):rep(col - 1),
    }
  end
end

-- Battle and endings
-- $0E0B is the clock in seconds: 0F spawns HURRY UP! (code 80:B158), 2D the roulette when $0E17 is on (80:B17B), 00
-- the end of the battle (80:B166), a draw when the scores at $0E49 are equal
S.battle_1 = { id = 0x13 }
S.battle_roulette = { id = 0x13, poke = { [0x7E0E0B] = 0x2E, [0x7E0E17] = 1 }, code = { 0x80B180 } }
-- Parts roulette: after a won round with custom parts on ($0E14) and fewer wins than the match needs ($0E12)
S.battle_parts = { id = 0x13, poke = { [0x7E0E0B] = 2, [0x7E0E14] = 1, [0x7E0E12] = 3 },
  at = { { 0x80B166, 0x7E0E49, 1 } }, code = { 0x80B166, 0x81D782 } }
-- What the parts roulette stops at ($0E16, compared at 81:F162): a part, whose message "... ON!" is an object of its own
-- (types 25-28, all run by 81:D73D), 4 the question mark ("????? ON!", no Japanese), 5 the blank, which ends the roulette
for name, v in pairs({ battle_on_blade = 0, battle_on_bomb = 1, battle_on_wing = 2, battle_blank = 5 }) do
  S[name] = { id = 0x13, poke = S.battle_parts.poke, at = { { 0x80B166, 0x7E0E49, 1 }, { 0x81F162, 0x7E0E16, v } },
    code = v == 5 and { 0x81F170 } or { 0x81D782, 0x81D749 } }
end
S.battle_draw = { id = 0x13, poke = { [0x7E0E0B] = 2 }, code = { 0x80B166 } }
S.battle_won = { id = 0x13, poke = { [0x7E0E0B] = 2 }, at = { { 0x80B166, 0x7E0E49, 1 } }, code = { 0x80B166 } }
S.battle_2 = { id = 0x17 }
S.battle_demo = { id = 0x88 }
S.victory_2p = { id = 0x0A }
S.victory_3p = { id = 0x0D }
S.victory_4p = { id = 0x0E }
S.victory_1p = { id = 0x1C }
S.ending = { id = 0x9A }
-- Staff roll from a line on; the name has its record number in the original's script. A line rises 1 pixel every 4 frames;
-- each window ends about 1080 frames after its first line, with that line near the top, so every line of the roll is in
-- some final shot.
for n, line in pairs({ [0] = 0x0A, [4] = 0x02, [10] = 0x06, [15] = 0x0B, [21] = 0x0F, [32] = 0x13, [40] = 0x16, [51] = 0x1A,
                       [58] = 0x1F, [68] = 0x25, [76] = 0x27, [86] = 0x2D, [98] = 0x34, [102] = 0x36, [105] = 0x37 }) do
  S["staff_" .. n] = { id = 0x9B, objs = { 0x32 }, staff = line }
end

return S
