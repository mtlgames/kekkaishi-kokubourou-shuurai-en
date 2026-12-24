"""String viewer: show any message of a build in the game's own box, from a cold boot (tools/debug/view.lua).

  view.py ROM --list                      every distinct message: id, box kind, text
  view.py ROM --out DIR --ids ID[,ID..]   show these
  view.py ROM --out DIR --text TEXT       any text as written in script/ ([n] = line break), in every box or in --kind's
  view.py ROM --out DIR [--kind event|stage|right] [--block 60] [--jobs 3]    show all, one emulator run per block

Kinds: event = the story box (event.seq and the story talks inside stages), stage = the left bubble, right = the right bubble.

An id is `<script>:<hex offset of the operand that points at the string>`: code never moves, so ids are the same in every build.
Equal texts are shown once per kind, under their first id. Output: DIR/<kind><block>/sNNNN.png in list order, log.txt with
"TEXT <id> <frame>". A block whose strings haven't changed is skipped. Exit 1 when a string wasn't shown."""
import argparse
import hashlib
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import font  # noqa: E402
import insert  # noqa: E402
import script  # noqa: E402
import seq  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

KINDS = {"event": ("event_s1", ()), "stage": ("stage_p0_s1", ()), "right": ("stage_p0_s1", ("--var", "SPEAKER=4"))}
HERE = Path(__file__).resolve().parent


def messages(rom_bytes):
    """[(id, kind, bytes)] of every distinct message (`c.3`) of every script, in the box and on the side it has in game."""
    rom, out = build.load(rom_bytes), {}
    side = {}
    for k in range(79):  # the face table (docs/re/text.md): side 3 speaks in the left bubble, 1 and 2 in the right one
        s, person = struct.unpack_from("<II", rom.arm9, 0xC6B68 + 28 * k)
        side[person] = "stage" if s == 3 else "right"
    for i, d in enumerate(rom.files):
        name = rom.filenames.filenameOf(i) or ""
        stem = name.split("/")[-1][:-4]
        if name.startswith("file/seq/") and d and (stem == "event" or stem.startswith("talk_n_")):
            for place, speaker, box, s in script.talks(stem, seq.load(bytes(d))):
                out.setdefault(("event" if box == "story" else side[speaker], s), "%s:%x" % (stem, place))
    return [(i, kind, s) for (kind, s), i in out.items() if s]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--ids")
    ap.add_argument("--text", action="append")
    ap.add_argument("--kind", choices=KINDS)
    ap.add_argument("--block", type=int, default=60)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    msgs = [m for m in messages(a.rom.read_bytes()) if a.kind in (None, m[1])]
    if a.text:
        msgs = [("text%d" % n, k, insert.message(t)) for n, t in enumerate(a.text) for k in KINDS if a.kind in (None, k)]
    if a.ids:
        want = a.ids.split(",")
        msgs = [m for m in msgs if m[0] in want]
        if len(msgs) != len(want):
            sys.exit("unknown id: %s" % (set(want) - {m[0] for m in msgs}))
    if a.list:
        for i, kind, s in msgs:
            print(i, kind, s.decode("cp932").replace("\n", "\\n"), sep="\t")
        return 0
    if not a.out:
        ap.error("--out is needed")
    blocks = {}
    for kind in KINDS:
        ms = [m for m in msgs if m[1] == kind]
        for n in range(0, len(ms), a.block):
            blocks["%s%03d" % (kind, n // a.block)] = ms[n:n + a.block]
        for old in a.out.glob(kind + "[0-9][0-9][0-9]") if ms and not (a.ids or a.text) else ():  # a run of another ROM or block size had more
            if old.name not in blocks:
                shutil.rmtree(old)
    code = b"".join((HERE / f).read_bytes() for f in ("warp.lua", "view.lua"))
    if a.rom.resolve() != build.ROM:  # what else the shots depend on in a build: the letters and the text position
        code += font.SRC.read_bytes() + repr(insert.PATCHES).encode()
    for name, ms in blocks.items():
        d = a.out / name
        d.mkdir(parents=True, exist_ok=True)
        (a.out / (name + ".tsv")).write_text("".join("%s\t%s\n" % (i, s.hex()) for i, _, s in ms), encoding="ascii")

    def key(name):
        return hashlib.sha1(code + (a.out / (name + ".tsv")).read_bytes()).hexdigest()

    def run(name):
        kind = blocks[name][0][1]
        for f in (a.out / name).glob("s*.png"):  # the last run of this block may have had more messages
            f.unlink()
        frames = 4000 + sum(2 * len(s) + 300 for _, _, s in blocks[name])
        rc = pool.run_cmd([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(a.rom), "--out", str(a.out / name),
                           "--script", str(HERE / "warp.lua"), "--script", str(HERE / "view.lua"), "--frames", str(frames),
                           "--var", "SCENE='%s'" % KINDS[kind][0], "--var", "STAY=1", "--var", "GOD=1", *KINDS[kind][1],
                           "--var", "LIST='%s'" % (a.out / (name + ".tsv")).resolve().as_posix()],
                          a.out / (name + ".out"), 3600)
        log = (a.out / name / "log.txt").read_text(encoding="utf-8", errors="replace") if rc == 0 else ""
        if "VIEW DONE" not in log:
            return rc or 1
        (a.out / (name + ".key")).write_text(key(name))
        return 0

    res = pool.run_pool(list(blocks), run, workers=a.jobs, key=key, marker=lambda n: a.out / (n + ".key"))
    bad = {n: r for n, r in res.items() if r.startswith("FAIL")}
    print("%d strings, %d blocks, %d failed %s" % (len(msgs), len(blocks), len(bad), bad or ""))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
