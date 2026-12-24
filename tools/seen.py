"""Which redrawn labels (gfx/*.tsv) were really on screen in a tour: seen.py TOUR_DIR [--all]

tools/tour.py dumps the video memory of every scene every half second and keeps what was displayed as hashes (<scene>/seen.json):
sprites switched on and inside the screen, and 8x8 blocks of the backgrounds switched on. A sprite label counts as seen when half
of the sprites the redraw changed were up in one dump, a background label when 70% of its changed blocks were. The 3D engine draws the
sprites of the lower screen in stages and mini-games from textures no dump has: there the label's shape is looked for in the shots.
Prints the labels never seen, less those of docs/gfx_unseen.tsv (file, cell or `*`, reason). Exit 1 if any is left or a waiver is stale."""
import hashlib
import json
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import nitro  # noqa: E402

WAIVE = ROOT / "docs" / "gfx_unseen.tsv"


def digest(w, h, px):
    return hashlib.sha1(b"%d,%d," % (w, h) + bytes(px)).hexdigest()[:12]


def grid(raw, bpp, w, h):
    """Tile-ordered video memory as rows of pixels."""
    a = np.frombuffer(raw, np.uint8)
    if bpp == 4:
        a = np.stack((a & 15, a >> 4), 1).reshape(-1)
    return a.reshape(h // 8, w // 8, 8, 8).swapaxes(1, 2).reshape(h, w)


def sprites(vram, oam, disp, base):
    out = set()
    if not disp >> 12 & 1:
        return out
    for k in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * k)
        if a0 >> 8 & 3 == 2 or a0 >> 14 == 3 or a0 >> 10 & 3 == 3:  # off, no shape, bitmap
            continue
        w, h = nitro.OBJ[a0 >> 14][a1 >> 14]
        z = 2 if a0 >> 8 & 3 == 3 else 1
        x, y = a1 & 0x1FF, a0 & 0xFF
        if 256 <= x <= 512 - w * z or 192 <= y <= 256 - h * z:
            continue
        bpp = 8 if a0 >> 13 & 1 else 4
        n, row = a2 & 0x3FF, w * bpp
        if disp >> 4 & 1:
            at = base + n * (32 << (disp >> 20 & 3))
            raw = vram[at:at + w * h * bpp // 8]
        else:
            raw = b"".join(vram[base + n * 32 + j * 1024:][:row] for j in range(h // 8))
        if at_end(raw, w * h * bpp // 8) or not any(raw):
            continue
        out.add(digest(w, h, grid(raw, bpp, w, h).tobytes()))
    return out


def at_end(raw, n):
    return len(raw) != n


def blocks(vram, io, disp, base, big):
    """8x8 blocks of the text backgrounds that are switched on, flips undone."""
    out, mode = set(), disp & 7
    for bg in range(4):
        cnt = struct.unpack_from("<H", io, 8 + 2 * bg)[0]
        if not disp >> 8 + bg & 1 or bg == 0 and disp >> 3 & 1:
            continue
        wide = bg == 3 and mode in (1, 2, 3, 4, 5) or bg == 2 and mode in (2, 4, 5)  # affine or extended
        chars, screen = base + (cnt >> 2 & 15) * 0x4000, base + (cnt >> 8 & 31) * 0x800
        if big:
            chars, screen = chars + (disp >> 24 & 7) * 0x10000, screen + (disp >> 27 & 7) * 0x10000
        if wide:
            if cnt >> 7 & 1 or mode < 3 or bg == 2 and mode == 4:  # a bitmap or an 8-bit map: not used for labels
                continue
            n, bpp = (16 << (cnt >> 14)) ** 2, 8
        else:
            n, bpp = 1024 * (1, 2, 2, 4)[cnt >> 14], 8 if cnt >> 7 & 1 else 4
        raw = vram[screen:screen + 2 * n]
        for e in np.unique(np.frombuffer(raw[:len(raw) & ~1], np.uint16)):
            e = int(e)
            t = vram[chars + (e & 0x3FF) * 8 * bpp:][:8 * bpp]
            if at_end(t, 8 * bpp) or not any(t):
                continue
            g = grid(t, bpp, 8, 8)
            g = g[:, ::-1] if e & 0x400 else g
            g = g[::-1] if e & 0x800 else g
            out.add(digest(8, 8, g.tobytes()))
    return out


def dump(prefix):
    """What one L.dump_ppu shows: a sorted list of hashes."""
    vram, oam, io = (Path(str(prefix) + e).read_bytes() for e in (".vram.bin", ".oam.bin", ".io.bin"))
    a, b = (struct.unpack_from("<I", io, k)[0] for k in (0, 0x60))
    return sorted(sprites(vram, oam[:0x400], a, 0xA0000) | sprites(vram, oam[0x400:], b, 0xE0000)
                  | blocks(vram, io, a, 0, True) | blocks(vram, io[0x60:], b, 0x80000, False) | ({"3D"} if a >> 3 & 1 else set()))


def picture(tiles, q):
    """The pixels of a sprite, row by row: 8 in a row always lie together in the file."""
    px, t = tiles.px[0], tiles.files[0]
    at = (tiles.at(t, q.idx, q.w, q.h, i, j) for j in range(q.h) for i in range(0, q.w, 8))
    return b"".join(bytes(px[k:k + 8]).ljust(8, b"\0") for k in at)


def labels():
    """{(file, cell): (text, hashes the redraw added)}; a screen's labels are told apart by their box."""
    import build
    import gfx
    orig = build.ROM.read_bytes()
    old, new = gfx.Store(build.load(orig)), gfx.Store(build.load(build.OUT.read_bytes()))
    banks, out = {}, {}
    for _, _, name, cell, text, opts in gfx.rows():
        o = gfx.options(opts)
        if name not in banks:
            banks[name] = [gfx.Screen(s, name, o.get("ncgr")) if name.endswith(".NSCR") else gfx.Bank(s, name) for s in (old, new)]
        a, b = banks[name]
        if name.endswith(".NSCR"):
            x, y, w, h = gfx.rect(o["box"]) if "box" in o else (0, 0, a.w, a.h)
            want = {digest(8, 8, bytes(v for r in b.block(p) for v in r)) for p in b.map
                    if x - 8 < p[0] * 8 < x + w and y - 8 < p[1] * 8 < y + h and a.block(p) != b.block(p)}
            out[name, o.get("box", "-")] = text, want
        else:
            sets = []
            for bank in (a, b):
                sets.append({digest(q.w, q.h, px) for q in bank.cells[int(cell)] if any(px := picture(bank.t, q))})
            key = name, cell
            out[key] = (" / ".join(filter(None, (out[key][0], text))) if key in out else text), sets[1] - sets[0]
    return out, banks


def shape(bank, ci, want):
    """The redrawn sprites of a cell as [(y, x) array] of up to 40 points per colour, commonest colours first."""
    cell = bank.cells[ci]
    objs = [k for k, q in enumerate(cell) if digest(q.w, q.h, picture(bank.t, q)) in want]
    by = {}
    for (x, y), v in bank.pixels(ci, objs).items():
        by.setdefault(v, []).append((y, x))
    top = sorted((sorted(p) for p in by.values() if len(p) >= 12), key=len, reverse=True)[:4]
    return [np.array(p)[np.linspace(0, len(p) - 1, min(len(p), 40)).astype(int)] for p in top]


def on_shot(im, colours):
    """True where every colour of the picture is one flat colour of the shot (whatever the palette) and the two commonest differ.
    For what the 3D engine draws (lower screen of stages and mini-games): its textures aren't in the dump."""
    if len(colours) < 2:
        return False
    h, w = np.concatenate(colours).max(0) + 1
    H, W = im.shape[0] - h + 1, im.shape[1] - w + 1

    def far(a, b, by):  # .max(-1) over three channels is ten times slower
        d = np.abs(a - b) > by
        return d[..., 0] | d[..., 1] | d[..., 2]

    def view(p):
        return im[p[0]:p[0] + H, p[1]:p[1] + W]

    def at(p):
        return im[ys + p[0], xs + p[1]]
    keep = far(view(colours[0][0]), view(colours[1][0]), 60)
    for pts in colours[:2]:  # most places drop out here, before the slower look at single points
        for p in pts[len(pts) // 2], pts[-1]:
            keep &= ~far(view(p), view(pts[0]), 24)
    ys, xs = np.nonzero(keep)
    for pts in colours:
        for p in pts[1:]:
            if not len(ys):
                return False
            keep = ~far(at(p), at(pts[0]), 24)
            ys, xs = ys[keep], xs[keep]
    return len(ys) > 0


def shots(tour):
    """[(scene, picture)] of the tours that used the 3D engine."""
    from PIL import Image
    out = []
    for f in sorted(Path(tour).rglob("seen.json")):
        if "3D" in {h for d in json.loads(f.read_text(encoding="ascii")) for h in d}:
            out += [(f.parent.name, np.asarray(Image.open(p).convert("RGB"), np.int16)) for p in sorted(f.parent.glob("s*.png"))]
    return out


DRAWN = []


def load(tour):
    DRAWN[:] = shots(tour)


def first(look):
    """The first scene that drew this shape with the 3D engine, as a set."""
    return {s for s in [next((s for s, im in DRAWN if on_shot(im, look)), None)] if s}


def main(tour, everything):
    up = {}
    for f in sorted(Path(tour).rglob("seen.json")):
        for k, d in enumerate(json.loads(f.read_text(encoding="ascii"))):
            up[f.parent.name, k] = set(d)
    walk = {}  # a stage's map is loaded piece by piece as it scrolls: its blocks count over the whole scene
    for (s, _), d in up.items():
        walk.setdefault((s, 0), set()).update(d)
    where, missing, blank = {}, [], []
    want_all, banks = labels()
    looks = {}
    for key, (text, want) in want_all.items():
        if not want:
            blank.append((key, text))
            continue
        share = 0.7 if key[0].endswith(".NSCR") else 0.5
        where[key] = {s for (s, _), d in (walk if "/map_n" in key[0] else up).items() if len(want & d) >= share * len(want)}
        if not where[key] and not key[0].endswith(".NSCR"):
            looks[key] = shape(banks[key[0]][1], int(key[1]), want)
    with ProcessPoolExecutor(4, initializer=load, initargs=(tour,)) as ex:
        where.update(zip(looks, ex.map(first, looks.values())))
    for key, hits in where.items():
        text = want_all[key][0]
        if not hits:
            missing.append((key, text))
        elif everything:
            print("%s\t%s\t%s\t%s" % (*key, text, ",".join(sorted(hits)[:6])))
    waived, used = {}, set()
    if WAIVE.is_file():
        for s in WAIVE.read_text(encoding="utf-8").splitlines():
            if s and not s.startswith("#"):
                name, cell, why = s.split("\t")
                waived[name, cell] = why
    left = []
    for (name, cell), text in missing:
        w = next((k for k in ((name, cell), (name, "*")) if waived.get(k)), None)
        used.add(w) if w else left.append((name, cell, text))
    for m in left:
        print("NOT SEEN\t%s\t%s\t%s" % m)
    stale = [k for k in waived if k not in used]
    for k in stale:
        print("STALE WAIVER\t%s\t%s" % k)
    print("%d labels: %d seen, %d waived, %d not seen, %d without a change of their own" % (
        len(where) + len(blank), len(where) - len(missing), len(missing) - len(left), len(left), len(blank)))
    return bool(left or stale)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], "--all" in sys.argv))
