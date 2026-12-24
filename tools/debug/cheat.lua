-- Playtest cheat (play.py SESSION --script tools/debug/cheat.lua, new session only): lives in the emulator, never in the ROM.
--   always      in a stage the hero's life stays full and the mission can't fail
--   select*30   every ayakashi and boss on the map is left with a sliver of life: the next hit exorcises it, as in a real fight
--   select+up*30  the chapter's mission counts as completed (the game goes on to the result screen)
-- Offsets: docs/re/flow.md
local MODE, GP, STAGE, ENEMIES, KEYS = 0x2112600, 0x211624C, 1, 0x2159658, 0x4000130
local rd, wr = memory.readdword, memory.writedword
local function ram(a) return a >= 0x2000000 and a < 0x2400000 end
local held = 0
L.on_frame(function(n)
  local g = rd(GP)
  if rd(MODE) ~= STAGE or not ram(g) then held = 0; return end
  local status = rd(g)
  if math.floor(status / 0x2000000) % 2 == 1 then status = status - 0x2000000; wr(g, status) end
  for o = 0x194, 0x198, 4 do
    local p = rd(g + o)
    if ram(p) then wr(p + 0x5C, rd(p + 0x60)) end
  end
  local keys = memory.readword(KEYS)  -- a bit is 0 while its button is down
  if math.floor(keys / 4) % 2 == 1 then held = 0; return end
  held = held + 1
  if held ~= 10 then return end
  if math.floor(keys / 0x40) % 2 == 0 then
    if math.floor(status / 0x1000000) % 2 == 0 then wr(g, status + 0x1000000); wr(g + 0x1FC, 0x1E) end
    L.log("CHEAT win frame " .. n)
    return
  end
  local o, count = rd(ENEMIES), 0
  for _ = 1, 200 do
    if not ram(o) then break end
    local b = rd(o + 0xC)
    if ram(b) and ram(rd(b + 0xCC)) and rd(b + 0x5C) < 0x80000000 and rd(b + 0x5C) > 0x100 then
      L.log(string.format("CHEAT enemy %02x life %x of %x", memory.readbyte(rd(b + 0xCC)), rd(b + 0x5C), rd(b + 0x60)))
      wr(b + 0x5C, 0x100)
      count = count + 1
    end
    o = rd(o + 8)
  end
  L.log("CHEAT weak " .. count .. " frame " .. n)
end)
