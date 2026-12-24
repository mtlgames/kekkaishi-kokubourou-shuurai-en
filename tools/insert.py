"""Write English into the ROM (docs/re/seq.md, docs/re/text.md): apply(rom, {entry id: text}).

Scripts: each string is appended once at the end of its .seq file and every operand that named the old one is repointed; code never
moves. ARM9 texts share the bytes of the Japanese ones. A string the game can't hold raises."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import font  # noqa: E402
import script  # noqa: E402
import seq  # noqa: E402
from ndspy import _common  # noqa: E402

MAX_MESSAGE = 247  # bytes, `$d` as 3 digits, `%` doubled
MAX_TASK = 0x1FE  # mini-game help and credits
CREDITS_RIGHT = 254  # every credits line ends here
TYPE_WAIT = 2  # frames between letters (`c.b`); 4 in the original, whose lines have half as many letters
PATCHES = [  # (address, original word, new word)
    # The leftover debug printf formats every message into 128 bytes of stack and drops it: over 127 bytes it crashes.
    (0x206AFB4, 0xE92D000F, 0xE12FFF1E),  # push {r0-r3} -> bx lr
    # Letter gap 1 -> 0 (the font has its own): messages (main and sub screen), mini-game help.
    (0x2032170, 0xE3A01001, 0xE3A01000), (0x2032198, 0xE3A01001, 0xE3A01000), (0x2037768, 0xE3A01001, 0xE3A01000),
    # Line gap of messages 3 -> 2: four lines in the story box, six in a bubble.
    (0x2032178, 0xE3A01003, 0xE3A01002), (0x20321A0, 0xE3A01003, 0xE3A01002),
    # Where the text starts, so that those lines sit inside the outline: right bubble x, left bubble x, story y twice, bubble y twice.
    (0x20C325C, 145, 147), (0x20C3260, 18, 19), (0x20C3264, 126, 123), (0x20C3268, 126, 123), (0x20C326C, 27, 24), (0x20C3270, 27, 24),
]
HELP_POOL =(0x20F4114, 0x20F45B4)  # the four help texts, back to back
LOBBY_POOL = (0x20C84A4, 0x20C8694)  # the ten Download Play strings, back to back
LOBBY_MAX = {"lobby_title": 47, "lobby_text": 95}  # characters


def english():
    """{entry id: en} of every translated entry of script/."""
    return {e["id"]: e["en"] for es in script.load().values() for e in es if e["en"]}


def message(text):
    """Bytes of a story or bubble message: the game runs it through vsprintf, so `%` is doubled."""
    raw = script.encode(text.replace("%", "%%"))
    if len(raw) + raw.count(b"$d") > MAX_MESSAGE:
        raise ValueError("message over %d bytes: %r" % (MAX_MESSAGE, text))
    return raw


def scripts(rom, rs, texts):
    """The .seq files: messages and credits."""
    todo = {}
    for r in rs:
        if r.entry in texts and r.file not in ("arm9", "banner"):
            todo.setdefault("file/seq/%s.seq" % r.file, []).append(r)
    for name, group in todo.items():
        fid = rom.filenames.idOf(name)
        d, placed = bytearray(rom.files[fid]), {}
        d += bytes(-len(d) % 4)
        for r in group:
            old = struct.unpack_from("<I", d, r.place)[0]
            assert script.cstr(d, old) == r.raw, (r.file, hex(r.place))
            text = texts[r.entry]
            raw = message(text) if r.group != "credits" else script.encode(text)
            if len(raw) > MAX_TASK:
                raise ValueError("%s: over %d bytes" % (r.entry, MAX_TASK))
            if raw not in placed:
                placed[raw] = len(d)
                d += raw + bytes(4 - len(raw) % 4)
            struct.pack_into("<I", d, r.place, placed[raw])
            if r.group == "credits":
                x = CREDITS_RIGHT - font.width(text)
                if x < 0:
                    raise ValueError("%s: credits line %d px too wide" % (r.entry, -x))
                struct.pack_into("<I", d, r.place - 4, x)
        rom.files[fid] = bytes(d)


def typing(rom):
    """English has about twice the letters: halve the wait between them in every script."""
    for i, d in enumerate(rom.files):
        name = rom.filenames.filenameOf(i) or ""
        if name.startswith(("file/seq/event.", "file/seq/talk_n_")):
            at = [k for k, c in seq.load(bytes(d)).cmds.items() if c[:2] == (12, 11)]
            d = bytearray(d)
            assert [struct.unpack_from("<I", d, k * 4 + 8)[0] for k in at] == [4], name
            struct.pack_into("<I", d, at[0] * 4 + 8, TYPE_WAIT)
            rom.files[i] = bytes(d)


def pool(arm9, bounds, items, term):
    """Rewrite one block of strings: items = [(pointer address, bytes)]; equal strings are stored once."""
    a, b = bounds
    placed, blob = {}, b""
    for ptr, raw in items:
        assert a <= struct.unpack_from("<I", arm9, ptr - script.RAM)[0] < b, hex(ptr)
        if raw not in placed:
            placed[raw] = a + len(blob)
            blob += raw + term
            blob += bytes(-len(blob) % 4)
        struct.pack_into("<I", arm9, ptr - script.RAM, placed[raw])
    if len(blob) > b - a:
        raise ValueError("texts at %x: %d bytes, room for %d" % (a, len(blob), b - a))
    arm9[a - script.RAM:b - script.RAM] = blob.ljust(b - a, b"\0")


def code(rom, rs, texts):
    """The ARM9: mini-game help and Download Play strings."""
    arm9 = bytearray(rom.arm9)
    items = {"help": [], "lobby": []}
    for r in rs:
        if r.file == "arm9":
            text = texts.get(r.entry)
            raw = r.raw if text is None else script.encode(text, script.encoding(r.group))
            if r.box == "help" and len(raw) > MAX_TASK or r.box in LOBBY_MAX and len(raw) > 2 * LOBBY_MAX[r.box]:
                raise ValueError("%s: too long (%d bytes)" % (r.entry, len(raw)))
            items["help" if r.box == "help" else "lobby"].append((r.place, raw))
    for at, old, new in PATCHES:
        assert struct.unpack_from("<I", arm9, at - script.RAM)[0] == old, hex(at)
        struct.pack_into("<I", arm9, at - script.RAM, new)
    pool(arm9, HELP_POOL, items["help"], b"\0")
    pool(arm9, LOBBY_POOL, items["lobby"], b"\0\0")
    rom.arm9 = bytes(arm9)


def banner(rom, rs, texts):
    d = bytearray(rom.iconBanner)
    for r in rs:
        if r.file == "banner" and r.entry in texts:
            raw = script.encode(texts[r.entry], "utf-16le")
            if len(raw) > 0xFE:
                raise ValueError("%s: banner title too long" % r.entry)
            d[r.place:r.place + 0x100] = raw.ljust(0x100, b"\0")
    struct.pack_into("<H", d, 2, _common.crc16(bytes(d[0x20:0x840])))
    rom.iconBanner = bytes(d)


def apply(rom, texts):
    rs = script.refs(rom)
    unknown = set(texts) - {r.entry for r in rs}
    if unknown:
        raise ValueError("no such entries: %s" % sorted(unknown)[:5])
    typing(rom)
    scripts(rom, rs, texts)
    code(rom, rs, texts)
    banner(rom, rs, texts)
    fid = rom.filenames.idOf(font.FILE)
    rom.files[fid] = font.patch(rom.files[fid])
