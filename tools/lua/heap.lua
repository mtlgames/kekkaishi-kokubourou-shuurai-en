-- Free heap (allocator 0x206A250): logs "HEAP mode M frame N largest A total B" at every new low of the largest free block of a mode,
-- and "HEAPFAIL" when a file load prints its error. Run after warp.lua; docs/re/files.md has the numbers.
local rd = memory.readdword
local low, frame = {}, 0
L.on_frame(function(n)
  frame = n
  local h = rd(0x2158004)
  if h < 0x2000000 or h >= 0x2400000 then return end
  local first, big, total = rd(h + 0x30), 0, 0
  local b = first
  for _ = 1, 4000 do  -- block: +0 previous, +4 next, +8 size with its 0x40 header, +0xC 0 when free
    if b < 0x2000000 or b >= 0x2400000 then return end
    if rd(b + 0xC) == 0 then
      local s = rd(b + 8)
      total = total + s
      if s > big then big = s end
    end
    b = rd(b + 4)
    if b == first then break end
  end
  local m = rd(0x2112600)
  if not low[m] or big < low[m] then
    low[m] = big
    L.log(string.format("HEAP mode %x frame %d largest %d total %d", m, n, big, total))
  end
end)
L.on_exec(0x206AF30, function() L.log("HEAPFAIL frame " .. frame) end)
