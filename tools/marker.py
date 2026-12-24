"""Marker texts: every entry says its own id and fills its box, so a playthrough shows which text is where and what doesn't fit.
`build.py --marker` puts them in build/marker.nds. Each line ends with a bar on the last pixel column the box allows."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import font  # noqa: E402
import insert  # noqa: E402
import script  # noqa: E402

BOXES = ROOT / "docs" / "boxes.tsv"
FILL = "The quick brown fox jumps over the lazy dog, then 1,234 wizards box 567 liquid jugs.".split(" ")
WORD = [font.width(" " + w) for w in FILL]


def boxes():
    """{box: (pixels per line, lines)} from docs/boxes.tsv."""
    rows = [s.split("\t") for s in BOXES.read_text(encoding="utf-8").splitlines() if s and s[0] != "#"]
    return {r[0]: (int(r[2]), int(r[5])) for r in rows}


def limits(entry, table):
    """An entry drawn in several boxes gets the smallest of each limit."""
    both = [table[b] for b in entry["box"].split()]
    return min(p for p, _ in both), min(n for _, n in both)


def bar(line, px):
    """Fill the line so that a `|` ends exactly on pixel px (its advance reaches px + 1, the last column is a gap)."""
    room = px + 1 - font.width(line)
    return line + ("," if room % 2 else "") + "|" * ((room - 3 * (room % 2)) // 2)


def fill(head, px, n):
    """`n` lines of at most px pixels starting with head."""
    words, lines, k = [head], [], 0
    while len(lines) < n:
        line = words.pop(0)
        w = font.width(line) + WORD[k % len(FILL)]
        while w <= px - 6:
            line += " " + FILL[k % len(FILL)]
            k += 1
            w += WORD[k % len(FILL)]
        words.append(FILL[k % len(FILL)])
        k += 1
        lines.append(bar(line, px))
    return "[n]".join(lines)


def torture():
    """Texts narrow enough for every box that hold all printable ASCII ([ and ] as their byte codes) and double spaces."""
    px, n = limits({"box": "bubble story"}, boxes())
    lines = [""]
    for c in [chr(c) for c in range(0x21, 0x7F)] + list("  a  double  space il1I|O0 Wmw,.;:"):
        if font.width(lines[-1] + c) - 1 > px:
            lines.append("")
        lines[-1] += c
    lines = [s.replace("[", "\0").replace("]", "[5D]").replace("\0", "[5B]") for s in lines]
    return ["[n]".join(lines[k:k + n]) for k in range(0, len(lines), n)]


def texts(entries):
    """{entry id: marker} for script.entries()."""
    table, out = boxes(), {}
    for e in (e for es in entries.values() for e in es):
        px, n = limits(e, table)
        i = e["id"]
        if e["box"] == "banner":
            out[i] = "Kekkaishi marker[n]%s[n]Bandai Namco Games" % i
        elif e["box"] == "lobby_title":
            out[i] = "Kekkaishi marker title"
        elif e["box"] == "lobby_text":
            out[i] = "%s[n]quick brown fox jumps" % i
        elif e["box"] == "credits":
            out[i] = "%s quick brown fox" % i
        elif e["box"] == "help":
            out[i] = fill(i, px, n if e["group"] in ("help1", "help3") else 2)  # the four share 1,184 bytes
        else:
            head = i + (" $d" if "$d" in e["jp"] else "")
            m = n
            while len(fill(head, px, m)) - 2 * m > insert.MAX_MESSAGE - 10:
                m -= 1
            out[i] = fill(head, px, m)
    return out


def build_texts(rom):
    return texts(script.entries(script.refs(rom)))
