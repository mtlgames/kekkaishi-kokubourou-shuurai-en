"""Draws the pictures gfx.py can't make from a row: door signs, an orange box, floor plaques and the small logo of the end credits, into gfx/art/
(grey = colour index, opaque = changed). Run it again after changing something here; the build only reads the pictures.

usage: gfx_signs.py"""
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import gfx  # noqa: E402
import nitro  # noqa: E402


class Page:
    def __init__(self, name):
        self.store, self.name = gfx.Store(), name
        self.s = gfx.Screen(self.store, name)
        folder = name.rsplit("/", 1)[0] + "/"
        self.pal = nitro.palette(self.store[folder + self.store.best(self.s.tile_name, ["NCLR"]).name])
        self.new = {}

    def get(self, x, y):
        return self.new.get((x, y), self.s.get(x, y)[1])

    def near(self, rgb, among=None):
        return min(among or range(1, len(self.pal)), key=lambda k: sum((a - b) ** 2 for a, b in zip(self.pal[k], rgb)))

    def save(self, out):
        im = Image.new("LA", (self.s.w, self.s.h))
        for (x, y), v in self.new.items():
            if v != self.s.get(x, y)[1]:
                im.putpixel((x, y), (v, 255))
        im.save(gfx.SPECS / "art" / out, optimize=True)


def sign(page, text, x, y, w, h, clean, face="narrow"):
    """Wall lettering in x, y, w, h: covered with the 8 px wide piece of wall at `clean`, then English with the old light and shadow."""
    old = Counter(page.get(i, j) for i in range(x, x + w) for j in range(y, y + h))
    light = lambda k: sum(page.pal[k])  # noqa: E731
    ink = max((k for k, n in old.items() if light(k) > 480 and n > 8), key=lambda k: old[k])
    dark = min((k for k, n in old.items() if n > 4), key=light)
    for i in range(x, x + w):
        for j in range(y, y + h):
            page.new[i, j] = page.s.get(clean + (i - clean) % 8, j)[1]
    letters, width, cap = gfx.mask(text, face, 11)
    left, top = x + (w - width) // 2, y + (h - cap) // 2
    page.new.update({(i + left + 1, j + top + 1): dark for i, j in letters})
    page.new.update({(i + left, j + top): ink for i, j in letters})


def crate(page, text, x, y, w, h):
    """Brush lettering on the front x, y, w, h of an orange box: old ink takes the cardboard beside it, then black English letters."""
    box = {(i, j) for i in range(x, x + w) for j in range(y, y + h)}

    def paper(p):
        r, g, b = page.pal[page.s.get(*p)[1]]
        return r > g + 30 and r > 2 * b

    ink = {p for p in gfx.grow({p for p in box if not paper(p)}) if p in box}
    for i, j in sorted(ink):
        page.new[i, j] = next(page.s.get(i + d * k, j)[1] for d in range(1, w) for k in (-1, 1)
                              if (i + d * k, j) in box and (i + d * k, j) not in ink)
    letters, width, cap = gfx.mask(text, "narrow", 12)
    left, top = x + (w - width) // 2, y + (h - cap) // 2
    halo, black = page.near((150, 135, 95)), page.near((0, 0, 0))  # the old strokes have a light edge too
    page.new.update({(i + left, j + top): halo for i, j in gfx.grow(letters)})
    page.new.update({(i + left, j + top): black for i, j in letters})


def plaque(page, digit, x, y):
    """Floor plaque in the 48x40 block at x, y: kanji pixels take the board's colour beside them, then a digit in the old gradient."""
    box = [(i, j) for j in range(y + 8, y + 40) for i in range(x, x + 48)]
    board = {k for k in range(256) if k < len(page.pal) and sum(page.pal[k]) < 330 and max(page.pal[k]) < 190}
    inside = {(i, j) for i, j in box if abs(i - x - 23.5) / 17 + abs(j - y - 24) / 9 <= 1}
    ink = {p for p in inside if page.get(*p) not in board}
    fill = [v for v, _ in Counter(page.get(*p) for p in ink).most_common(12)]
    fill.sort(key=lambda k: -sum(page.pal[k]))
    dark = min((page.get(*p) for p in inside - ink), key=lambda k: sum(page.pal[k]))
    for i, j in sorted(ink):
        page.new[i, j] = next((page.s.get(i + d * k, j)[1] for d in range(1, 34) for k in (-1, 1)
                               if (i + d * k, j) in inside and (i + d * k, j) not in ink), dark)
    letters, width, cap = gfx.mask(digit, "label", 16)
    left, top = x + 24 - width // 2, y + 24 - cap // 2
    page.new.update({(i + left, j + top): dark for i, j in gfx.grow(letters)})
    page.new.update({(i + left, j + top): fill[min(3, j * 4 // cap)] for i, j in letters})


def logo(page):
    """The game logo, 139x90 px, on a transparent page: letters in the old gradient, black and white outlines, subtitle on its cloud."""
    fire = [page.near(c) for c in ((222, 0, 0), (238, 60, 0), (255, 110, 0), (255, 160, 0), (255, 210, 0), (255, 246, 0), (255, 255, 0))]
    black, white = page.near((0, 0, 0)), page.near((255, 255, 255))
    solid = {(i, j) for i in range(page.s.w) for j in range(page.s.h) if page.s.get(i, j)[1]}
    for i, j in solid:
        if j < 98:
            page.new[i, j] = 0
    sub = {(i, j) for i, j in solid if 130 <= i < 224 and 98 <= j < 131}
    keep = {p for p in sub if sum(page.pal[page.s.get(*p)[1]]) > 480}
    for i, j in sorted(sub - keep):  # the strokes take the mean of the cloud around them
        for r in (2, 4, 6, 9):
            near = [page.pal[page.s.get(i + a, j + b)[1]] for a in range(-r, r + 1) for b in range(-r, r + 1) if (i + a, j + b) in keep]
            if len(near) > 5:
                page.new[i, j] = page.near(tuple(sum(c) // len(near) for c in zip(*near)))
                break
    for text, face, size, sp, mid, top, tall, fill, rings in (
            ("Kekkaishi", "brush", 30, 0, 178, 64, 1.45, fire, [black, black, white]),
            ("The Kokuboro", "label", 14, 0, 179, 105, 1, [page.near((120, 40, 16))], [white]),
            ("Invasion", "label", 14, 0, 179, 119, 1, [page.near((120, 40, 16))], [white])):
        letters, width, cap = gfx.mask(text, face, size, sp)
        letters = {(i, k) for i, j in letters for k in range(round(j * tall), round((j + 1) * tall))}
        got = gfx.Style(fill, rings).paint(letters, round(cap * tall))
        page.new.update({(i + mid - width // 2, j + top): v for (i, j), v in got.items()})


def main():
    for m in ("bg/map_n02a/02.NSCR", "bg/map_n03a/02.NSCR"):
        page = Page(m)
        sign(page, "Roof", 1544, 72, 32, 16, 1536, "pixel")  # the narrow f reads as P
        for x in (64, 656):  # the same wall piece for both, so they share tiles: there are only 1,024
            sign(page, "Staff Room", x, 648, 48, 16, 112)
        if "n03a" in m:  # the box in map_n02a is a blur
            crate(page, "Oranges", 1370, 724, 36, 20)
        page.save(m.split("/")[1] + ".png")
    for m, at in (("bg/map_n08a/03.NSCR", {"5": [(1136, 24)], "4": [(416, 216), (1328, 216)], "3": [(224, 408), (1520, 408)],
                                           "2": [(32, 600), (1712, 600)], "1": [(32, 792)]}),
                  ("bg/map_n10a/03.NSCR", {"4": [(608, 24)], "3": [(416, 216), (1328, 216)], "2": [(224, 408), (1520, 408)],
                                           "1": [(1712, 600)]})):
        page = Page(m)
        for digit, places in at.items():
            for x, y in places:
                plaque(page, digit, x, y)
        page.save(m.split("/")[1] + ".png")
    page = Page("opening_ending/end_credit/end02_chr08.NSCR")
    logo(page)
    page.save("end02_chr08.png")


if __name__ == "__main__":
    main()
