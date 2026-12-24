-- String viewer (run by tools/debug/view.py, after warp.lua): shows any strings in the game's own message box.
--   LIST = path of a file with "id<TAB>hex bytes" lines; warp.lua's SCENE = event_s1 (story box) or stage_p0_s1 (bubble)
--   SPEAKER = who says it in the bubble (tbl/speakers.json): 2 Madarao, left bubble (default); 4 Hakubi, right bubble
-- No code hook: the loaded script is patched in RAM so that it shows one text buffer over and over, and the next string is
-- written there as soon as the game has copied the current one. Each string is shot when it is typed out and logged as
-- "TEXT <id> <frame>".
local rd, rb, wr = memory.readdword, memory.readbyte, memory.writedword
local V = 0x7FFFFF00
-- per scene: script signature (byte offset -> word; not the string's pointer, a build changes it), the text buffer (an old string area), the operand naming the string, the
-- jumps that make the loop, `wait` = operand of the pause after a message (frames), `auto` = operand choosing it over a tap
local P = ({
  event_s1 = { mode = 0xE, sig = { [0x7E8] = 5, [0x7F0] = V + 13, [0x7F8] = 2, [0x800] = 0xFFFFFE9A },
    buf = 0x1700, str = { 0x7F4 }, jumps = { [0x804] = 0x7E8 }, auto = 0x7E4, wait = 0x3A0 },
  stage_p0_s1 = { mode = 1, sig = { [0x173C] = 5, [0x1744] = V + 23, [0x174C] = 2, [0x1754] = 0xFFFFFE0C },
    buf = 0x6000, str = { 0x1748 }, who = { 0x169C, 0x16A8 }, jumps = { [0x1398] = 0x1690, [0x1758] = 0x173C }, wait = 0x10BC },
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
-- the typewriter (0x2031F08): +0x2C its copy of the string (`$d` is already a number there, `%` formatted), +0x20 how far it is
local slot  -- of the two typewriters, the one that holds the current string
local function holds(t, s)
  local a, head = t + 0x2C, s:match("^[^$%%]*")
  for i = 1, #head do if rb(a + i - 1) ~= head:byte(i) then return false end end
  if #head == #s then return rb(a + #s) == 0 end
  local tail, len = s:gsub("%$d", "%%"):match("[^%%]*$"), 0  -- the part after the last number must end it
  while rb(a + len) ~= 0 do len = len + 1 end
  for i = 1, #tail do if rb(a + len - #tail + i - 1) ~= tail:byte(i) then return false end end
  return true
end
local function copied(s)
  slot = holds(0x2116B98, s) and 0x2116B98 or holds(0x2116DC4, s) and 0x2116DC4
  return slot
end
local function typed() return rb(slot + 0x2C + rd(slot + 0x20)) == 0 end
local full  -- the frame the last character came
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
    if SPEAKER then for _, o in ipairs(P.who) do wr(base + o, SPEAKER) end end
    wr(base + P.wait, HOLD or 40)
    put()
    at = 1
    return
  end
  if not seen then
    if copied(list[at].s) then seen, full = n, nil; nxt = at + 1; put() end
  elseif not full then
    if typed() then full = n end
  elseif n == full + 8 then  -- well inside the pause (HOLD)
    L.shot(string.format("s%04d.png", at))
    L.log(string.format("TEXT %s %d", list[at].id, n))
    at, seen = at + 1, nil
    if at > #list then L.log("VIEW DONE " .. #list); L.stop() end
  end
end)
