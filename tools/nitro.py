"""Render Nitro graphics from work/files: nitro.py sheet OUTDIR DIR.. writes every screen, cell bank and lone tile set as PNG
plus contact sheets with the file names; nitro.py one FILE OUT.png [--ncgr F] [--nclr F].

A screen or cell bank pairs with the tiles and palette whose name shares the longest prefix (ui18_bg_up01.NSCR ->
ui18_bg_up.NCGR), so a wrong pairing shows as noise: check it before calling a file unreadable."""
import struct
import sys
from os.path import commonprefix
from pathlib import Path

from PIL import Image, ImageDraw

OBJ = [[(8, 8), (16, 16), (32, 32), (64, 64)], [(16, 8), (32, 8), (32, 16), (64, 32)], [(8, 16), (8, 32), (16, 32), (32, 64)]]


def blocks(d):
    n, o = struct.unpack_from("<H", d, 14)[0], struct.unpack_from("<H", d, 12)[0]
    out = {}
    for _ in range(n):
        size = struct.unpack_from("<I", d, o + 4)[0]
        out[d[o:o + 4][::-1].decode("latin1")] = d[o + 8:o + size]
        o += size
    return out


def palette(d):
    b = blocks(d)["PLTT"]
    size, off = struct.unpack_from("<II", b, 8)
    size = min(size or len(b) - off, len(b) - off)
    cols = struct.unpack_from("<%dH" % (size // 2), b, off)
    return [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31) for c in cols]


class Tiles:
    def __init__(self, d):
        b = blocks(d)["CHAR"]
        self.h, self.w, fmt = struct.unpack_from("<HHI", b, 0)
        self.map = struct.unpack_from("<I", b, 8)[0]
        self.linear = struct.unpack_from("<I", b, 12)[0] & 1
        size, off = struct.unpack_from("<II", b, 16)
        raw = b[off:off + size]
        self.bpp = 4 if fmt == 3 else 8
        self.px = raw if self.bpp == 8 else bytes(v for x in raw for v in (x & 15, x >> 4))
        self.n = len(self.px) // 64

    def tile(self, i):
        return self.px[i * 64:i * 64 + 64] if 0 <= i < self.n else bytes(64)


def put(im, px, pal, x0, y0, w, h, bank, fx, fy, clear):
    acc = im.load()
    for y in range(h):
        for x in range(w):
            v = px[(h - 1 - y if fy else y) * w + (w - 1 - x if fx else x)]
            if v or not clear:
                k = bank * 16 + v if bank is not None else v
                X, Y = x0 + x, y0 + y
                if 0 <= X < im.width and 0 <= Y < im.height:
                    acc[X, Y] = pal[k] if k < len(pal) else (255, 0, 255)


def screen(d, t, pal):
    b = blocks(d)["SCRN"]
    w, h = struct.unpack_from("<HH", b, 0)
    fmt = struct.unpack_from("<H", b, 6)[0]
    data = b[12:]
    im = Image.new("RGB", (w, h), (60, 0, 60))
    tw, th = w // 8, h // 8
    # text screens wider than 32 tiles are stored as 32x32 blocks; edge blocks are only as big as what is left
    B = 32 if fmt != 1 else tw
    order = [(bx + x, by + y) for by in range(0, th, B) for bx in range(0, tw, B)
             for y in range(min(B, th - by)) for x in range(min(B, tw - bx))]
    for i, (x, y) in enumerate(order[:len(data) // (1 if fmt == 1 else 2)]):
        e = data[i] if fmt == 1 else struct.unpack_from("<H", data, i * 2)[0]
        put(im, t.tile(e & 0x3FF), pal, x * 8, y * 8, 8, 8, e >> 12 if t.bpp == 4 else None, e & 0x400, e & 0x800, False)
    return im


def cells(d):
    b = blocks(d)["CEBK"]
    n, attr, off, mapping = struct.unpack_from("<HHII", b, 0)
    size = 16 if attr & 1 else 8
    out, base = [], off + n * size
    for i in range(n):
        cnt, _, o = struct.unpack_from("<HHI", b, off + i * size)
        out.append([struct.unpack_from("<HHH", b, base + o + 6 * k) for k in range(cnt)])
    return out, mapping


def cell(oams, t, pal, shift):
    rects = []
    for a0, a1, a2 in oams:
        w, h = OBJ[min(a0 >> 14, 2)][a1 >> 14]
        x, y = (a1 & 0x1FF) - (512 if a1 & 0x100 else 0), (a0 & 0xFF) - (256 if a0 & 0x80 else 0)
        if a0 & 0x300 == 0x300:  # double-size affine: the picture sits in the middle of a box twice as big
            x, y = x + w // 2, y + h // 2
        rects.append((x, y, w, h, a0, a1, a2))
    if not rects:
        return None
    x0, y0 = min(r[0] for r in rects), min(r[1] for r in rects)
    im = Image.new("RGB", (max(r[0] + r[2] for r in rects) - x0, max(r[1] + r[3] for r in rects) - y0), (60, 0, 60))
    for x, y, w, h, a0, a1, a2 in reversed(rects):
        idx = ((a2 & 0x3FF) << shift) // (2 if t.bpp == 8 else 1)
        if t.linear and t.w != 0xFFFF:
            sx, sy, pitch = idx % t.w * 8, idx // t.w * 8, t.w * 8
            px = bytes(v for r in range(h) for v in t.px[(sy + r) * pitch + sx:(sy + r) * pitch + sx + w].ljust(w, b"\0"))
        elif t.linear:  # 1D mapping: each object is one contiguous w*h bitmap
            px = t.px[idx * 64:idx * 64 + w * h].ljust(w * h, b"\0")
        else:
            two_d = t.map == 0 and t.w != 0xFFFF
            px = bytearray(w * h)
            for ty in range(h // 8):
                for tx in range(w // 8):
                    k = idx + (ty * t.w + tx if two_d else ty * (w // 8) + tx)
                    tile = t.tile(k)
                    for r in range(8):
                        px[(ty * 8 + r) * w + tx * 8:(ty * 8 + r) * w + tx * 8 + 8] = tile[r * 8:r * 8 + 8]
        put(im, bytes(px), pal, x - x0, y - y0, w, h, a2 >> 12 if t.bpp == 4 else None, not a0 & 0x100 and a1 & 0x1000,
            not a0 & 0x100 and a1 & 0x2000, True)
    return im


def pack(ims, width=512, gap=2):
    x = y = row = 0
    pos = []
    for im in ims:
        if x and x + im.width > width:
            x, y, row = 0, y + row + gap, 0
        pos.append((x, y))
        x, row = x + im.width + gap, max(row, im.height)
    out = Image.new("RGB", (max([width] + [im.width for im in ims]), y + row or 1), (25, 25, 40))
    for im, p in zip(ims, pos):
        out.paste(im, p)
    return out


def best(f, exts, names=None):
    """The file in f's folder (or of names) with one of exts whose stem shares the longest prefix with f's."""
    def score(g):
        a, b = f.stem.lower(), g.stem.lower()
        k = len(commonprefix([a, b]))
        end = len(commonprefix([a[k:][::-1], b[k:][::-1]]))  # ui08_bg_dn02b -> dnb, ui08_bg_dn02 -> dn
        return k, end, k == len(b), -abs(len(b) - len(a)), -exts.index(g.suffix.upper()[1:])
    c = [g for g in (sorted(f.parent.iterdir()) if names is None else map(Path, names)) if g.suffix.upper()[1:] in exts]
    return max(c, key=score, default=None)


def render(f, ncgr=None, nclr=None):
    f = Path(f)
    ext = f.suffix.upper()[1:]
    tiles = Path(ncgr) if ncgr else f if ext in ("NCGR", "NCBR") else best(f, ["NCGR", "NCBR"])
    pal = palette(Path(nclr or best(tiles, ["NCLR"])).read_bytes())
    t = Tiles(tiles.read_bytes())
    if ext == "NSCR":
        return screen(f.read_bytes(), t, pal), tiles
    if ext == "NCER":
        cs, mapping = cells(f.read_bytes())
        shift = {0x100010: 1, 0x200010: 2, 0x300010: 3}.get(t.map, mapping if mapping < 4 else 0)
        ims, seen = [], set()
        for c in cs:
            im = cell(c, t, pal, shift)
            if im and im.tobytes() not in seen:
                seen.add(im.tobytes())
                ims.append(im)
        return pack(ims or [Image.new("RGB", (8, 8))]), tiles
    w = t.w if t.w != 0xFFFF else 32
    im = Image.new("RGB", (w * 8, max(1, -(-t.n // w)) * 8), (60, 0, 60))
    for i in range(t.n):
        if t.linear:
            break
        put(im, t.tile(i), pal, i % w * 8, i // w * 8, 8, 8, 0 if t.bpp == 4 else None, 0, 0, False)
    if t.linear:
        put(im, t.px.ljust(im.width * im.height, b"\0"), pal, 0, 0, im.width, im.height, 0 if t.bpp == 4 else None, 0, 0, False)
    return im, tiles


def sheets(out, dirs, height=1500, width=1024):
    out.mkdir(parents=True, exist_ok=True)
    root = Path(dirs[0])
    done, used, fail = [], set(), []
    files = [f for d in dirs for f in sorted(Path(d).rglob("*")) if f.is_file()]
    for kinds in (("NSCR", "NCER"), ("NCGR", "NCBR")):  # the .nsc files are collision maps, not pictures
        for f in files:
            if f.suffix.upper()[1:] not in kinds or f in used:
                continue
            try:
                im, tiles = render(f)
                used.add(tiles)
                done.append((f, im))
            except Exception as e:  # noqa: BLE001  a survey lists what it could not read
                fail.append("%s\t%s: %s" % (f, type(e).__name__, e))
    seen, page, x, y, row, n = {}, None, 0, 0, 0, 0
    index = []

    def flush():
        if page:
            page.crop((0, 0, width, min(height, y + row))).save(out / ("sheet%03d.png" % n))
    for f, im in sorted(done, key=lambda t: str(t[0])):
        key = im.tobytes()
        name = f.relative_to(root).as_posix() if f.is_relative_to(root) else f.as_posix()
        if key in seen:
            index.append((name, "same as " + seen[key]))
            continue
        seen[key] = name
        full, step = im, height - 12
        for cy, cx in ((cy, cx) for cy in range(0, full.height, step) for cx in range(0, full.width, width)):
            im = full.crop((cx, cy, min(full.width, cx + width), min(full.height, cy + step)))
            label = name + (" @%d,%d" % (cx, cy) if cx or cy else "")
            bw = max(im.width, 6 * len(label))
            if x and x + bw > width:
                x, y, row = 0, y + row + 4, 0
            if page is None or y + im.height + 12 > height:
                flush()
                n, x, y, row = n + (page is not None), 0, 0, 0
                page = Image.new("RGB", (width, height), (10, 10, 20))
            ImageDraw.Draw(page).text((x, y), label, fill=(255, 255, 120))
            page.paste(im, (x, y + 12))
            index.append((label, "sheet%03d %d,%d" % (n, x, y + 12)))
            x, row = x + bw + 4, max(row, im.height + 12)
    flush()
    (out / "index.tsv").write_text("".join("%s\t%s\n" % r for r in index), encoding="utf-8")
    (out / "failed.tsv").write_text("".join(s + "\n" for s in fail), encoding="utf-8")
    print(out.name, len(done), "images,", len(seen), "distinct,", n + 1, "sheets,", len(fail), "failed")


if __name__ == "__main__":
    if sys.argv[1] == "sheet":
        sheets(Path(sys.argv[2]), sys.argv[3:])
    else:
        opt = {a: sys.argv[i + 1] for i, a in enumerate(sys.argv) if a.startswith("--")}
        render(sys.argv[2], opt.get("--ncgr"), opt.get("--nclr"))[0].save(sys.argv[3])
