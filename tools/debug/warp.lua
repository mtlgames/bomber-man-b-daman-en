-- Warp to any scene from a cold boot. The main loop ($80:8116) starts the screen whose id is in $117B, so writing the
-- id there on the first pass opens that screen without playing. Ids: docs/re/screens.md.
--   emu.py ROM --out DIR --script tools/debug/warp.lua --var "SCENE='options'" --frames 900   named scene (scenes.lua)
--   ... --var "SCENE='view_52_92'"      record viewer: tilemap record 52 drawn by the game's own routine on screen 92
--                                       (or over a named scene: view_BF_file_restart). viewer.py runs all of them
--   ... --var SCENE_ID=0x1E [--var PARAM=0]                                                  bare screen id
-- scene_states.py also passes SCENE_FLAG/SCENE_VAL (the RAM byte proving the scene is reached). SCENE_OK needs that
-- byte and everything the scene lists in scenes.lua (records drawn, last record drawn, code reached).
-- Also logs, once each, what the screen loads (for the graphics survey):
--   MAP <id> frame n          tilemap record drawn (table $80:D20C)
--   GFX <routine> <source>    packed tile block unpacked, 24-bit ROM source
--   OBJ <type>                object type alive (sprites: docs/re/sprites.md)
-- Tiles sent to VRAM straight from ROM: add the skill's lua/probes/snes_dmalog.lua as a second --script.
-- POKE={[0x306098]=1}: write these bytes at frame POKE_FRAME (200), e.g. a used save slot (docs/re/memory.md)
-- DUMP_FRAMES={300,600}: dump VRAM/CGRAM/OAM at these frames as ppu_<frame>.*
-- MAP_DUMPS=1: also dump 24 frames after the first draw of each map, as map_<id>.*
-- No SCENE_ID and no SCENE: a plain boot (attract demo, or the route's own path), with the same logs.
local MEM = emu.memType.snesMemory
local frame, warped, seen, last_map, reached = 0, false, {}, nil, {}
local scene = {}

if SCENE and SCENE ~= "" then
  local scenes = dofile(ROOT .. "tools/debug/scenes.lua")
  local id, host = SCENE:match("^view_(%x%x)_([%w_]+)$")
  if id and host:match("^%x%x$") then
    scene = { id = tonumber(host, 16), view = tonumber(id, 16) }
  else  -- a scene, or a record drawn over a scene (a box that must be open)
    scene = scenes[host or SCENE]
    if not scene then error("warp.lua: no scene " .. (host or SCENE)) end
    if id then scene = { id = scene.id, init = scene.init, keys = scene.keys, view = tonumber(id, 16), late = true } end
  end
  SCENE_ID, PARAM = scene.id, scene.param
end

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
    for addr, v in pairs(scene.init or {}) do emu.write(addr, v, MEM) end
    warped = true
    L.log("WARP " .. string.format("%02X", SCENE_ID) .. " frame " .. frame)
    for step in (scene.keys or ""):gmatch("[^;]+") do  -- the scene's own route, from the warp on: "400 -;6 a"
      local n, spec = step:match("^%s*(%d+)%s+(%S+)%s*$")
      L.press(spec, tonumber(n))
    end
  else
    L.log("SCREEN " .. string.format("%02X", emu.read(0x7E117B, MEM)) .. " frame " .. frame)
  end
end)

-- Scene fields that act at a code address: at = { {pc, addr, value}, .. } writes a byte each time pc runs (a value the
-- screen has just computed: rank, score); code = { pc, .. } must have run for SCENE_OK.
for _, p in ipairs(scene.at or {}) do
  at(p[1], function() emu.write(p[2], p[3], MEM) end)
end
for _, pc in ipairs(scene.code or {}) do
  at(pc, function()
    reached[pc] = true
    once(string.format("CODE %06X", pc))
  end)
end

-- staff = id: start the staff roll at the script record that shows line id (4 bytes each). Earlier glyph sheets (FE) still
-- load, since later lines use them; earlier lines and waits are passed over. The English build has the script at another
-- place: the operand at 82:C598 tells.
if scene.staff then
  local base, first = 0x820000 | emu.read(0x82C599, MEM) | emu.read(0x82C59A, MEM) << 8, 0
  while emu.read(base + first * 4, MEM) ~= scene.staff do first = first + 1 end
  at(0x82C585, function()
    local d = emu.getState()["cpu.d"]
    local function index() return emu.read(d + 0x4A, MEM) | emu.read(d + 0x4B, MEM) << 8 end
    local i = index()
    if i >= first then
      once("STAFF " .. scene.staff)
      reached.staff = true
      return
    end
    while i < first and emu.read(base + i * 4, MEM) ~= 0xFE do i = i + 1 end
    emu.write(d + 0x4A, i & 0xFF, MEM)
    emu.write(d + 0x4B, i >> 8, MEM)
    emu.write(d + 0x49, 0, MEM)
  end)
end

local due = {}  -- frame -> map ids to dump
at(0x80D1BA, function()
  local id = emu.getState()["cpu.a"] & 0xFF
  last_map = id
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

-- Object dispatcher: Y = type * 3. It runs for every object of every frame and getState() is slow, so a named scene only
-- looks until it has seen the types it lists.
local wanted = {}
for _, t in ipairs(scene.objs or {}) do wanted[t] = true end
at(0x818223, function()
  if SCENE and not next(wanted) then return end
  local t = emu.getState()["cpu.y"] // 3
  wanted[t] = nil
  once(string.format("OBJ %02X", t))
end)

-- Record viewer. The per-frame call at $80:8237 (JSL $81:8000) is pointed at a stub in blank ROM ($80:EF00) that makes
-- that call, then draws the record whose id is in the mailbox through $80:CF66. Only the emulated ROM is changed.
local PRG, HOOK, STUB = emu.memType.snesPrgRom, 0x8237, 0xEF00
local MAILBOX = 0x7EFFF0  -- id, then 1 = draw it. A game write after the viewer is armed stops the run
local VIEW_AT = scene.late and 520 or 420  -- frames after the warp: screens are drawn by about 250, open boxes by 450
local viewed
local function arm_viewer()
  local function expect(a, bytes)
    for i, b in ipairs(bytes) do
      if emu.read(a + i - 1, PRG) ~= b then error(string.format("viewer: ROM changed at %06X", a + i - 1)) end
    end
  end
  local function put(a, bytes) for i, b in ipairs(bytes) do emu.write(a + i - 1, b, PRG) end end
  local stub = {
    0x22, 0x00, 0x80, 0x81,              -- JSL $818000
    0x08, 0xE2, 0x20, 0xC2, 0x10,        -- PHP : SEP #$20 : REP #$10
    0xAF, 0xF1, 0xFF, 0x7E, 0xF0, 0x0E,  -- LDA $7EFFF1 : BEQ done
    0xA9, 0x00, 0x8F, 0xF1, 0xFF, 0x7E,  -- LDA #0 : STA $7EFFF1
    0xAF, 0xF0, 0xFF, 0x7E,              -- LDA $7EFFF0
    0x22, 0x66, 0xCF, 0x80,              -- JSL $80CF66
    0x28, 0x6B,                          -- done: PLP : RTL
  }
  local blank = {}
  for i = 1, #stub do blank[i] = 0xFF end
  expect(HOOK, { 0x22, 0x00, 0x80, 0x81 })
  expect(STUB, blank)
  put(STUB, stub)
  put(HOOK, { 0x22, STUB & 0xFF, STUB >> 8, 0x80 })
  L.on_write(MAILBOX, MAILBOX, function() error("viewer: the game writes the mailbox; pick another address") end)
end

-- Cells of record id whose word in VRAM differs from the record's tilemap in ROM (0 = drawn whole).
local function cells_wrong(id)
  local r = 0x80D20C + id * 7
  local function word(a) return emu.read(a, MEM) | emu.read(a + 1, MEM) << 8 end
  local vram, cols, rows = word(r), emu.read(r + 2, MEM) // 2, emu.read(r + 3, MEM)
  local src, bad = word(r + 4) | emu.read(r + 6, MEM) << 16, 0
  for y = 0, rows - 1 do
    for x = 0, cols - 1 do
      local v = (vram + y * 32 + x) * 2 % 0x10000
      local got = emu.read(v, emu.memType.snesVideoRam) | emu.read(v + 1, emu.memType.snesVideoRam) << 8
      if got ~= word(src + (y * cols + x) * 2) then bad = bad + 1 end
    end
  end
  return bad
end

-- VIEWS={0x52,0x53,..} shows several records in one boot, each on a fresh copy of the screen (a savestate); without it
-- just the scene's own. Each gets a shot view_<id>.png and a line "VIEW <id> ok" or "VIEW <id> WRONG n cells".
local VIEW_FOR = 8  -- frames; edit mode redraws its blinking label every 20, so a longer hold loses the record
local function view_draw(id)
  emu.write(MAILBOX, id, MEM)
  emu.write(MAILBOX + 1, 1, MEM)
end
local function view_step(t)
  local ids = VIEWS or { scene.view }
  if t < 0 or t % VIEW_FOR ~= 0 then return end
  local i = t // VIEW_FOR
  if i == 0 then
    arm_viewer()
    if #ids > 1 then L.save_state(OUT .. "view.mss", function() view_draw(ids[1]) end) else view_draw(ids[1]) end
    return
  end
  if ids[i] then
    local bad = cells_wrong(ids[i])
    if last_map ~= ids[i] then bad = bad .. " (not drawn last)" end
    L.log(string.format("VIEW %02X %s", ids[i], bad == 0 and "ok" or "WRONG " .. bad .. " cells"))
    L.shot(string.format("view_%02X.png", ids[i]))
    viewed = bad == 0
  end
  if ids[i + 1] then L.load_state(OUT .. "view.mss", function() view_draw(ids[i + 1]) end)
  elseif VIEWS then L.stop() end
end

local function has_all()
  for _, id in ipairs(scene.maps or {}) do
    if not seen[string.format("MAP %02X", id)] then return false end
  end
  for _, pc in ipairs(scene.code or {}) do
    if not reached[pc] then return false end
  end
  for _, t in ipairs(scene.objs or {}) do
    if not seen[string.format("OBJ %02X", t)] then return false end
  end
  if scene.staff and not reached.staff then return false end
  if scene.last and last_map ~= scene.last then return false end
  if scene.view and not viewed then return false end
  return true
end

-- once() keys carry no frame, so seen[] answers "was it drawn at all"
local ok_last, warp_frame
L.on_frame(function(n)
  frame = n
  if warped and not warp_frame then warp_frame = n end
  for addr, v in pairs(n == (POKE_FRAME or 200) and (scene.poke or POKE) or {}) do emu.write(addr, v, MEM) end
  if scene.view and warp_frame then view_step(n - warp_frame - VIEW_AT) end
  for _, id in ipairs(due[n] or {}) do L.dump_ppu(string.format("map_%02X", id)) end
  due[n] = nil
  for _, f in ipairs(DUMP_FRAMES or {}) do
    if n == f then L.dump_ppu(string.format("ppu_%06d", n)) end
  end
  if SCENE_FLAG then
    local ok = (warped or not SCENE_ID) and emu.read(SCENE_FLAG, MEM) == SCENE_VAL and has_all()
    if ok ~= ok_last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      ok_last = ok
    end
  end
end)
