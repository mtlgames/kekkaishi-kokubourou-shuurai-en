-- Live message logger for Human QA (works under JIT without --debugger): watches the game's two
-- typewriter buffers (0x2116B98, 0x2116DC4; +0x2C = active string, +0x20 = typed offset) and emits
-- "MSG <hex>" via L.event (or L.log headless). tools/textcov.py:convert maps them to strings.tsv keys.
local rd, rb = memory.readdword, memory.readbyte
local SLOTS = { 0x2116B98, 0x2116DC4 }
local last_s, last_c = {}, {}

local function emit(line)
  if L.event then L.event(line) else L.log(line) end
end

L.on_frame(function()
  for _, slot in ipairs(SLOTS) do
    local b0 = rb(slot + 0x2C)
    if b0 == 0 then
      last_s[slot], last_c[slot] = "", 0
    else
      local cur = rd(slot + 0x20)
      local bytes, hex = {}, {}
      for i = 0, 254 do
        local b = rb(slot + 0x2C + i)
        if b == 0 then break end
        bytes[#bytes + 1] = string.char(b)
        hex[#hex + 1] = string.format("%02x", b)
      end
      local s = table.concat(bytes)
      local prev_s, prev_c = last_s[slot] or "", last_c[slot] or 0
      if s ~= "" and (s ~= prev_s or cur < prev_c) then
        emit("MSG " .. table.concat(hex))
      end
      last_s[slot], last_c[slot] = s, cur
    end
  end
end)
