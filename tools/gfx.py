"""Text drawn as graphics, redrawn in English from gfx/*.tsv (docs/graphics-brief.md explains the rows). build.py calls apply().

    gfx.py info STEM            cells of a bank: number, box, objects (position, size, palette, first tile), equal cells
    gfx.py show STEM OUT.png [CELLS]   every distinct cell with its number, the game's left, ours right (x2); CELLS like 3,8-12
    gfx.py show FILE.NSCR OUT.png [X,Y,W,H]   the same for a screen; a part of it is shown x4
    gfx.py style STEM CELL [X,Y,W,H]   the colours label() would copy from that part of a cell (CELL `-` for a .NSCR)
    gfx.py check [GROUP]        every row of gfx/*.tsv (or of one) applies; without GROUP also: no live survey row is missing

STEM is a path under file/ without extension, e.g. ui/ui_mmenu/ui10_obj_dn. Needs tools/unpack.py once (build: reads the ROM)."""
import re
import struct
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import font as en11  # noqa: E402
import nitro  # noqa: E402

FILES = ROOT / "work" / "files" / "file"
SPECS = ROOT / "gfx"
FONTS = {"brush": "Knewave-Regular.ttf", "label": "LilitaOne-Regular.ttf", "narrow": "Boogaloo-Regular.ttf"}


# ---- lettering ----
def letter(c, ft):
    """One letter of a face without smoothing, as {(x, y)} from the point it is drawn at."""
    im = Image.new("L", (ft.size * 2, ft.size * 3), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((0, 0), c, font=ft, fill=255)
    px = im.load()
    return {(i, j) for j in range(im.height) for i in range(im.width) if px[i, j]}


def dot_gap(c, ft):
    """The row to clear so that the dot of an i, j or ! stands clear of its stem; [] when the face leaves one at this size."""
    if c not in "ij!":
        return []
    rows = {j for _, j in letter(c, ft)}
    if len(rows) < max(rows) - min(rows) + 1:
        return []
    return [max(rows) - 2] if c == "!" else [min(rows) + 2]


DRAWN = {  # (face, letter, size) -> our own shape: both faces' G reads as a C at these sizes
    ("label", "G", 14): (".#####.", "#######", "###..##", "###....", "###....", "###.###", "###.###", "###..##", "#######", ".#####."),
    ("narrow", "G", 15): (".#####.", "##...##", "##...##", "##.....", "##.....", "##.####", "##.####", "##...##", "##...##", "##...##",
                          ".#####."),
    ("label", ".", 13): ("###", "###", "###"),  # 3 x 2 reads as a hyphen
}


def stand_in(c, face, ft):
    """A readable shape for a letter that isn't at this size, in the place of the face's own; None = keep the face's own."""
    other = "label"
    if (face, c, ft.size) in DRAWN:
        rows, own = DRAWN[face, c, ft.size], letter(c, ft)
        foot = letter("n", ft) if c == "." else own  # the small letters end a row below the face's own full stop
        x, y = min(i for i, _ in own), max(j for _, j in foot) - len(rows) + 1
        return {(x + i, y + j) for j, r in enumerate(rows) for i, v in enumerate(r) if v == "#"}
    if face == "brush" and c in "aNP":  # read as o, M and A: the label face's, as high and as slanted
        sizes, slant = range(ft.size + 8, 5, -1), 0.25
    elif face == "brush" and c == "M" and ft.size < 20:  # reads as an H; the label face's is too wide
        sizes, slant, other = range(ft.size + 10, 5, -1), 0.25, "narrow"
    elif (face, c, ft.size) == ("label", "r", 14):  # reads as a v
        sizes, slant = [15, 13], 0
    else:
        return None
    own = letter(c, ft)
    ys, xs = [j for _, j in own], [i for i, _ in own]
    for size in sizes:
        ink = letter(c, ImageFont.truetype(str(ROOT / "fonts" / FONTS[other]), size))
        low = max(j for _, j in ink)
        if low - min(j for _, j in ink) <= max(ys) - min(ys):
            ink = {(i + round((low - j) * slant), j - low + max(ys)) for i, j in ink}
            left, right = min(i for i, _ in ink), max(i for i, _ in ink)
            return {(i + (min(xs) + max(xs) - left - right) // 2, j) for i, j in ink}


def mask(text, face, size, sp=0):
    """One line as {(x, y)} of ink, y 0 = top of the capitals; returns (ink, width, capital height)."""
    if face == "pixel":  # the message font, 8 px capitals
        ink, x = set(), 0
        for c in text:
            ink |= {(x + i, y - 1) for y, r in enumerate(en11.GLYPHS[c]) for i, v in enumerate(r) if v == "#"}
            x += en11.WIDTH[c] + sp
        return ink, x - 1 - sp, 8
    ft = ImageFont.truetype(str(ROOT / "fonts" / FONTS[face]), size)
    im = Image.new("L", (int(ft.getlength(text)) + len(text) * max(sp, 0) + 40, size * 3), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    top, base = (ft.getbbox("H", mode="1")[k] + size for k in (1, 3))
    px = im.load()
    at = [10 + round(ft.getlength(text[:k]) + sp * k) for k in range(len(text))]
    other = {c: stand_in(c, face, ft) for c in set(text)}
    moved = False
    for k in [m.end() - 1 for m in re.finditer(r"[a-z]\.(?= |$)", text)] if face == "label" else []:
        word, dot = ({i + at[n] for i, _ in letter(text[n], ft)} for n in (k - 1, k))
        if min(dot) < max(word) + 2:  # a full stop that touches its word moves off it
            at[k] += max(word) + 2 - min(dot)
            moved = True
    if sp or moved or any(other.values()):
        for c, x in zip(text, at):
            if other[c]:
                for i, j in other[c]:
                    px[x + i, size + j] = 255
            else:
                d.text((x, size), c, font=ft, fill=255)
    else:
        d.text((10, size), text, font=ft, fill=255)
    if face != "brush":
        for c, x in zip(text, at):
            for j in dot_gap(c, ft):
                for i in range(x, x + round(ft.getlength(c))):
                    px[i, size + j] = 0
    ink = {(i, j - top) for j in range(im.height) for i in range(im.width) if px[i, j]}
    x0 = min(i for i, _ in ink)
    return {(i - x0, j) for i, j in ink}, max(i for i, _ in ink) - x0 + 1, base - top


def grow(ink):
    return {(x + i, y + j) for x, y in ink for i in (-1, 0, 1) for j in (-1, 0, 1)}


class Style:
    """fill: colour index per row, top to bottom, stretched over the letters; rings: outline indices, inside out."""

    def __init__(self, fill, rings, pal=0):
        self.fill, self.rings, self.pal = list(fill), list(rings), pal

    def paint(self, ink, cap):
        """{(x, y): index}"""
        out = {}
        layers = [ink]
        for _ in self.rings:
            layers.append(grow(layers[-1]))
        for ring, layer in reversed(list(zip(self.rings, layers[1:]))):
            out.update(dict.fromkeys(layer, ring))
        n = len(self.fill)
        out.update({(x, y): self.fill[min(n - 1, max(0, y * n // cap))] for x, y in ink})
        return out


def style_of(px, box=None, bg=()):
    """Copy the colours of the lettering in px {(x, y): (palette, index)}. Rings are read from the edge inwards while one index
    covers most of the edge; what is left is the fill, its commonest index per row."""
    if box:
        x, y, w, h = box
        px = {(i, j): v for (i, j), v in px.items() if x <= i < x + w and y <= j < y + h}
    px = {k: v for k, v in px.items() if v[1] and v[1] not in bg}
    if not px:
        raise ValueError("no lettering there")
    pal = Counter(v[0] for v in px.values()).most_common(1)[0][0]
    left, rings = {k: v[1] for k, v in px.items()}, []
    while len(rings) < 2:
        edge = Counter(v for (x, y), v in left.items() if any(n not in left for n in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))))
        idx, n = edge.most_common(1)[0]
        rest = {k: v for k, v in left.items() if v != idx}
        if n < 0.7 * sum(edge.values()) or len(rest) < 0.15 * len(left):
            break
        rings.insert(0, idx)
        left = rest
    rows = {}
    for (_, y), v in left.items():
        if v not in rings:
            rows.setdefault(y, Counter())[v] += 1
    total = sum(rows.values(), Counter())
    if total.most_common(1)[0][1] > 0.5 * sum(total.values()):  # one colour with soft edges, no gradient
        return Style([total.most_common(1)[0][0]], rings, pal)
    most = max(sum(c.values()) for c in rows.values())
    fill = [c.most_common(1)[0][0] for _, c in sorted(rows.items()) if sum(c.values()) > most * 0.2]  # not the stray edge rows
    runs = [v for k, v in enumerate(fill) if not k or fill[k - 1] != v]
    top, n = Counter(fill).most_common(1)[0]
    if len(runs) > len(set(runs)) or n > 0.5 * len(fill):  # a colour that comes back is a soft edge, not a gradient
        return Style([top], rings, pal)
    return Style(fill, rings, pal)


# ---- cell banks ----
class Tiles:
    """The pixels of a tile file and of its twin (the same picture as NCGR and as NCBR), addressed the way objects do."""

    def __init__(self, store, stem):
        folder, name = stem.rsplit("/", 1)
        near = store.best(stem + ".NCER", ["NCGR", "NCBR"])
        self.names = [n for n in (folder + "/" + near.stem + e for e in (".NCGR", ".NCBR")) if n in store]
        self.store = store
        self.files = [nitro.Tiles(store[n]) for n in self.names]
        self.px = [bytearray(t.px) for t in self.files]
        self.n = self.files[0].n
        self.bpp = self.files[0].bpp

    def at(self, t, idx, w, h, x, y):
        """Offset in t.px of pixel (x, y) of the object starting at tile idx."""
        if t.linear and t.w != 0xFFFF:
            return (idx // t.w * 8 + y) * t.w * 8 + idx % t.w * 8 + x
        if t.linear:
            return idx * 64 + y * w + x
        row = t.w if t.map == 0 and t.w != 0xFFFF else w // 8
        return (idx + y // 8 * row + x // 8) * 64 + y % 8 * 8 + x % 8

    def tiles(self, idx, w, h):
        t = self.files[0]
        row = t.w if t.map == 0 and t.w != 0xFFFF else w // 8
        return {idx + j * row + i for j in range(h // 8) for i in range(w // 8)}

    @property
    def two_d(self):
        t = self.files[0]
        return t.w if t.map == 0 and t.w != 0xFFFF else 0

    def get(self, idx, w, h, x, y):
        k = self.at(self.files[0], idx, w, h, x, y)
        return self.px[0][k] if k < len(self.px[0]) else 0

    def set(self, idx, w, h, x, y, v):
        for t, px in zip(self.files, self.px):
            k = self.at(t, idx, w, h, x, y)
            if k >= len(px):
                raise ValueError("%s: tile %d is outside the file" % (self.names[0], k // 64))
            px[k] = v

    def extend(self, n):
        for px in self.px:
            px += bytes(64 * n)
        self.n += n

    def save(self):
        for name, t, px in zip(self.names, self.files, self.px):
            raw = bytes(px) if t.bpp == 8 else bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
            d = bytearray(self.store[name])
            at = d.index(b"RAHC")
            size, off = struct.unpack_from("<II", d, at + 8 + 16)
            grown = len(raw) - size
            d[at + 8 + off:at + 8 + off + size] = raw
            if grown:
                struct.pack_into("<I", d, at + 8 + 16, len(raw))
                struct.pack_into("<I", d, at + 4, struct.unpack_from("<I", d, at + 4)[0] + grown)
                struct.pack_into("<I", d, 8, struct.unpack_from("<I", d, 8)[0] + grown)
            self.store[name] = bytes(d)


class Obj:
    """One hardware sprite of a cell; x, y are the top left corner of its picture."""

    def __init__(self, a0, a1, a2, bank):
        self.a0, self.a1, self.a2 = a0, a1, a2
        self.w, self.h = nitro.OBJ[min(a0 >> 14, 2)][a1 >> 14]
        self.twice = a0 & 0x300 == 0x300
        self.x = (a1 & 0x1FF) - (512 if a1 & 0x100 else 0) + (self.w // 2 if self.twice else 0)
        self.y = (a0 & 0xFF) - (256 if a0 & 0x80 else 0) + (self.h // 2 if self.twice else 0)
        self.idx = ((a2 & 0x3FF) << bank.shift) // (2 if bank.t.bpp == 8 else 1)
        self.pal = a2 >> 12
        self.fx, self.fy = (not a0 & 0x100 and bool(a1 & f) for f in (0x1000, 0x2000))

    def local(self, x, y):
        """Cell position -> pixel of the object, or None."""
        x, y = x - self.x, y - self.y
        if 0 <= x < self.w and 0 <= y < self.h:
            return (self.w - 1 - x if self.fx else x), (self.h - 1 - y if self.fy else y)


class Bank:
    def __init__(self, store, stem):
        self.store, self.stem, self.name = store, stem, stem + ".NCER"
        d = store[self.name]
        self.t = Tiles(store, stem)
        raw, mapping = nitro.cells(d)
        self.shift = {0x100010: 1, 0x200010: 2, 0x300010: 3}.get(self.t.files[0].map, mapping if mapping < 4 else 0)
        self.unit = max(1, (1 << self.shift) // (2 if self.t.bpp == 8 else 1))  # tiles per step of an object's tile number
        self.cells = [[Obj(*o, self) for o in c] for c in raw]
        self.free, self.written, self.dirty, self.grown = set(), {}, False, 0

    def box(self, objs):
        x, y = min(o.x for o in objs), min(o.y for o in objs)
        return x, y, max(o.x + o.w for o in objs) - x, max(o.y + o.h for o in objs) - y

    def pixels(self, ci, objs=None):
        """{(x, y): (palette, index)} of the front pixels, relative to the top left corner of the cell's box."""
        cell = self.cells[ci]
        x0, y0, _, _ = self.box(cell)
        out = {}
        for k, o in reversed(list(enumerate(cell))):
            if objs is None or k in objs:
                for y in range(o.h):
                    for x in range(o.w):
                        v = self.t.get(o.idx, o.w, o.h, o.w - 1 - x if o.fx else x, o.h - 1 - y if o.fy else y)
                        if v:
                            out[o.x - x0 + x, o.y - y0 + y] = (o.pal, v)
        return out

    def put(self, ci, px, objs=None):
        """In place: px {(x, y): index or None = clear} through the front object that covers each pixel."""
        cell = self.cells[ci]
        x0, y0, _, _ = self.box(cell)
        use = [o for k, o in enumerate(cell) if objs is None or k in objs]
        for (x, y), v in px.items():
            hit = [(o, p) for o in use if (p := o.local(x + x0, y + y0))]
            if not hit:
                if v is not None:
                    raise ValueError("%s cell %d: pixel %d,%d is outside its objects" % (self.stem, ci, x, y))
                continue
            for n, (o, p) in enumerate(hit):
                # the front object gets the colour, objects behind it only lose old ink where the pixel is cleared
                if n and v is not None:
                    break
                self.poke(o, p, v or 0)

    def poke(self, o, p, v):
        key = (o.idx, *p) if self.t.two_d == 0 else self.t.at(self.t.files[0], o.idx, o.w, o.h, *p)
        if self.written.setdefault(key, v) != v:
            raise ValueError("%s: tile %d painted twice with different pixels (shared by two cells)" % (self.stem, o.idx))
        self.t.set(o.idx, o.w, o.h, *p, v)
        self.dirty = True

    def twins(self, ci, objs):
        """Cells drawing the same tiles as the chosen objects of cell ci: [(cell, object numbers)]."""
        want = [(self.cells[ci][k].idx, self.cells[ci][k].w, self.cells[ci][k].h) for k in objs]
        out = []
        for c, cell in enumerate(self.cells):
            have = [(o.idx, o.w, o.h) for o in cell]
            if set(want) <= set(have):
                out.append((c, [have.index(w) for w in want]))
        return out

    def release(self, groups):
        """Tiles only the objects of `groups` [(cell, objects)] use become free."""
        gone = {(c, k) for c, ks in groups for k in ks}
        used, old = set(), set()
        for c, cell in enumerate(self.cells):
            for k, o in enumerate(cell):
                (old if (c, k) in gone else used).update(self.t.tiles(o.idx, o.w, o.h))
        self.free |= {i for i in old - used if i < self.t.n}

    def alloc(self, w, h):
        need = w * h // 64
        for idx in sorted(self.free):
            if idx % self.unit == 0:
                want = self.t.tiles(idx, w, h)
                if want <= self.free and (not self.t.two_d or idx % self.t.two_d + w // 8 <= self.t.two_d):
                    self.free -= {i for i in want} if self.t.two_d else set(range(idx, idx + -(-need // self.unit) * self.unit))
                    return idx
        if self.t.two_d:
            raise ValueError("%s: no free tiles left for a %dx%d object" % (self.stem, w, h))
        idx, n = -(-self.t.n // self.unit) * self.unit, -(-need // self.unit) * self.unit
        self.t.extend(idx + n - self.t.n)
        self.grown += n
        return idx

    def replace(self, ci, objs, parts, whole=False):
        """New objects for parts [(palette, {(x, y): index})] (cell box coordinates) instead of the chosen ones, in every cell that
        drew them. whole: one 64x64 object per part, for labels the game zooms (it scales each object around its own middle)."""
        groups = self.twins(ci, objs)
        x0, y0, _, _ = self.box(self.cells[ci])
        made = []
        for pal, px in parts:
            for x, y, w, h in [square(px)] if whole else split(px):
                idx = self.alloc(w, h)
                for j in range(h):
                    for i in range(w):
                        self.t.set(idx, w, h, i, j, px.get((x + i, y + j), 0))
                made.append((pal, x, y, w, h, idx))
        first = self.cells[ci][objs[0]]
        pals = {o.pal for o in (self.cells[ci][k] for k in objs)}
        for c, ks in groups:
            cell = self.cells[c]
            like = cell[ks[0]]
            new = [self.make(like, x + x0 + like.x - first.x, y + y0 + like.y - first.y, w, h, idx,
                             like.pal if len(pals) == 1 and like.pal != first.pal else pal) for pal, x, y, w, h, idx in made]
            at = min(ks)
            self.cells[c] = cell[:at] + new + [o for k, o in enumerate(cell[at:], at) if k not in ks]
        self.dirty = True

    def make(self, like, x, y, w, h, idx, pal):
        shape, size = next((s, z) for s, row in enumerate(nitro.OBJ) for z, wh in enumerate(row) if wh == (w, h))
        x, y = (x - w // 2, y - h // 2) if like.twice else (x, y)
        if not -256 <= x < 256 or not -128 <= y < 128:
            raise ValueError("%s: object at %d,%d is out of range" % (self.stem, x, y))
        keep1 = 0x3E00 if like.a0 & 0x100 else 0
        number = idx * (2 if self.t.bpp == 8 else 1) >> self.shift
        if number > 0x3FF:
            raise ValueError("%s: tile number too big" % self.stem)
        return Obj(like.a0 & 0x3F00 | y & 0xFF | shape << 14, like.a1 & keep1 | x & 0x1FF | size << 14,
                   like.a2 & 0xC00 | number | pal << 12, self)

    def save(self):
        if not self.dirty:
            return
        self.t.save()
        d = self.store[self.name]
        at = d.index(b"KBEC")
        size = struct.unpack_from("<I", d, at + 4)[0]
        b = d[at + 8:at + size]
        n, attr, off, _, part = struct.unpack_from("<HHIII", b, 0)
        if part:
            raise ValueError(self.name + ": has partition data")
        step, heads, oams = 16 if attr & 1 else 8, b"", b""
        for i, cell in enumerate(self.cells):
            head = bytearray(b[off + i * step:off + (i + 1) * step])
            struct.pack_into("<H", head, 0, len(cell))
            struct.pack_into("<I", head, 4, len(oams))
            if step == 16 and cell:
                x, y, w, h = self.box(cell)
                box = struct.unpack_from("<4h", head, 8)
                struct.pack_into("<4h", head, 8, max(box[0], x + w), max(box[1], y + h), min(box[2], x), min(box[3], y))
            heads += head
            oams += b"".join(struct.pack("<HHH", o.a0, o.a1, o.a2) for o in cell)
        new = b[:off] + heads + oams
        new += bytes(-len(new) % 4)
        out = bytearray(d[:at + 4] + struct.pack("<I", len(new) + 8) + new + d[at + size:])
        struct.pack_into("<I", out, 8, len(out))
        self.store[self.name] = bytes(out)

    def image(self, ci, scale=1):
        pal = nitro.palette(self.store[self.palette()])
        cell = self.cells[ci]
        if not cell:
            return Image.new("RGB", (8, 8))
        _, _, w, h = self.box(cell)
        im = Image.new("RGB", (w, h), (60, 0, 60))
        for (x, y), (p, v) in self.pixels(ci).items():
            k = v if self.t.bpp == 8 else p * 16 + v
            im.putpixel((x, y), pal[k] if k < len(pal) else pal[v] if v < len(pal) else (255, 0, 255))
        return im.resize((w * scale, h * scale), 0)

    def palette(self):
        f = self.store.best(self.name, ["NCLR"])
        return self.stem.rsplit("/", 1)[0] + "/" + f.name


def split(px):
    """Cover the ink with objects: bands of 32, 16 and 8 rows from the top, each cut into 64/32, 32, 16 and 8 px pieces; pieces
    without ink are left out."""
    y0, y1 = min(y for _, y in px), max(y for _, y in px) + 1
    out, y = [], y0
    while y < y1:
        left = y1 - y
        h = 32 if left > 24 else 16 if left > 8 else 8
        xs = sorted({x for x, j in px if y <= j < y + h})
        k = 0
        while k < len(xs):
            x, wide = xs[k], [(8, 8), (16, 8), (32, 8)] if h == 8 else [(8, 16), (16, 16), (32, 16)] if h == 16 else \
                [(8, 32), (16, 32), (32, 32), (64, 32)]
            run = max(i for i in xs[k:] if i < x + wide[-1][0]) - x + 1
            w = min(w for w, _ in wide if w >= run)
            out.append((x, y, w, h))
            while k < len(xs) and xs[k] < x + w:
                k += 1
        y += h
    return out


def square(px):
    """One 64x64 object with the ink in its middle."""
    x0, y0, x1, y1 = (f(p[k] for p in px) for f in (min, max) for k in (0, 1))
    if x1 - x0 > 63 or y1 - y0 > 63:
        raise ValueError("whole=1: the ink is bigger than 64x64")
    return (x0 + x1 + 1) // 2 - 32, (y0 + y1 + 1) // 2 - 32, 64, 64


# ---- screens ----
class Screen:
    """A background screen and its tiles. set() changes pixels; save() puts changed 8x8 blocks into tiles nobody uses any more, then
    into blank new ones. Other screens drawn from the same tiles keep theirs."""

    def __init__(self, store, name, ncgr=None):
        self.store, self.name = store, name
        folder = name.rsplit("/", 1)[0]
        self.tile_name = folder + "/" + (ncgr or store.best(name, ["NCGR", "NCBR"]).name)
        self.t = nitro.Tiles(store[self.tile_name])
        d = store[name]
        self.at = d.index(b"NRCS") + 8
        self.w, self.h, _, self.fmt = struct.unpack_from("<HHHH", d, self.at)  # the third is the colour mode
        if self.fmt == 1:
            raise ValueError(name + ": affine screens are not supported")
        tw, th = self.w // 8, self.h // 8
        self.order = [(bx + x, by + y) for by in range(0, th, 32) for bx in range(0, tw, 32)
                      for y in range(min(32, th - by)) for x in range(min(32, tw - bx))]
        self.map = {p: struct.unpack_from("<H", d, self.at + 12 + 2 * i)[0] for i, p in enumerate(self.order)}
        self.new = {}

    def block(self, p):
        e = self.map[p]
        t = self.t.tile(e & 0x3FF)
        rows = [t[8 * r:8 * r + 8] for r in range(8)]
        rows = [r[::-1] for r in rows] if e & 0x400 else rows
        return [list(r) for r in (rows[::-1] if e & 0x800 else rows)]

    def get(self, x, y):
        p = (x // 8, y // 8)
        b = self.new.get(p) or self.block(p)
        return self.map[p] >> 12, b[y % 8][x % 8]

    def pixels(self):
        return {(x, y): self.get(x, y) for y in range(self.h) for x in range(self.w)}

    def set(self, x, y, v):
        p = (x // 8, y // 8)
        self.new.setdefault(p, self.block(p))[y % 8][x % 8] = v

    def save(self):
        others = Counter()
        folder = self.name.rsplit("/", 1)[0] + "/"
        for n in self.store.names(folder):
            if n.upper().endswith(".NSCR") and n != self.name and self.store.best(n, ["NCGR", "NCBR"]).name == self.tile_name[len(folder):]:
                others.update(e & 0x3FF for e in Screen(self.store, n).map.values())
        changed = {p: bytes(v for r in b for v in r) for p, b in self.new.items() if b != self.block(p)}
        used = {e & 0x3FF for p, e in self.map.items() if p not in changed} | set(others)
        free = sorted({self.map[p] & 0x3FF for p in changed} - used)
        px, done, n = bytearray(self.t.px), {bytes(self.t.tile(i)): i for i in sorted(used, reverse=True)}, self.t.n
        for p, b in sorted(changed.items()):
            if b not in done:
                if free:
                    k = free.pop(0)
                else:
                    k, n = n, n + 1
                    px += bytes(64)
                if k > 0x3FF:
                    raise ValueError(self.name + ": over 1024 tiles")
                px[k * 64:k * 64 + 64] = b
                done[b] = k
            self.map[p] = self.map[p] & 0xF000 | done[b]
        d = bytearray(self.store[self.name])
        for i, p in enumerate(self.order):
            struct.pack_into("<H", d, self.at + 12 + 2 * i, self.map[p])
        self.store[self.name] = bytes(d)
        t = Tiles.__new__(Tiles)
        t.names, t.store, t.files, t.px = [self.tile_name], self.store, [self.t], [px]
        t.save()
        if n > self.t.n:  # the header's row count, for loaders that size the picture by it
            print("  %s: %d tiles more" % (self.tile_name, n - self.t.n))
        self.__init__(self.store, self.name, self.tile_name.rsplit("/", 1)[1])

    def image(self, scale=1):
        f = self.store.best(self.tile_name, ["NCLR"])
        pal = nitro.palette(self.store[self.name.rsplit("/", 1)[0] + "/" + f.name])
        im = Image.new("RGB", (self.w, self.h))
        for (x, y), (p, v) in self.pixels().items():
            k = p * 16 + v if self.t.bpp == 4 else v
            im.putpixel((x, y), pal[k] if k < len(pal) else (255, 0, 255))
        return im.resize((self.w * scale, self.h * scale), 0)


# ---- rows ----
def options(text):
    out = {}
    for w in text.split():
        k, _, v = w.partition("=")
        out[k] = v or "1"
    return out


def numbers(s):
    return [n for part in s.split(",") for n in (range(int(part.split("-")[0]), int(part.split("-")[-1]) + 1))]


def rect(s):
    return tuple(int(v) for v in s.split(","))


def lay(lines, face, size, sp, width, gap, align, styles, x, y, height, valign="m"):
    """[(style, {(x, y): index})] for lines of [(style number, text)] placed in the box x, y, width, height."""
    out, done = {}, []
    rows = []
    for segs in lines:
        cur, parts = 0, []
        for n, text in segs:
            ink, w, cap = mask(text.strip() or ".", face, size, sp)
            lead = (len(text) - len(text.lstrip())) and round(size * 0.3)
            parts.append((n, {(i + cur + lead, j) for i, j in ink}, cap))
            cur += lead + w + (round(size * 0.3) if text != text.rstrip() else 1)
        rows.append((parts, max(i for _, ink, _ in parts for i, _ in ink) + 1, parts[0][2]))
    edge = max(len(s.rings) for s in styles)
    cap = rows[0][2]
    pitch = cap + gap
    total = pitch * (len(rows) - 1) + cap
    top = y + (height - total) // 2 if valign == "m" else y + edge
    for n, (parts, w, _) in enumerate(rows):
        left = {"l": x + edge, "c": x + (width - w) // 2, "r": x + width - edge - w}[align]
        if w + 2 * edge > width:
            return None, w + 2 * edge
        for s, ink, _ in parts:
            px = styles[s].paint(ink, cap)
            out.setdefault(s, {}).update({(i + left, j + top + n * pitch): v for (i, j), v in px.items()})
    done = sorted(out.items())
    return done, 0


def fit(text, o, styles, x, y, w, h):
    """Letters as big as asked, then smaller, then the narrow face, then the message font, until the text is inside the box."""
    lines = []
    for line in text.split("|"):
        lines.append([(k % 2, s) for k, s in enumerate(line.split("^")) if s])
    face, size = o.get("font", "label"), int(o.get("size", 14))
    tries = [(face, s) for s in range(size, int(o.get("min", 12)) - 1, -1)]
    if face != "pixel":
        tries += [("narrow", s) for s in range(size + 1, 13, -1)] + [("pixel", 11)]
    edge = max(len(s.rings) for s in styles)
    for f, s in tries:
        gap = int(o.get("gap", 4 + edge))
        cap = 8 if f == "pixel" else mask("H", f, s)[2]
        if (cap + gap) * (len(lines) - 1) + cap + 2 * edge > h:
            continue
        got, _ = lay(lines, f, s, int(o.get("sp", 0)), w, gap, o.get("align", "c"), styles, x, y, h, o.get("valign", "m"))
        if got:
            return got, (f, s)
    raise ValueError("%r does not fit %dx%d" % (text, w, h))


def styles_from(px, o, bg=()):
    """Style 0 from `like=X,Y,W,H` (default: everything), style 1 (between ^ and ^) from `alt=`; `fill=`, `ring=`, `pal=` override."""
    out = [style_of(px, rect(o["like"]) if "like" in o else None, bg)]
    if "alt" in o:
        out.append(style_of(px, rect(o["alt"]), bg))
    for n, k in ((0, ""), (1, "2")):
        if "fill" + k in o or "ring" + k in o:
            while len(out) <= n:
                out.append(Style(out[0].fill, out[0].rings, out[0].pal))
            out[n].fill = numbers(o["fill" + k]) if "fill" + k in o else out[n].fill
            out[n].rings = ([] if o["ring" + k] == "0" else numbers(o["ring" + k])) if "ring" + k in o else out[n].rings
        if "pal" + k in o:
            out[n].pal = int(o["pal" + k])
    return out


def cut_shapes(px, boxes, paper):
    """The pixels inside the boxes [(x, y, w, h)] that belong to a shape of one colour reaching outside them: a plate's frame, not
    its lettering. px {(x, y): (palette, index)}; paper: indices that don't count."""
    inside = {p for p in px if any(x <= p[0] < x + w and y <= p[1] < y + h for x, y, w, h in boxes)}
    todo = [p for p in px if p not in inside and px[p][1] not in paper]
    cut = set()
    while todo:
        x, y = p = todo.pop()
        for q in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):  # slanted edges touch only at the corners
            if q in inside and q not in cut and px[q][1] == px[p][1]:
                cut.add(q)
                todo.append(q)
    return cut


def label(bank, ci, text, o):
    """A row of kind `paint` (in place) or `new` (new objects)."""
    objs = numbers(o["objs"]) if "objs" in o else list(range(len(bank.cells[ci])))
    px = bank.pixels(ci, objs)
    bg = numbers(o["bg"]) if "bg" in o else []
    if "as" in o:  # as=CELL:OBJS, the colours of another label
        cell, _, part = o["as"].partition(":")
        other = style_of(bank.pixels(int(cell), numbers(part) if part else None))
        o = {"fill": ",".join(map(str, other.fill)), "ring": ",".join(map(str, other.rings)) or "0", **o}
    if o["kind"] == "new":
        xs, ys = [x for x, _ in px], [y for _, y in px]
        if "box" in o:
            x, y, w, h = rect(o["box"])
        else:  # as big as the objects, around the middle (or the left or right end) of the old letters
            _, _, w, h = bank.box([bank.cells[ci][k] for k in objs])
            x = {"l": min(xs), "r": max(xs) + 1 - w}.get(o.get("align"), (min(xs) + max(xs) + 1 - w) // 2)
            y = (min(ys) + max(ys) + 1 - h) // 2
        got, used = fit(text, o, styles := styles_from(px, o, bg), x, y, w, h) if text else ([], None)
        if got:
            bank.replace(ci, objs, [(styles[s].pal, new) for s, new in got], "whole" in o)
        else:
            for c, ks in bank.twins(ci, objs):
                bank.cells[c] = [q for k, q in enumerate(bank.cells[c]) if k not in ks]
            bank.dirty = True
        return used
    x, y, w, h = rect(o["box"])
    inside = {k: v for k, v in px.items() if x <= k[0] < x + w and y <= k[1] < y + h}
    if not bg and len(inside) == w * h:  # a solid plate: its commonest colour is the paper
        bg = [Counter(v for _, v in inside.values()).most_common(1)[0][0]]
    back = bg[0] if bg else None
    style = styles_from(inside, {**o, **{k: o[k] for k in ("like", "alt") if k in o}}, bg)
    keep = set(numbers(o["keep"])) if "keep" in o else set()
    rim = cut_shapes(px, [(x, y, w, h)], {back}) if "frame" in o else set()
    new = {k: back for k, v in inside.items() if v[1] not in keep and k not in rim} if o.get("clear") != "0" else {}
    got, used = fit(text, o, style, x, y, w, h) if text else ([], None)
    for _, p in got:
        if rim & p.keys():
            raise ValueError("%r is painted over the plate's frame" % text)
        new.update(p)
    bank.put(ci, new, objs)
    return used


def screen_label(s, text, o):
    if "art" in o:  # a picture as big as the screen: grey = colour index, only where it is opaque
        im = Image.open(SPECS / "art" / o["art"])
        if im.mode != "LA" or im.size != (s.w, s.h):
            raise ValueError("%s: %s %s, not LA %s" % (o["art"], im.mode, im.size, (s.w, s.h)))
        grey = im.getchannel("L").tobytes()
        for k, a in enumerate(im.getchannel("A").tobytes()):
            if a:
                s.set(k % s.w, k // s.w, grey[k])
        return "art"
    x, y, w, h = rect(o["box"])
    px = {(i, j): s.get(i, j) for j in range(y, y + h) for i in range(x, x + w)}
    bg = numbers(o["bg"]) if "bg" in o else [Counter(v for _, v in px.values()).most_common(1)[0][0]]
    style = styles_from(px, o, bg)
    keep = set(numbers(o["keep"])) if "keep" in o else set()
    back = bg[0]
    for (i, j), v in px.items():
        if v[1] not in keep:
            s.set(i, j, back)
    got, used = fit(text, o, style, x, y, w, h) if text else ([], None)
    for _, p in got:
        for (i, j), v in p.items():
            s.set(i, j, v)
    return used


class Store(dict):
    """Files by path under file/: the unpacked ones, read when first asked for; what changes stays in memory."""

    def __init__(self, rom=None):
        super().__init__()
        self.rom = rom

    def __contains__(self, name):
        return super().__contains__(name) or (
            self.rom.filenames.idOf("file/" + name) is not None if self.rom else (FILES / name).exists())

    def __missing__(self, name):
        self[name] = bytes(self.rom.files[self.rom.filenames.idOf("file/" + name)]) if self.rom else (FILES / name).read_bytes()
        return self[name]

    def names(self, folder):
        if self.rom:
            return sorted(folder + n for n in self.rom.filenames["file/" + folder.rstrip("/")].files)
        return [folder + p.name for p in sorted((FILES / folder).iterdir())]

    def best(self, name, exts):
        """The tile or palette file that goes with a cell bank or screen, by name."""
        return nitro.best(Path(name), exts, self.names(name.rsplit("/", 1)[0] + "/"))


def rows():
    """[(group, line, file, cell, text, options)] of gfx/*.tsv"""
    out = []
    for f in sorted(SPECS.glob("*.tsv")):
        for n, s in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if s.strip() and not s.startswith("#"):
                cols = s.split("\t")
                if len(cols) != 4:
                    raise ValueError("%s:%d: %d columns, not 4 (file, cell, text, options)" % (f.name, n, len(cols)))
                out.append((f.stem, n, *cols))
    return out


def draw(store, only=None, log=None):
    """Apply every row (of the file `only`) to the store."""
    todo = {}
    for r in rows():
        if only is None or r[2] == only:
            todo.setdefault(r[2], []).append(r)
    for name, rs in todo.items():
        opts = [options(r[5]) for r in rs]
        if name.upper().endswith(".NSCR"):
            s = Screen(store, name, opts[0].get("ncgr"))
            for r, o in zip(rs, opts):
                used = where(r, screen_label, s, r[4], o)
                if log is not None:
                    log.append((r, used))
            s.save()
            continue
        bank = Bank(store, name)
        gone = []
        for r, o in zip(rs, opts):
            o["kind"] = "paint" if "box" in o and "new" not in o else "new"
            if o["kind"] == "new":
                gone += bank.twins(int(r[3]), numbers(o["objs"]) if "objs" in o else range(len(bank.cells[int(r[3])])))
        before = [list(c) for c in bank.cells]
        if gone:
            bank.release(gone)
        # styles are read from the original pixels: a new object may land on tiles a later row still has to look at
        fresh = Bank(Store(store.rom), name)
        for r, o in zip(rs, opts):
            used = where(r, relabel, bank, fresh, before, int(r[3]), r[4], o)
            if log is not None:
                log.append((r, used))
        bank.save()
        if bank.grown:
            print("  %s: %d tiles more" % (name, bank.grown))


def relabel(bank, fresh, before, ci, text, o):
    bank.pixels = lambda c, objs=None: fresh.pixels(c, objs)
    if [q.idx for q in bank.cells[ci]] != [q.idx for q in before[ci]] and o["kind"] == "new" and "objs" in o:
        raise ValueError("a row before this one already replaced objects of cell %d: give all its text in one row" % ci)
    return label(bank, ci, text, o)


def where(r, f, *args):
    try:
        return f(*args)
    except (ValueError, KeyError, IndexError) as e:
        raise ValueError("gfx/%s.tsv:%d: %s: %s" % (r[0], r[1], type(e).__name__, e)) from e


def apply(rom):
    """Build step: put the redrawn files into the ROM."""
    store = Store(rom)
    draw(store)
    for name, d in store.items():
        fid = rom.filenames.idOf("file/" + name)
        if rom.files[fid] != d:
            rom.files[fid] = d


def distinct(bank):
    """[(first cell, all cells that look the same)]"""
    seen = {}
    for ci, cell in enumerate(bank.cells):
        key = tuple((o.x, o.y, o.w, o.h, o.a2, o.fx, o.fy) for o in cell)
        seen.setdefault(key, []).append(ci)
    return list(seen.values())


def show(stem, out, part=None):
    if stem.upper().endswith(".NSCR"):
        a, b = Store(), Store()
        draw(b, stem)
        ims = [Screen(s, stem).image() for s in (a, b)]
        if part:
            x, y, w, h = rect(part)
            ims = [im.crop((x, y, x + w, y + h)) for im in ims]
        im = Image.new("RGB", (ims[0].width * 2 + 4, ims[0].height), (255, 255, 0))
        im.paste(ims[0], (0, 0))
        im.paste(ims[1], (ims[0].width + 4, 0))
        k = 4 if part else 2
        im.resize((im.width * k, im.height * k), 0).save(out)
        return
    old, store = Bank(Store(), stem), Store()
    draw(store, stem)
    new, tiles = Bank(store, stem), []
    for cells in distinct(old):
        if old.cells[cells[0]] and (not part or set(numbers(part)) & set(cells)):
            a, b = old.image(cells[0]), new.image(cells[0])
            im = Image.new("RGB", (a.width + b.width + 6, max(a.height, b.height, 10)), (25, 25, 40))
            im.paste(a, (0, 0))
            im.paste(b, (a.width + 6, 0))
            tiles.append((cells, im.resize((im.width * 2, im.height * 2), 0)))
    x = y = row = 0
    page = Image.new("RGB", (max([1040] + [im.width for _, im in tiles]), sum(im.height + 16 for _, im in tiles)), (25, 25, 40))
    for cells, im in tiles:
        if x and x + im.width > page.width:
            x, y, row = 0, y + row, 0
        ImageDraw.Draw(page).text((x, y), ",".join(map(str, cells[:8])), fill=(255, 255, 120))
        page.paste(im, (x, y + 12))
        x, row = x + max(im.width, 40) + 12, max(row, im.height + 16)
    page.crop((0, 0, page.width, y + row)).save(out)


def missing():
    """Exit text when a survey row the game can show is neither redrawn nor kept for a reason: gfx/*.done has a line per row,
    `line in docs/re/graphics-text.tsv<TAB>done`, or `<TAB>kept: reason`. None when all are there."""
    sys.path.insert(0, str(ROOT / "tools" / "re"))
    from live_gfx import SURVEY, live
    drawn = {r[2] for r in rows()}
    state, bad = {}, []
    for f in SPECS.glob("*.done"):
        for s in f.read_text(encoding="utf-8").splitlines():
            n, _, what = s.partition("\t")
            state[int(n)] = what
    alive = live()
    for n, s in enumerate(SURVEY.read_text(encoding="utf-8").splitlines(), 1):
        f, _, jp = s.split("\t")[:3]
        what = state.get(n, "")
        ok = what == "done" and (f in drawn or f.rsplit(".", 1)[0] in drawn) or what.startswith("kept: ") and len(what) > 10
        if n > 1 and alive[f] and not ok:
            bad.append("graphics-text.tsv:%d\t%s\t%s\t%s" % (n, f, jp, what or "missing"))
    return "\n".join(bad + ["%d live rows not redrawn" % len(bad)]) if bad else None


def info(stem):
    b = Bank(Store(), stem)
    print("%s %d bpp, %d tiles, objects in steps of %d tiles%s" % (b.t.names, b.t.bpp, b.t.n, b.unit, ", 2D" if b.t.two_d else ""))
    for cells in distinct(b):
        cell = b.cells[cells[0]]
        if cell:
            print("cell %s box %dx%d: %s" % (",".join(map(str, cells)), *b.box(cell)[2:], " ".join(
                "%d:%d,%d,%dx%d/p%d/t%d%s" % (k, o.x - b.box(cell)[0], o.y - b.box(cell)[1], o.w, o.h, o.pal, o.idx, "f" * (o.fx or o.fy))
                for k, o in enumerate(cell))))


if __name__ == "__main__":
    cmd, args = (sys.argv + [""])[1], sys.argv[2:]
    if cmd == "info":
        info(args[0])
    elif cmd == "show":
        show(*args)
    elif cmd == "style":
        box = rect(args[2]) if len(args) > 2 else None
        if args[0].upper().endswith(".NSCR"):
            s = Screen(Store(), args[0])
            px = {(i, j): s.get(i, j) for j in range(s.h) for i in range(s.w)}
        else:
            px = Bank(Store(), args[0]).pixels(int(args[1]))
        s = style_of(px, box)
        print("pal %d fill %s rings %s" % (s.pal, s.fill, s.rings))
        x, y, w, h = box or (0, 0, 9999, 9999)
        print(Counter(v for (i, j), v in px.items() if x <= i < x + w and y <= j < y + h).most_common(16))
    elif cmd == "check":
        done, store = [], Store()
        for name in sorted({r[2] for r in rows() if not args or r[0] == args[0]}):
            draw(store, name, done)
        for r, used in done:
            print("%s:%d\t%s\t%s\t%s\t%s" % (r[0], r[1], r[2], r[3], r[4], used))
        print("%d rows" % len(done))
        if not args:
            sys.exit(missing())
    else:
        sys.exit(__doc__)
