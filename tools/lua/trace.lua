-- Recon trace (docs/re/text.md): logs every message the game shows and its own leftover debug prints.
--   MSG  <- 0x2031C88 text window: x, y, string, file font
--   DBG  <- 0x206AFB4 debug printf (format string, r1 as string when it points at one)
local function hex(a)
  local t = {}
  for i = 0, 255 do
    local b = memory.readbyte(a + i)
    if b == 0 then break end
    t[#t + 1] = string.format("%02x", b)
  end
  return table.concat(t)
end
local function reg(n) return memory.getregister("arm9.r" .. n) end
local seen = {}
L.on_exec(0x2031C88, function()
  L.log(string.format("MSG slot %d x %d y %d %s", reg(0), reg(2), reg(3), hex(memory.readdword(memory.getregister("arm9.r13")))))
end)
L.on_exec(0x206AFB4, function()
  local f, a = reg(0), reg(1)
  local s = hex(f)
  local arg = (a > 0x2000000 and a < 0x2400000) and hex(a) or string.format("=%d", a)
  local key = s .. arg
  seen[key] = (seen[key] or 0) + 1
  if seen[key] <= 3 then L.log("DBG " .. s .. " " .. arg) end
end)
