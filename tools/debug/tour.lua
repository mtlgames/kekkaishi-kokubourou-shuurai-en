-- QA tour of one scene (run by tools/tour.py, together with warp.lua): from the warp's arrival on, play STEPS and shoot the end of every
-- waiting step; dump video memory with each shot and when something new shows (looked at every DUMP frames, default 5, 0 = no dumps),
-- so that seen.py can tell which redrawn labels were on screen.
--   STEPS = "60 -;6 t128,96;120 -": frames and keys as in emu.py routes
--   ARG0 = first argument of a screen warp.lua starts with 0 (lobby: 0-3 the mini-game, 4 the co-op boss rush)
--   FLAGS = "32,33": story flags to set until the scene is up (what a stage hands to the result screen)
--   FINISH = 0x1000000 wins, 0x2000000 loses the stage 400 frames after arrival
--   PATCH = file from tour.py: signature of a script, then "offset words" lines to write into it once it is loaded (screens the
--   game shows only with a second DS); PMODE = the mode that runs the script
local SYS, GP = 0x21125E8, 0x211624C
local rd, wr = memory.readdword, memory.writedword
local log, stop, at, steps, waited, shots = L.log, L.stop, nil, {}, false, 0
for n, spec in STEPS:gmatch("(%d+) ([^;]+)") do steps[#steps + 1] = { spec, tonumber(n) } end
L.stop = function() end  -- warp.lua stops at its proof shot, a tour goes on
L.log = function(s)
  log(s)
  if s:match("^WARP ") then at = L.frame end
end

local sig, words = nil, {}
if PATCH then
  for line in io.lines(PATCH) do
    local t = {}
    for w in line:gmatch("%x+") do t[#t + 1] = tonumber(w, 16) end
    if not sig then sig = t else words[#words + 1] = t end
  end
end
local function patch()
  for a = 0x2160000, 0x23C0000, 4 do
    if rd(a + 0x10) == sig[1] and rd(a + 0x14) == sig[2] then
      local ok = true
      for i, w in ipairs(sig) do ok = ok and rd(a + 0xC + 4 * i) == w end
      if ok then
        for _, t in ipairs(words) do
          for i = 2, #t do wr(a + t[1] + 4 * (i - 2), t[i]) end
        end
        log(string.format("PATCHED %x frame %d", a, L.frame))
        sig = nil
        return
      end
    end
  end
end

-- CELLS = { sig = {offset, word, ..} of the cell table (not its pointers: the game rewrites them), size = of an entry, at = cell,
-- show = {cells} }: once the bank is in memory, the sprite showing cell `at` shows the next of `show` at every waiting step (labels
-- only a rare state shows)
local cellbase
local function findcells()
  local s = CELLS.sig
  for a = 0x2100000, 0x23FF000, 4 do
    local i = 1
    while i <= #s and rd(a + s[i]) == s[i + 1] do i = i + 2 end
    if i > #s then
      log(string.format("CELLS %x frame %d", a, L.frame))
      return a
    end
  end
end
local function nextcell()
  cellbase = cellbase or findcells()
  local c = cellbase and table.remove(CELLS.show, 1)
  if c then
    for o = 0, CELLS.size - 4, 4 do wr(cellbase + CELLS.at * CELLS.size + o, rd(cellbase + c * CELLS.size + o)) end
    log("CELL " .. c)
  end
end

-- a dump takes long: only when a sprite tile number is up that wasn't before, or the backgrounds are set up differently
local known = {}
local function changed()
  local new = false
  local function see(k) if not known[k] then known[k] = true; new = true end end
  for e = 0, 1 do
    see(string.format("%d %x %x %x", e, rd(0x4000000 + e * 0x1000), rd(0x4000008 + e * 0x1000), rd(0x400000C + e * 0x1000)))
    for a = 0x7000000 + e * 0x400, 0x70003F8 + e * 0x400, 8 do
      local v = rd(a)
      if math.floor(v / 256) % 4 ~= 2 then see(e * 0x10000 + memory.readword(a + 4)) end
    end
  end
  return new
end

L.on_frame(function(n)
  if ARG0 and rd(0x2027668) == 0xE3A00000 then wr(0x2027668, 0xE3A00000 + ARG0) end  -- warp.lua's any_mode, not run yet
  if n > 5 and sig and rd(SYS + 0x18) == PMODE then patch() end
  if n > 5 and FLAGS and (not at or n <= at + 2) and rd(GP) >= 0x2000000 then  -- the flow clears some as the screen starts
    for f in FLAGS:gmatch("%d+") do
      local a, b = rd(GP) + 0x94 + math.floor(f / 8), 2 ^ (f % 8)
      local v = memory.readbyte(a)
      if math.floor(v / b) % 2 == 0 then memory.writebyte(a, v + b) end
    end
  end
  if not at or n == at then return end
  if FINISH and n == at + 400 then  -- as warp.lua does for the result and retry scenes
    local g = rd(GP)
    wr(g, rd(g) + FINISH); wr(g + 0x1FC, 0x1E)
  end
  local shoot = L.route_done() and waited
  if DUMP ~= 0 and (shoot or (n - at) % (DUMP or 5) == 0 and changed()) then L.dump_ppu(string.format("d%06d", n)) end
  if not L.route_done() then return end
  if shoot then
    shots = shots + 1
    L.shot(string.format("s%02d.png", shots))
  end
  local s = table.remove(steps, 1)
  if not s then log("TOUR DONE " .. shots); stop(); return end
  L.press(s[1], s[2])
  if CELLS and s[1] == "-" and shots >= CELLS.after then nextcell() end
  waited = s[1] == "-"
end)
