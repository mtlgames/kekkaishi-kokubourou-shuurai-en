-- Text coverage of everything that isn't a message: logs "TASK <hex bytes>" for every string given to text_task (0x20B9014: credits,
-- mini-game help). Run after warp.lua with --debugger; tools/textcov.py reads the log.
local seen = {}
L.on_exec(0x20B9014, function()
  local a, t = memory.readdword(memory.getregister("arm9.r13")), {}  -- fifth argument
  if a < 0x2000000 or a >= 0x2400000 then return end
  for i = 0, 0x1FE do
    local b = memory.readbyte(a + i)
    if b == 0 then break end
    t[#t + 1] = string.format("%02x", b)
  end
  local s = table.concat(t)
  if s ~= "" and not seen[s] then seen[s] = true; L.log("TASK " .. s) end
end)
