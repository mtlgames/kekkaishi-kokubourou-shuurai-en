"""Phase 5 check: the marker build in the emulator, then the width gate. Finished emulator parts of the same build are not repeated.
Run it as a background task: a first run takes over half an hour, most of it the viewer.

1. build/marker.nds boots, and each screen with text (stories, all stages, mini-game rules, credits) is reached with it.
2. The viewer shows all marker messages and the torture line (all ASCII, double spaces) in the game's own boxes, and every marker
   line ends on the pixel the font says, inside the box. The shots boxes.tsv names are copied from these runs.
3. gate(): boxes.py over docs/boxes.tsv (every box measured, with a shot), and every English line inside its box in pixels.
`phase5_check.py --gate` does only part 3."""
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import font  # noqa: E402
import marker  # noqa: E402
import script  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
QA = ROOT / "work" / "qa"
SCENES = ("event_", "stage_p", "minigame", "epilogue")
ORIGIN = {"event": (28, 123), "stage": (19, 24), "right": (147, 24)}  # viewer kind: where its text starts
SHOTS = {"story": "marker_view/event000/s0001.png", "bubble": "marker_view/stage000/s0001.png",  # boxes.tsv's shots
         "help": "marker_states/minigame1.png", "credits": "marker_states/epilogue.png"}


def too_big(entry, table):
    """What of an entry's English doesn't fit its boxes, or None."""
    px, n = marker.limits(entry, table)
    lines = entry["en"].split("[n]")
    wide = max(font.width(s.replace("$d", "000")) - 1 for s in lines)
    if wide > px or len(lines) > n:
        return "%s: %d px, %d lines; %s takes %d px, %d lines" % (entry["id"], wide, len(lines), entry["box"], px, n)


def gate():
    entries = [e for es in script.load().values() for e in es]
    system = {s.split("\t")[0] for s in marker.BOXES.read_text(encoding="utf-8").splitlines() if "\tsystem\t" in s}
    print("not measured, drawn by the DS menu: %s" % ", ".join(sorted(system)))
    out = ROOT / "build" / "boxes_text.tsv"
    out.parent.mkdir(exist_ok=True)
    out.write_text("".join("%s\t%s\t%s\t%s\n" % (e["id"], b, e["jp"].replace("[n]", "\\n"), e["en"].replace("[n]", "\\n"))
                           for e in entries for b in e["box"].split() if b not in system), encoding="utf-8", newline="\n")
    rc = subprocess.call(PY + [str(Path(SCRIPTS) / "boxes.py"), str(out), str(marker.BOXES), "--root", str(ROOT)], cwd=ROOT)
    table = marker.boxes()
    bad = [b for b in (too_big(e, table) for e in entries if e["en"]) if b]
    print("\n".join(bad + ["%d entries too big for their box" % len(bad)]))
    return rc or bool(bad)


def misplaced(folder):
    """Marker shots where a line doesn't end, with its bar, where the font says, with a white pixel on both sides."""
    bad, n = [], 0
    for tsv in sorted(folder.glob("*.tsv")):
        x0, y0 = ORIGIN[tsv.stem.rstrip("0123456789")]
        for k, row in enumerate(tsv.read_text(encoding="ascii").splitlines(), 1):
            name, raw = row.split("\t")
            shot = Image.open(folder / tsv.stem / ("s%04d.png" % k)).convert("L")
            for j, line in enumerate(bytes.fromhex(raw).decode("ascii").split("\n")):
                if "$d" in line:  # the viewer's number has no fixed length
                    continue
                x, y = x0 + font.width(line) - 2, y0 + 13 * j + 1  # the bar: one column, 8 rows
                dark = [[shot.getpixel((x + i, y + r)) < 128 for r in range(8)] for i in (-1, 0, 1)]
                n += 1
                if line[-1] != "|" or not all(dark[1]) or any(dark[0] + dark[2]):
                    bad.append("%s line %d: no clean bar at x %d (%s %d)" % (name, j + 1, x, tsv.stem, k))
    print("\n".join(bad[:20] + ["%d marker lines, %d don't end inside the box" % (n, len(bad))]))
    return bool(bad) or not n


def main():
    if sys.argv[1:] == ["--gate"]:
        return gate()
    subprocess.check_call(PY + ["build.py", "--marker"], cwd=ROOT)
    emu = [str(Path(SCRIPTS) / "emu.py"), str(build.MARKER)]
    if subprocess.call(PY + emu + ["--out", str(QA / "marker_smoke"), "--route", "tools/routes/boot.txt", "--smoke"], cwd=ROOT):
        return 1
    rows = [s for s in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines() if s.startswith(SCENES)]
    scenes = QA / "marker_scenes.tsv"
    scenes.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    view = PY + ["tools/debug/view.py", str(build.MARKER), "--out"]
    parts = [  # at once; emu.py queues what is over the machine's slot limit
        PY + [str(Path(SCRIPTS) / "scene_states.py"), "regen", str(scenes), "--rom", str(build.MARKER), "--warp",
              "tools/debug/warp.lua", "--out", str(QA / "marker_states"), "--frames", "9000", "--jobs", "3", "--resume"],
        view + [str(QA / "torture"), "--jobs", "1", *[a for t in marker.torture() for a in ("--text", t)]],
        view + [str(QA / "marker_view"), "--jobs", "4"]]
    if any([p.wait() for p in [subprocess.Popen(c, cwd=ROOT) for c in parts]]):
        return 1
    (QA / "shots").mkdir(exist_ok=True)
    for box, shot in SHOTS.items():
        shutil.copy(QA / shot, QA / "shots" / ("box_%s.png" % box))
    return int(misplaced(QA / "marker_view") or gate())


if __name__ == "__main__":
    sys.exit(main())
