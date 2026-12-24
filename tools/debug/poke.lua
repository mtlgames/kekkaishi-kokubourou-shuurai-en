-- For tours with poke=PLACE:VALUE,.. (place in hex, value decimal). A small place is an offset in the game state G: held from the stage's
-- start until the scene is up; the numbers of a save (docs/re/files.md) are at 30 34 40 44 48 4C 50. A full address is written once, at
-- the start (code patches: tour.py's room=).
local list, up, log = {}, false, L.log
for o, v in POKE:gmatch("(%x+):(%d+)") do list[#list + 1] = { tonumber(o, 16), tonumber(v) } end
L.log = function(s)
  log(s)
  up = up or s:match("^WARP ") ~= nil
end
L.on_frame(function(n)
  if n == 5 then
    for _, p in ipairs(list) do if p[1] >= 0x2000000 then memory.writedword(p[1], p[2]) end end
  end
  local g = memory.readdword(0x211624C)
  if up or g < 0x2000000 or g >= 0x2400000 or memory.readdword(0x2112600) ~= 1 then return end
  for _, p in ipairs(list) do if p[1] < 0x2000000 then memory.writedword(g + p[1], p[2]) end end
end)
