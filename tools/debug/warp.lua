-- Warp to any screen from a cold boot. The main loop ($80:8116) starts the screen whose id is in $117B, so writing the
-- id there on the first pass opens that screen without playing. Ids: docs/re/screens.md.
--   emu.py ROM --out DIR --script tools/debug/warp.lua --var SCENE_ID=0x1E [--var PARAM=0] --frames 900
-- Also logs, once each, what the screen loads (for the graphics survey):
--   MAP <id> frame n          tilemap record drawn (table $80:D20C)
--   GFX <routine> <source>    packed tile block unpacked, 24-bit ROM source
--   OBJ <type>                object type alive (sprites: docs/re/sprites.md)
-- Tiles sent to VRAM straight from ROM: add the skill's lua/probes/snes_dmalog.lua as a second --script.
-- POKE={[0x306098]=1}: write these bytes at frame POKE_FRAME (200), e.g. a used save slot (docs/re/memory.md)
-- DUMP_FRAMES={300,600}: dump VRAM/CGRAM/OAM at these frames as ppu_<frame>.*
-- MAP_DUMPS=1: also dump 24 frames after the first draw of each map, as map_<id>.*
-- No SCENE_ID: a plain boot (attract demo, or the route's own path), with the same logs.
local MEM = emu.memType.snesMemory
local frame, warped, seen = 0, false, {}

local function once(line)
  if not seen[line] then
    seen[line] = true
    L.log(line .. " frame " .. frame)
  end
end

local function at(addr, fn) L.on_exec(addr, addr, fn) end

at(0x808116, function()
  if not warped and SCENE_ID then
    emu.write(0x7E117B, SCENE_ID, MEM)
    emu.write(0x7E117F, PARAM or 0, MEM)
    warped = true
    L.log("WARP " .. string.format("%02X", SCENE_ID) .. " frame " .. frame)
  else
    L.log("SCREEN " .. string.format("%02X", emu.read(0x7E117B, MEM)) .. " frame " .. frame)
  end
end)

local due = {}  -- frame -> map ids to dump
at(0x80D1BA, function()
  local id = emu.getState()["cpu.a"] & 0xFF
  local line = string.format("MAP %02X", id)
  if not seen[line] and MAP_DUMPS then
    local f = frame + 24  -- the upload is queued, and text tiles can arrive just after the map
    due[f] = due[f] or {}
    table.insert(due[f], id)
  end
  once(line)
end)

for name, addr in pairs({ bpp2 = 0x809CD3, bpp4 = 0x809BB1, bpp4b = 0x809D38, bpp8 = 0x809C42 }) do
  at(addr, function()
    local d = emu.getState()["cpu.d"]
    local p = emu.read(d + 0x5F, MEM) | emu.read(d + 0x60, MEM) << 8 | emu.read(d + 0x61, MEM) << 16
    once(string.format("GFX %s %06X", name, p))
  end)
end

at(0x818223, function()  -- object dispatcher: Y = type * 3
  once(string.format("OBJ %02X", emu.getState()["cpu.y"] // 3))
end)

L.on_frame(function(n)
  frame = n
  for addr, v in pairs(n == (POKE_FRAME or 200) and POKE or {}) do emu.write(addr, v, MEM) end
  for _, id in ipairs(due[n] or {}) do L.dump_ppu(string.format("map_%02X", id)) end
  due[n] = nil
  for _, f in ipairs(DUMP_FRAMES or {}) do
    if n == f then L.dump_ppu(string.format("ppu_%06d", n)) end
  end
end)
