"""Which files of docs/re/graphics-text.tsv the game can load. The code and the scripts name every graphics file in full, cell banks
without their extension (`ui/ui_mmenu/ui10_obj_dn`), so a file no string names is a leftover. Needs tools/unpack.py.

usage: live_gfx.py   -> one line per file: live|dead, rows, name"""
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SURVEY = ROOT / "docs" / "re" / "graphics-text.tsv"


def named():
    """Every printable string of the ARM9, the overlays and the scripts, lower case."""
    files = [*(ROOT / "work/bin").glob("*.bin"), *(ROOT / "work/files/file/seq").glob("*.seq")]
    return {m.decode().lower().lstrip("/") for p in files for m in re.findall(rb"[\x21-\x7e]{6,}", p.read_bytes())}


def survey():
    """{file: rows}"""
    return Counter(s.split("\t")[0] for s in SURVEY.read_text(encoding="utf-8").splitlines()[1:])


def live():
    names = named()
    return {f: any(n == f.lower() or n == f.lower().rsplit(".", 1)[0] for n in names) for f in survey()}


if __name__ == "__main__":
    state, rows = live(), survey()
    assert state["ui/ui_mmenu/ui10_obj_dn.NCER"] and not state["obj/title/sita_obj.NCER"]
    for f, ok in sorted(state.items(), key=lambda t: (t[1], t[0])):
        print("live" if ok else "dead", rows[f], f, sep="\t")
    print("live rows %d, dead rows %d" % (sum(rows[f] for f in rows if state[f]), sum(rows[f] for f in rows if not state[f])))
