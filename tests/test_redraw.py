"""The English build writes only where it may (romdiff.py), and its redrawn graphics change what gfx/*.tsv names and nothing else: no
other file, sprite or screen block looks different (skipped without the dump). Text and fonts: test_insert.py."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import font  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import romdiff  # noqa: E402
import script  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")


@pytest.fixture(scope="module")
def images():
    orig = build.ROM.read_bytes()
    return orig, build.build_bytes(orig)


@pytest.fixture(scope="module")
def stores(images):
    old, new = map(build.load, images)
    names = [(old.filenames.filenameOf(i) or "").removeprefix("file/") for i in range(len(old.files))]
    changed = {n for n, a, b in zip(names, old.files, new.files, strict=True) if a != b and "file/" + n != font.FILE and n[:4] != "seq/"}
    return gfx.Store(old), gfx.Store(new), changed, sorted(names)


def test_writes_stay_in_range(images):
    """Everything before the files (header, ARM9, ARM7, overlays, name and file tables, banner); the files move, so they are compared one
    by one here and in test_insert.py."""
    orig, new = images
    code, fat, size, overlays, banner = (struct.unpack_from("<I", orig, at)[0] for at in (0x20, 0x48, 0x4C, 0x54, 0x68))
    overlays //= 32
    first = min(struct.unpack_from("<I", orig, at)[0] for at in range(fat + 8 * overlays, fat + size, 8))
    assert banner + 0x840 <= first
    pointers = [(p, p + 4) for p in (*script.HELP, *script.LOBBY, *(at for at, _, _ in insert.PATCHES))]
    may = [range(lo - script.RAM + code, hi - script.RAM + code) for lo, hi in (insert.HELP_POOL, insert.LOBBY_POOL, *pointers)]
    may += [range(0x80, 0x84), range(0xBE, 0xC0),  # used size, and the bytes ndsrom.py sets to keep the header CRC
            range(fat + 8 * overlays, fat + size), range(banner + 2, banner + 4), range(banner + 0x240, banner + 0x840)]
    errs = romdiff.check(orig[:first], new[:first], may, [])
    assert not errs[0], errs


def tile_files(store, name):
    if name.endswith(".NSCR"):
        return {name.rsplit("/", 1)[0] + "/" + store.best(name, ["NCGR", "NCBR"]).name}
    return set(gfx.Tiles(store, name[:-5]).names)


def shape(o):
    return o.idx, o.w, o.h


def look(bank, ci):
    """What a cell shows, without building the picture: every object with its tiles' pixels."""
    t, px = bank.t, bank.t.px[0]
    runs = [[t.at(t.files[0], o.idx, o.w, o.h, x, y) for y in range(o.h) for x in range(0, o.w, 8)] for o in bank.cells[ci]]
    return [(o.x, o.y, o.w, o.h, o.fx, o.fy, o.pal, b"".join(px[k:k + 8] for k in ks)) for o, ks in zip(bank.cells[ci], runs)]


def picture(bank, ci):
    if not bank.cells[ci]:
        return {}
    x0, y0, _, _ = bank.box(bank.cells[ci])
    return {(x + x0, y + y0): v for (x, y), v in bank.pixels(ci).items()}


def cell_damage(old, new, ci, named):
    """Pixels of cell ci that differ where neither an old nor a new object of it also belongs to a cell some row names."""
    if ci in named or look(old, ci) == look(new, ci):
        return 0
    mine = [o for b in (old, new) for o in b.cells[ci] if shape(o) in {shape(q) for c in named for q in b.cells[c]}]
    a, b = picture(old, ci), picture(new, ci)
    return sum(a.get(p) != b.get(p) and not any(o.local(*p) for o in mine) for p in a.keys() | b.keys())


def screen_damage(a, b, boxes):
    """Pixels of a screen that differ outside the boxes [(x, y, w, h)]."""
    n = 0
    for (tx, ty), e in a.map.items():
        p, q = a.block((tx, ty)), b.block((tx, ty))
        if p != q or e >> 12 != b.map[tx, ty] >> 12:
            n += sum((p[j][i] != q[j][i] or e >> 12 != b.map[tx, ty] >> 12)
                     and not any(x <= tx * 8 + i < x + w and y <= ty * 8 + j < y + h for x, y, w, h in boxes)
                     for j in range(8) for i in range(8))
    return n


def test_only_named_graphics_change(stores):
    old, new, changed, names = stores
    cells, screens = {}, {}
    for r in gfx.rows():
        if r[2].endswith(".NSCR"):
            screens.setdefault(r[2], []).append(gfx.options(r[5]))
        else:
            cells.setdefault(r[2] + ".NCER", set()).add(int(r[3]))
    tiles = {t for n in [*cells, *screens] for t in tile_files(old, n)}
    tiles |= {n.rsplit("/", 1)[0] + "/" + o["ncgr"] for n, os in screens.items() for o in os if "ncgr" in o}
    assert changed <= {*cells, *screens, *tiles}
    folders = {n.rsplit("/", 1)[0] for n in changed}
    sprites = {t for n in cells for t in tile_files(old, n)}
    bad, seen = [], 0
    for n in names:
        if n.rsplit("/", 1)[0] not in folders or not n.endswith((".NCER", ".NSCR")) or not ({n} | tile_files(old, n)) & changed:
            continue
        if n.endswith(".NSCR") and n not in screens and tile_files(old, n) <= sprites:  # paired with sprite tiles: a wrong guess by name
            continue
        seen += 1
        if n.endswith(".NCER"):
            a, b = gfx.Bank(old, n[:-5]), gfx.Bank(new, n[:-5])
            assert len(a.cells) == len(b.cells), n
            bad += [(n, ci, k) for ci in range(len(a.cells)) if (k := cell_damage(a, b, ci, cells.get(n, set())))]
        else:
            opts = screens.get(n, [])
            if not any("art" in o for o in opts):  # a picture as big as the screen: any pixel may change
                a, b = (gfx.Screen(s, n, opts[0].get("ncgr") if opts else None) for s in (old, new))
                k = screen_damage(a, b, [gfx.rect(o["box"]) for o in opts])
                bad += [(n, "screen", k)] if k else []
    assert seen >= len({*cells, *screens}) and not bad, "\n".join(map(str, bad))
