"""Phase 8 tour: every scene of the English build and of the original from a cold boot, side by side for the reviewers.

usage: tour.py [NAME ..] [--jobs N]     all tours, or some. Run it in the background; finished ones of the same build are skipped.

A tour is a scene of tools/debug/scenes.tsv (watched for ten seconds) or a line of tools/debug/tours.tsv: name, scene, vars, steps.
Steps are played once the scene is up; the end of each waiting step (`120 -`) is shot. Vars: Lua globals (GOD=1), sav=NAME for
the save work/saves/NAME.dsv (tools/phase2_check.py makes them), patch=NAME (tools/debug/patches.tsv), cells=STEM:AT:AFTER:N,N (the
sprite showing cell AT of that bank shows cells N instead, one per step), poke=PLACE:VALUE,.. (tools/debug/poke.lua), room=LEVEL/STAGE. Per tour, in work/qa/raw/en and raw/jp:
the shots, log.txt and seen.json (what was in video memory, for tools/seen.py). Sheets: work/qa/tour/<name>_N.png and the same names
in work/qa/tour_jp, two shots each at double size; a shot that shows nothing new in either ROM is left out.
The messages of tools/debug/view.py (work/qa/view, run by phase2_check.py) become sheets of cut-out boxes, tour/talk/*.png."""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import nitro  # noqa: E402
import seen  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

QA = ROOT / "work" / "qa"
DEBUG = ROOT / "tools" / "debug"
WATCH = "60 -;120 -;150 -;150 -;120 -"
SIDES = {"en": (build.OUT, QA / "tour"), "jp": (build.ROM, QA / "tour_jp")}


def table(name):
    return [s.split("\t") for s in (DEBUG / name).read_text(encoding="utf-8").splitlines() if s and not s.startswith("#")]


def tours():
    out = {r[0]: (r[0], WATCH, "") for r in table("scenes.tsv")}
    for name, scene, extra, steps in table("tours.tsv"):
        out[name] = scene, steps, extra.strip("-")
    return out


def frames(steps):
    return sum(int(s.split()[0]) + 2 for s in steps.split(";"))


def words_of(text):
    """`6.11 7 0x150615;w60;self` -> the words of the script commands."""
    out = []
    for c in text.split(";"):
        if c == "self":  # wait a frame, jump back to the wait
            out += [1, 1, 2, 0, 0xFFFFFFFE]
        elif c[0] == "w":
            out += [1, int(c[1:])]
        else:
            op, *args = c.split()
            out += [int(x, 16) for x in op.split(".")] + [int(a, 0) for a in args]
    return out


def patch(side, name):
    """(mode, text for tour.lua) of a row of patches.tsv: the script's first words, then what goes where."""
    _, seq, mode, offset, text = next(r for r in table("patches.tsv") if r[0] == name)
    rom = build.load(SIDES[side][0].read_bytes())
    head = struct.unpack_from("<8I", rom.files[rom.filenames.idOf("file/seq/%s.seq" % seq)], 0x10)
    return mode, "\n".join(" ".join("%x" % w for w in ws) for ws in (head, [int(offset, 16), *words_of(text)])) + "\n"


def cells(side, text):
    """cells=STEM:AT:AFTER:N,N..  the sprite that shows cell AT of the bank shows cells N one after another, from shot AFTER on."""
    stem, at, after, show = text.split(":")
    rom = build.load(SIDES[side][0].read_bytes())
    d = rom.files[rom.filenames.idOf("file/%s.NCER" % stem)]
    b = nitro.blocks(d)["CEBK"]
    n, attr, off = struct.unpack_from("<HHI", b, 0)
    size = 16 if attr & 1 else 8
    sig = [v for k in range(0, min(n, 12) * size, 4) if k % size != 4 for v in (k, struct.unpack_from("<I", b, off + k)[0])]
    return "CELLS={sig={%s},size=%d,at=%s,after=%s,show={%s}}" % (",".join(map(str, sig)), size, at, after, show)


def play(side, name, spec):
    scene, steps, extra = spec
    d = QA / "raw" / side / name
    d.mkdir(parents=True, exist_ok=True)
    for f in [*d.glob("*.png"), *d.glob("*.bin"), *d.glob("seen.json")]:
        f.unlink()
    var = []
    for e in ["SCENE='%s'" % scene, "STAY=1", "STEPS='%s'" % steps, *extra.split(), *(["DUMP=0"] if side == "jp" else [])]:
        if e.startswith("sav="):
            var += ["--sav", "work/saves/%s.dsv" % e[4:]]
        elif e.startswith("patch="):
            mode, words = patch(side, e[6:])
            (d / "patch.txt").write_text(words, encoding="ascii")
            var += ["--var", "PMODE=0x" + mode, "--var", "PATCH='%s'" % (d / "patch.txt").as_posix()]
        elif e.startswith("cells="):
            var += ["--var", cells(side, e[6:])]
        elif e.startswith(("room=", "poke=")):
            if e[0] == "r":  # 0x2032A14 answers which room a chapter starts in: `mov r0, #level << 16; orr r0, #stage; bx lr`
                level, stage = map(int, e[5:].split("/"))
                e = "poke=2032a14:%d,2032a18:%d,2032a1c:%d" % (0xE3A00800 + level, 0xE3800000 + stage, 0xE12FFF1E)
            var += ["--script", str(DEBUG / "poke.lua"), "--var", "POKE='%s'" % e[5:]]
        else:
            var += ["--var", e]
    n = 9000 + frames(steps)
    rc = pool.run_cmd([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(SIDES[side][0]), "--out", str(d), "--script",
                       str(DEBUG / "warp.lua"), "--script", str(DEBUG / "tour.lua"), *var, "--frames", str(n)], d / "run.txt", 1800)
    if rc == 0 and "TOUR DONE" not in (d / "log.txt").read_text(encoding="utf-8", errors="replace"):
        rc = 1
    dumps = sorted({f.name.split(".")[0] for f in d.glob("d*.bin")})
    if rc == 0 and side == "en":
        (d / "seen.json").write_text(json.dumps([seen.dump(d / p) for p in dumps]), encoding="ascii")
    for f in d.glob("*.bin"):
        f.unlink()
    return rc


def sheets(name):
    shots = {side: [Image.open(p).convert("RGB") for p in sorted((QA / "raw" / side / name).glob("s*.png"))] for side in SIDES}
    keep = []
    for k in range(min(map(len, shots.values()))):
        now = [np.asarray(shots[s][k], np.int16) for s in SIDES]
        if not any(all((abs(a - b) > 24).any(2).mean() < 0.004 for a, b in zip(now, old)) for old in keep):
            keep.append(now)
    for i, side in enumerate(SIDES):
        out = SIDES[side][1]
        out.mkdir(parents=True, exist_ok=True)
        for f in out.glob(name + "_[0-9]*.png"):
            if f.stem[len(name) + 1:].isdigit() and int(f.stem[len(name) + 1:]) > 0:
                f.unlink()
        for n in range(0, len(keep), 2):
            page = Image.new("RGB", (1032, 768), (255, 0, 255))
            for c, now in enumerate(keep[n:n + 2]):
                page.paste(Image.fromarray(now[i].astype(np.uint8)).resize((512, 768), 0), (c * 520, 0))
            page.save(out / ("%s_%02d.png" % (name, n // 2 + 1)))
    return len(keep)


def talk():
    """Sheets of the message boxes: the story box, the left and the right bubble."""
    out, n = SIDES["en"][1] / "talk", 0
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.png"):
        f.unlink()
    for kind, (x, y, w, h), cols, rows in (("event", (0, 104, 256, 88), 2, 8), ("stage", (0, 0, 132, 112), 4, 6), ("right", (124, 0, 132, 112), 4, 6)):
        shots = sorted((QA / "view").glob(kind + "[0-9][0-9][0-9]/s*.png"))
        n += len(shots)
        for p in range(0, len(shots), cols * rows):
            page = Image.new("RGB", (cols * (2 * w + 6), rows * (2 * h + 6)), (255, 0, 255))
            for k, f in enumerate(shots[p:p + cols * rows]):
                im = Image.open(f).convert("RGB").crop((x, y, x + w, y + h)).resize((2 * w, 2 * h), 0)
                page.paste(im, (k % cols * (2 * w + 6), k // cols * (2 * h + 6)))
            page.save(out / ("%s_%02d.png" % (kind, p // (cols * rows) + 1)))
    return n


def keys(specs):
    """job `side:name` -> the hash its `done` file holds once it was played on the ROM as it is now."""
    code = b"".join((DEBUG / f).read_bytes() for f in ("warp.lua", "tour.lua"))
    roms = {s: hashlib.sha1(rom.read_bytes()).hexdigest() for s, (rom, _) in SIDES.items()}

    def key(job):
        side, name = job.split(":")
        return hashlib.sha1(code + roms[side].encode() + repr(specs[name]).encode()).hexdigest()
    return key


def main():
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    specs = tours()
    names = a.names or list(specs)
    if set(names) - set(specs):
        ap.error("unknown: %s" % sorted(set(names) - set(specs)))
    res = pool.run_pool([s + ":" + n for n in names for s in SIDES], lambda j: play(*j.split(":"), specs[j.split(":")[1]]), workers=a.jobs,
                        key=keys(specs), marker=lambda j: QA / "raw" / j.split(":")[0] / j.split(":")[1] / "done", cost=lambda j: frames(specs[j.split(":")[1]][1]))
    bad = {n: r for n, r in res.items() if r.startswith("FAIL")}
    shots = sum(sheets(n) for n in names if not {"en:" + n, "jp:" + n} & set(bad))
    print("%d tours, %d shots, %d messages, failed: %s" % (len(names), shots, 0 if a.names else talk(), bad or "none"))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
