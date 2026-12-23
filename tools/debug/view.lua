-- String viewer (run by tools/debug/view.py, after warp.lua): shows any strings in the game's own message box.
--   LIST = path of a file with "id<TAB>hex bytes" lines; warp.lua's SCENE = event_s1 (story box) or stage_p0_s1 (bubble)
-- No code hook: the loaded script is patched in RAM so that it shows one text buffer over and over, and the next string is
-- written there as soon as the game has copied the current one. Each string is shot when it is typed out and logged as
-- "TEXT <id> <frame>".
local rd, rb, wr = memory.readdword, memory.readbyte, memory.writedword
local V = 0x7FFFFF00
-- per scene: script signature (byte offset -> word), the text buffer (an old string area), the operand naming the string, the
-- jumps that make the loop, `wait` = operand of the pause after a message (frames), `auto` = operand choosing it over a tap
local P = ({
  event_s1 = { mode = 0xE, sig = { [0x7E8] = 5, [0x7F0] = V + 13, [0x7F4] = 0x1700, [0x7F8] = 2 },
    buf = 0x1700, str = { 0x7F4 }, jumps = { [0x804] = 0x7E8 }, auto = 0x7E4, wait = 0x3A0 },
  stage_p0_s1 = { mode = 1, sig = { [0x173C] = 5, [0x1744] = V + 23, [0x1748] = 0x17B0, [0x174C] = 2 },
    buf = 0x6000, str = { 0x1748 }, jumps = { [0x1398] = 0x1690, [0x1758] = 0x173C }, wait = 0x10BC },
})[SCENE]
if not P then error("view.lua: SCENE must be event_s1 or stage_p0_s1") end

local list = {}
for line in io.lines(LIST) do
  local id, hex = line:match("^([^\t]+)\t(%x+)$")
  if id then list[#list + 1] = { id = id, s = hex:gsub("%x%x", function(h) return string.char(tonumber(h, 16)) end) } end
end

local function find()  -- the heap address the script was loaded at
  local k, v = next(P.sig)
  for a = 0x2160000, 0x23C0000, 4 do
    if rd(a + k) == v then
      local ok = true
      for o, w in pairs(P.sig) do ok = ok and rd(a + o) == w end
      if ok then return a end
    end
  end
end
local base, at, seen, nxt = nil, 0, nil, 1
local function put()  -- the next string (or the last one again) into the buffer
  local s = (list[nxt] or list[#list]).s
  for i = 1, #s do memory.writebyte(base + P.buf + i - 1, s:byte(i)) end
  memory.writebyte(base + P.buf + #s, 0)
end
-- the message slot the game copied the string into: `$d` is already a number there, `%` already formatted
local function copied(s)
  s = s:match("^[^$%%]*")
  for slot = 0, 1 do
    local a, ok = rd(0x21163EC) + slot * 0x224 + 0x12C, true
    for i = 1, #s do if rb(a + i - 1) ~= s:byte(i) then ok = false; break end end
    if ok and (#s < #list[at].s or rb(a + #s) == 0) then return true end
  end
end
L.on_frame(function(n)
  if n < 5 or rd(0x2112600) ~= P.mode or rd(0x2112614) ~= 0x10 then return end
  if not base then
    if n % 10 ~= 0 then return end
    base = find()
    if not base then return end
    L.log(string.format("SCRIPT %x frame %d", base, n))
    for _, o in ipairs(P.str) do wr(base + o, P.buf) end
    for from, to in pairs(P.jumps) do
      wr(base + from, 2); wr(base + from + 4, 0); wr(base + from + 8, ((to - from) / 4) % 4294967296)
    end
    if P.auto then wr(base + P.auto, 1) end
    wr(base + P.wait, HOLD or 40)
    put()
    at = 1
    return
  end
  if not seen then
    if copied(list[at].s) then seen = n; nxt = at + 1; put() end
  elseif n == seen + (TYPE or 2) * #list[at].s + 24 then
    L.shot(string.format("s%04d.png", at))
    L.log(string.format("TEXT %s %d", list[at].id, n))
    at, seen = at + 1, nil
    if at > #list then L.log("VIEW DONE " .. #list); L.stop() end
  end
end)
