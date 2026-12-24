"""The English letters of fonts/en11.txt in the game's message font. usage: font.py [--png OUT] | font.py --widths OUT.tsv

The game takes every advance from the font (docs/re/text.md), so new glyphs and widths are all proportional text needs."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
from nftr import Nftr  # noqa: E402

SRC = ROOT / "fonts" / "en11.txt"
FILE = "file/obj/font/font12.NFTR"
SPACE = 4  # advance


def glyphs():
    """{character: [11 rows of "." and "#"]}, the space included."""
    out = {" ": ["." * (SPACE - 1)] * 11}
    lines = [s for s in SRC.read_text(encoding="ascii").splitlines() if not s.startswith("//")]
    for band in "\n".join(lines).split("\n\n"):
        rows = [r.split() for r in band.strip("\n").splitlines()]
        if not rows:
            continue
        top, chars = int(rows[0][0][1:]), rows[0][1:]
        for ch, *col in zip(chars, *rows[1:], strict=True):
            w = len(col[0])
            if {len(r) for r in col} != {w} or not set("".join(col)) <= set(".#") or ch in out or top + len(col) > 11:
                raise ValueError("fonts/en11.txt: glyph %r" % ch)
            out[ch] = ["." * w] * top + col + ["." * w] * (11 - top - len(col))
    if set(out) != {chr(c) for c in range(0x20, 0x7F)}:
        raise ValueError("fonts/en11.txt: missing %s" % ({chr(c) for c in range(0x20, 0x7F)} - set(out)))
    return out


GLYPHS = glyphs()
WIDTH = {c: len(rows[0]) + 1 for c, rows in GLYPHS.items()}
JP_WIDTH = 12  # every other character


def width(text):
    """Advance of one line in pixels."""
    return sum(WIDTH.get(c, JP_WIDTH) for c in text)


def patch(data):
    f, d = Nftr(data), bytearray(data)
    assert (f.cell_w, f.cell_h, f.bpp, f.cell_size) == (11, 11, 1, 16)
    for c, rows in GLYPHS.items():
        i = f.map[ord(c)]
        bits = "".join(r.ljust(11, ".") for r in rows).replace(".", "0").replace("#", "1").ljust(128, "0")
        at = f.glyphs_at + 8 + i * 16
        d[at:at + 16] = int(bits, 2).to_bytes(16, "big")
        struct.pack_into("<bBB", d, f.width_pos[i], 0, len(rows[0]), WIDTH[c])
    return bytes(d)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--png"]:
        from PIL import Image
        lines = ["The quick brown fox jumps over the lazy dog. 0123456789", "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG!?",
                 "Yoshimori, \"Kekkai: Ketsu!\" (Tokine's) #$%&'()*+,-./:;<=>", "@[\\]^_`{|}~ It'll fit, won't it...? Magic warp jiggle"]
        im = Image.new("L", (max(map(width, lines)) + 4, 14 * len(lines) + 4), 255)
        for n, line in enumerate(lines):
            x = 2
            for c in line:
                for y, r in enumerate(GLYPHS[c]):
                    for k, v in enumerate(r):
                        if v == "#":
                            im.putpixel((x + k, 2 + 14 * n + y), 0)
                x += WIDTH[c]
        im.resize((im.width * 4, im.height * 4), 0).save(sys.argv[2])
    elif sys.argv[1:2] == ["--widths"]:
        Path(sys.argv[2]).write_text("".join("%s\t%d\n" % cw for cw in WIDTH.items()), encoding="utf-8", newline="\n")
    else:
        sys.exit(__doc__)
