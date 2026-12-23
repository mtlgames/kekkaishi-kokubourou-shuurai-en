"""Save editor (layout: docs/re/files.md). usage: save.py BASE.dsv OUT.dsv [NAME=VALUE]..   or: save.py --show SAVE.dsv

BASE is a save the game wrote (any smoke run leaves one: work/qa/smoke/kekkaishi_en.dsv). Names:
  N.player N.story N.event N.w18 N.w1c N.w20 N.w24 N.w28 N.w2c N.w30   word of save slot N (0-2); setting any marks it used
  N.flag.X=0|1       story flag X (hex) of slot N; 81 = cleared, 82 = all clear
  flag.X=0|1         flag X (hex, 40-7f) shared by all slots: unlocks
  unlock=1           every shared unlock flag the menus test
  all=VALUE          fill the seven number words of every used slot (stress: 0, 1, 999..)
Values are decimal or 0x hex. Both copies are written and their checksums fixed."""
import struct
import sys

BLOCK, HEAD, SUM = 0x900, 0x10, 0x8F8
SLOT, STRIDE, FLAGS = 0x118, 0x134, 0x34
WORDS = {"used": 0, "player": 4, "story": 0xC, "event": 0x10, "w18": 0x18, "w1c": 0x1C, "w20": 0x20, "w24": 0x24,
         "w28": 0x28, "w2c": 0x2C, "w30": 0x30}
UNLOCK = [0x40, 0x42, 0x43, 0x44, 0x45, 0x46, 0x47, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69]
NEW = {"used": 1, "player": 0, "story": 1, "event": 5, "w18": 0x32, "w1c": 0x1F4, "w20": 0x64, "w24": 0x12C, "w28": 204}


def config(save):
    """The settings block of the first good copy."""
    for b in (save[:BLOCK], save[BLOCK:2 * BLOCK]):
        if b[:HEAD] == b"Kekkaishi 1.00  " and sum(b[:SUM]) == struct.unpack_from("<I", b, SUM)[0]:
            return bytearray(b[HEAD:SUM])
    raise ValueError("no copy with a good checksum")


def pack(save, cfg):
    b = b"Kekkaishi 1.00  " + bytes(cfg)
    b += struct.pack("<I", sum(b))
    b += save[len(b):BLOCK]
    return b * 2 + save[2 * BLOCK:]  # the emulator's footer stays


def setbit(cfg, base, n, on):
    cfg[base + n // 8] = cfg[base + n // 8] & ~(1 << n % 8) | bool(on) << n % 8


def word(cfg, slot, name, value=None):
    at = SLOT + slot * STRIDE + WORDS[name]
    if value is not None:
        struct.pack_into("<i", cfg, at, value)
    return struct.unpack_from("<i", cfg, at)[0]


def edit(cfg, name, value):
    part = name.split(".")
    if name == "unlock":
        for n in UNLOCK:
            setbit(cfg, 0x20 - 8, n, value)  # 8 bytes at 0x20 hold flags 0x40-0x7F
    elif name == "all":
        for s in range(3):
            if word(cfg, s, "used"):
                for w in WORDS:
                    if w.startswith("w"):
                        word(cfg, s, w, value)
    elif part[0] == "flag":
        n = int(part[1], 16)
        assert 0x40 <= n < 0x80, "shared flags are 40-7f"
        setbit(cfg, 0x20 - 8, n, value)
    else:
        s = int(part[0])
        assert 0 <= s < 3, "slot 0-2"
        if not word(cfg, s, "used"):
            for k, v in NEW.items():
                word(cfg, s, k, v)
        if part[1] == "flag":
            setbit(cfg, SLOT + s * STRIDE + FLAGS, int(part[2], 16), value)
        else:
            word(cfg, s, part[1], value)


def show(cfg):
    for s in range(3):
        fl = cfg[SLOT + s * STRIDE + FLAGS:][:0x100]
        print("slot", s, {k: word(cfg, s, k) for k in WORDS}, "flags", ["%x" % n for n in range(0x800) if fl[n // 8] >> n % 8 & 1])
    print("shared flags", ["%x" % n for n in range(0x40, 0x80) if cfg[0x18 + n // 8] >> n % 8 & 1])


if __name__ == "__main__":
    if sys.argv[1] == "--show":
        show(config(open(sys.argv[2], "rb").read()))
        sys.exit()
    data = open(sys.argv[1], "rb").read()
    cfg = config(data)
    for a in sys.argv[3:]:
        k, v = a.split("=")
        edit(cfg, k, int(v, 0))
    out = pack(data, cfg)
    assert config(out) == cfg and len(out) == len(data)
    open(sys.argv[2], "wb").write(out)
    show(cfg)
