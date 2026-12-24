-- Debug warp: cold boot, then drive the game's own mode loop to one screen (docs/re/flow.md).
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='event_s3'" --frames 9000 --shot-every 60 --sheet
--   scene names: see the end of this file; tools/debug/scenes.tsv lists them all with their proof byte.
--   options, each --var NAME=1: GOD (mission can't fail), STAY (don't stop at the scene: run to --frames), TAP (tap on
--   through the scene every 60 frames)
-- How: every screen is a "mode" (SYS+0x18). A screen ends when SYS+0x2C turns 0x80 and leaves its answer in G+0x74.
-- The warp waits until a screen runs, writes the answer the player would have given, and ends it; the game does the rest.
local SYS, GP, PLP = 0x21125E8, 0x211624C, 0x2113E8C
local MODE, STATE, ERR = SYS + 0x18, SYS + 0x2C, SYS + 0x34
local rd, wr = memory.readdword, memory.writedword
local function G(o) return rd(GP) + o end
local function flag(n, on)  -- story flags, one bit each; 0x40-0x7F are shared by all save slots
  local a, b = G(0x94) + math.floor(n / 8), 2 ^ (n % 8)
  local v = memory.readbyte(a)
  if (math.floor(v / b) % 2 == 1) ~= on then memory.writebyte(a, v + (on and b or -b)) end
end
local function gbit(b, on)
  local v = rd(G(0))
  if (math.floor(v / b) % 2 == 1) ~= on then wr(G(0), v + (on and b or -b)) end
end

-- everything a finished file has unlocked: characters, mini-games, boss rush, sound test
local function unlock()
  for _, n in ipairs({ 0x40, 0x42, 0x43, 0x44, 0x45, 0x46, 0x47, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69 }) do flag(n, true) end
end
-- save slot 0 in use, values of a new game (0x201F924), so the story branch neither asks nor starts a file
local function file(player, story)
  local slot = rd(PLP) + 0x118
  wr(slot, 1)
  wr(G(0x8C), 0); wr(G(0x90), slot)
  wr(G(0x1C), player); wr(G(0x38), story); wr(G(0x3C), 5)
  wr(G(0x30), 0x32); wr(G(0x34), 0x1F4); wr(G(0x40), 0x64); wr(G(0x44), 0x12C)
  wr(G(0x48), player == 0 and 204 or 409); wr(G(0x4C), 0); wr(G(0x50), 0)
end

-- The options branch of the main menu (0x2027668) runs mode 9 once; it hasn't been executed yet, so patch its constants.
local function any_mode(m, a, b, c)
  wr(0x2027668, 0xE3A00000 + (a or 0))  -- mov r0, #a
  wr(0x2027674, 0xE3A01000 + (b or 0))  -- mov r1, #b
  wr(0x2027680, 0xE3A02000 + m)         -- mov r2, #m
  wr(0x2027688, 0xE3A02000 + (c or 0))  -- mov r2, #c
end

local LOGO, TITLE, TMENU, CHRSEL, DATASEL, MAIN, PROLOGUE, CHAPTER, EVENT, STAGE, RETRY, RESULT, EPILOGUE, OPEN =
  4, 5, 0x1E, 6, 7, 0xD, 0xA, 0x22, 0xE, 1, 0xC, 0x10, 0xB, 0x1C
local MGMENU, LOBBY, RANKING, BOSSMENU, BOSSRUSH, STAGESEL = 0x14, 0x13, 0x19, 0x1A, 0x1B, 8

-- A scene: mode = where to stop, then
--   ans[mode] = answer for a screen on the way (default 0) or a function returning it, called just before the screen ends
--   during[mode](n) = called every frame n of a screen on the way instead of ending it
--   ready(n) = true once the scene inside the target mode is up; done = frames to stay before the proof shot (default 150)
--   route = input played on arrival
local S = {
  logo = { mode = LOGO, done = 430 },  -- the second logo page: it has the Japanese copyright line
  title = { mode = TITLE, done = 500 },  -- after the logo animation
  tmenu = { mode = TMENU },
  tmenu_all = { mode = TMENU, ans = { [TITLE] = function()
    -- 0x2025830 shows "continue" when a slot is in use
    wr(rd(PLP) + 0x118, 1); unlock(); return 0
  end } },
  chrsel = { mode = CHRSEL, ans = { [TMENU] = function() unlock(); return 0 end } },
  datasel = { mode = DATASEL, ans = { [TMENU] = 1 } },
  mainmenu = { mode = MAIN },
  mainmenu_all = { mode = MAIN, ans = { [TMENU] = function() unlock(); return 0 end } },
}
local function menu(name, mode, ans, extra)  -- a scene behind the main menu
  local s = extra or {}
  s.mode, s.ans = mode, s.ans or {}
  s.ans[MAIN] = ans
  S[name] = s
end
local function via_patch(name, m, a, b, c, before, extra)
  menu(name, m, function()
    unlock(); file(0, 1)
    if before then before() end
    any_mode(m, a, b, c)
    return 4
  end, extra)
end

menu("option", 9, 4)
menu("stagesel", STAGESEL, function() unlock(); file(0, 1); return 3 end)
menu("mgmenu", MGMENU, function() unlock(); return 1 end)
menu("bossmenu", BOSSMENU, function() unlock(); file(0, 1); return 2 end)
menu("bossrush", BOSSRUSH, function() unlock(); file(0, 1); return 2 end, { done = 400 })
for i = 1, 4 do
  menu("minigame" .. i, 0x14 + i, function() unlock(); return 1 end, { done = 300, ans = { [MGMENU] = function()
    wr(G(0x78), 0); return i - 1
  end } })
end
via_patch("epilogue", EPILOGUE, 0, 0, 0, nil, { done = 1500 })
via_patch("open_all", OPEN, 0, 0, 0, function() for n = 0x26, 0x2C do flag(n, true) end end)
via_patch("soundtest", 0x11)
via_patch("password", 0x1D)
via_patch("lobby", LOBBY, 0)
-- 33 rankings, but 0 (= 30-32) is the only one that shows its title, on four pages turned with the right arrow; the script hides the
-- others' (ranking.seq 0x3FC). 1, 2 (= 3, 5-29) and 4 are the other three looks
for _, i in ipairs({ 0, 1, 2, 4 }) do via_patch("ranking" .. i, RANKING, i) end
for p = 2, 4 do
  via_patch("ranking0_" .. p, RANKING, 0, 0, 0, nil, { done = 500, route = "- 120;" .. ("t243,88 6;- 80;"):rep(p - 1) })
end
-- backup and wireless errors: a screen that returns -2 (SYS+0x30) ends the flow and the outer loop shows error.seq; kind 3 is empty
for _, i in ipairs({ 1, 2, 4, 5 }) do
  menu("error" .. i, 0x20, function() wr(ERR, i); wr(SYS + 0x30, 0xFFFFFFFE); return 0 end)
end

for p = 0, 2 do
  -- flag 0x80 clear: the main menu starts a new file with the prologue
  menu("prologue_p" .. p, PROLOGUE, function() wr(G(0x1C), p); wr(G(0x8C), 0); flag(0x80, false); return 0 end)
  for s = 1, 8 do
    local function start() file(p, s); flag(0x80, true); return 0 end
    local id = "_p" .. p .. "_s" .. s
    menu("chapter" .. id, CHAPTER, start, { player = p, story = s })
    if p == 0 then menu("event_s" .. s, EVENT, start, { story = s, done = 420 }) end
    menu("stage" .. id, STAGE, start, { player = p, story = s, done = 420 })
  end
  local function start() file(p, 1); flag(0x80, true); return 0 end
  -- the stage's own win and lose bits (0x20225A0 tests them), so the game plays its end sequence and results
  local function finish(bit) return function(n) if n == 300 then gbit(bit, true); wr(G(0x1FC), 0x1E) end end end
  menu("result_p" .. p, RESULT, start, { player = p, story = 1, during = { [STAGE] = finish(0x1000000) }, done = 400 })
  -- START in a stage opens item.seq (0x2020754); G+8 = 2 and its handle at 0x2116230 is set while it runs
  menu("item_p" .. p, STAGE, start, { player = p, story = 1, ready = function(n)
    if n > 300 and n % 60 == 0 then L.press("start", 6) end
    return n > 300 and rd(G(0xC)) ~= 2 and rd(G(8)) == 2 and rd(0x2116230) ~= 0
  end })
  menu("retry_p" .. p, RETRY, start, { player = p, story = 1, during = { [STAGE] = finish(0x2000000) } })
end

-- boss name card: what the stage itself does when it reaches a boss (0x2022BF4); flag 110 would skip the card (0x2020FC8)
for _, b in ipairs({ 2, 3, 4, 5, 6, 7, 8, 10 }) do  -- 1 and 9 have no card (0x20908D4)
  menu("boss_" .. b, STAGE, function() file(0, 1); flag(0x80, true); return 0 end, { player = 0, story = 1, done = 400, ready = function(n)
    if n == 300 then flag(0x110, false); wr(G(0x200), b); wr(G(0xC), 5); wr(G(8), 0) end
    return n > 300
  end })
end

local sc = SCENE and S[SCENE]
if SCENE and SCENE ~= "" and not sc then error("warp.lua: no scene " .. tostring(SCENE)) end
local prev, ran, there, last = nil, 0, 0, nil
L.on_frame(function(n)
  if n < 5 then return end
  local m, st = rd(MODE), rd(STATE)
  if m ~= prev then L.log(string.format("MODE %x frame %d", m, n)); prev, ran = m, 0 end
  ran = st == 0x10 and ran + 1 or 0
  if GOD and m == STAGE and ran > 0 then gbit(0x2000000, false) end
  local arrived = not sc and ran > 0  -- no SCENE: scene_states.py --sav-cases plays a route and only wants the proof
  if sc and m == sc.mode then
    if ran > 0 and sc.ready and there == 0 and not sc.ready(ran) then
      -- still on the way inside this mode
    elseif ran > 0 then
      arrived = true
      there = there + 1
      if there == 1 then
        L.log("WARP " .. SCENE .. " frame " .. n)
        for spec, f in (sc.route or ""):gmatch("(%S+) (%d+);") do L.press(spec, tonumber(f)) end
      end
      if TAP and there % 60 == 0 then L.press("t128,96", 6); L.press("-", 6) end
      if there == (sc.done or 150) and not STAY then
        if sc.player and rd(G(0x1C)) ~= sc.player or sc.story and rd(G(0x38)) ~= sc.story then
          error("warp.lua: wrong player or story at " .. SCENE)
        end
        L.stop()
      end
    end
  elseif sc and there == 0 and ran > 0 then
    local during = sc.during and sc.during[m]
    if during then during(ran)
    elseif ran == 30 then
      local a = sc.ans and sc.ans[m] or (m == EVENT and 1 or 0)  -- 1 = on to the stage, 0 = the chapter card again
      if type(a) == "function" then a = a() end
      wr(G(0x74), a)
      wr(STATE, 0x80)
    end
  end
  if SCENE_FLAG then
    local ok = arrived and memory.readbyte(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n); last = ok end
  end
end)
