"""Read an NFTR font: nftr.py FONT [--png OUT] [--missing "TEXT"]. Offsets inside the blocks are file offsets + 8."""
import struct
import sys
from pathlib import Path


class Nftr:
    def __init__(self, d):
        assert d[:4] == b"RTFN"
        self.data = d
        self.version = struct.unpack_from("<H", d, 6)[0]
        o = struct.unpack_from("<H", d, 12)[0]
        assert d[o:o + 4] == b"FNIF"
        (self.type, self.line, self.alter, self.left, self.gw, self.cw, self.enc, self.glyphs_at, self.widths_at,
         self.maps_at) = struct.unpack_from("<BBHbBBBIII", d, o + 8)
        g = self.glyphs_at
        self.cell_w, self.cell_h, self.cell_size, self.base, self.maxw, self.bpp, self.rot = struct.unpack_from(
            "<BBHbBBB", d, g)
        self.count = (struct.unpack_from("<I", d, g - 4)[0] - 16) // self.cell_size
        self.widths, self.width_pos, p = {}, {}, self.widths_at
        while p:
            a, b, nxt = struct.unpack_from("<HHI", d, p)
            for k in range(a, b + 1):
                self.width_pos[k] = p + 8 + 3 * (k - a)
                self.widths[k] = struct.unpack_from("<bBB", d, self.width_pos[k])
            p = nxt
        self.map, self.maps, p = {}, [], self.maps_at
        while p:
            a, b, kind, _, nxt = struct.unpack_from("<HHHHI", d, p)
            self.maps.append((a, b, kind))
            if kind == 0:
                first = struct.unpack_from("<H", d, p + 12)[0]
                pairs = [(c, first + c - a) for c in range(a, b + 1)]
            elif kind == 1:
                pairs = [(c, struct.unpack_from("<H", d, p + 12 + 2 * (c - a))[0]) for c in range(a, b + 1)]
            else:
                n = struct.unpack_from("<H", d, p + 12)[0]
                pairs = [struct.unpack_from("<HH", d, p + 14 + 4 * k) for k in range(n)]
            self.map.update({c: i for c, i in pairs if i != 0xFFFF})
            p = nxt

    def pixels(self, i):
        o = self.glyphs_at + 8 + i * self.cell_size
        bits = int.from_bytes(self.data[o:o + self.cell_size], "big")
        n = self.cell_size * 8
        m = (1 << self.bpp) - 1
        return [[bits >> (n - self.bpp * (y * self.cell_w + x + 1)) & m for x in range(self.cell_w)]
                for y in range(self.cell_h)]


def code(ch, enc):
    return ord(ch) if enc in (0, 1) else int.from_bytes(ch.encode("cp932"), "big")


if __name__ == "__main__":
    f = Nftr(Path(sys.argv[1]).read_bytes())
    print("enc", f.enc, "(0 utf8 1 utf16 2 sjis 3 cp1252) line", f.line, "cell %dx%d" % (f.cell_w, f.cell_h), "base", f.base,
          "maxw", f.maxw, "bpp", f.bpp, "rot", f.rot, "glyphs", f.count, "alter", f.alter, "default", (f.left, f.gw, f.cw))
    print("maps", [("%x-%x" % m[:2], m[2]) for m in f.maps], "codes", len(f.map))
    asc = {chr(c): f.widths.get(f.map[c]) for c in range(0x20, 0x7F) if c in f.map}
    print("ascii", asc)
    if "--missing" in sys.argv:
        t = sys.argv[sys.argv.index("--missing") + 1]
        print("missing", sorted({c for c in t if code(c, f.enc) not in f.map}))
    if "--png" in sys.argv:
        from PIL import Image
        per = 32
        im = Image.new("L", (per * (f.cell_w + 1), (f.count + per - 1) // per * (f.cell_h + 1)), 90)
        top = (1 << f.bpp) - 1
        for i in range(f.count):
            for y, r in enumerate(f.pixels(i)):
                for x, v in enumerate(r):
                    im.putpixel((i % per * (f.cell_w + 1) + x, i // per * (f.cell_h + 1) + y), v * 255 // top)
        im.save(sys.argv[sys.argv.index("--png") + 1])
