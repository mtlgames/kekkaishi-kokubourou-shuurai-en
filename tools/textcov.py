"""Text coverage: every string of the English build was shown by the game. Exit 1 if one wasn't and docs/text_unshown.tsv has no reason.

usage: textcov.py [--run]      --run: first show the credits and the mini-game help with tools/lua/textlog.lua (about 5 minutes)

Messages count when the viewer (work/qa/view, tools/debug/view.py) showed exactly the bytes the build has now; credits and help when
the game's text_task got them (work/qa/cover). Writes build/strings.tsv and work/qa/textcov/log.txt for the skill's textcover.py.
Also provides convert(in_dir, out_dir) for humanqa.py --text-convert (maps MSG/TASK hex lines from tools/lua/msglog.lua)."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import build  # noqa: E402
import view  # noqa: E402
from skill import SCRIPTS  # noqa: E402

QA = ROOT / "work" / "qa"
PY = [sys.executable, "-X", "utf8"]
TASKS = {"credits": ("epilogue", 15500), **{"help%d" % i: ("minigame%d" % i, 3000) for i in range(1, 5)}}


def run():
    jobs = []
    for name, (scene, frames) in TASKS.items():
        d = QA / "cover" / name
        d.mkdir(parents=True, exist_ok=True)
        with open(QA / "cover" / (name + ".txt"), "wb") as log:
            jobs.append(subprocess.Popen(PY + [str(Path(SCRIPTS) / "emu.py"), str(build.OUT), "--out", str(d), "--script", "tools/debug/warp.lua",
                                               "--script", "tools/lua/textlog.lua", "--debugger", "--var", "SCENE='%s'" % scene, "--var", "STAY=1",
                                               "--frames", str(frames), "--shot-every", "100", "--timeout", "1800"], cwd=ROOT, stdout=log, stderr=log))
    return any([j.wait() for j in jobs])


def main():
    if "--run" in sys.argv and run():
        sys.exit("an emulator run failed: work/qa/cover/*.txt")
    want = {i: s for i, _, s in view.messages(build.OUT.read_bytes())}
    shown = set()
    for f in (QA / "view").glob("*/log.txt"):
        texts = dict(s.split("\t") for s in (f.parent.parent / (f.parent.name + ".tsv")).read_text(encoding="ascii").splitlines())
        for s in f.read_text(encoding="utf-8").splitlines():
            w = s.split()
            if w and w[0] == "TEXT" and w[1] in want and bytes.fromhex(texts.get(w[1], "")) == want[w[1]]:
                shown.add(w[1])
    tasks = set()
    for f in (QA / "cover").glob("*/log.txt"):
        for s in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if s.startswith("TASK "):
                tasks.add(bytes.fromhex(s.split()[1]).decode("cp932", "replace").strip())
    for name in ("credits", "arm9", "banner"):
        for e in json.loads((ROOT / "script" / (name + ".json")).read_text(encoding="utf-8"))["entries"]:
            want[e["id"]] = None
            if e["en"].replace("[n]", "\n").strip() in tasks:
                shown.add(e["id"])
    num = {i: k + 1 for k, i in enumerate(want)}
    (ROOT / "build" / "strings.tsv").write_text("".join("%s\t%x\n" % (i, k) for i, k in num.items()), encoding="utf-8")
    log = QA / "textcov" / "log.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("".join("TEXT %x\n" % num[i] for i in sorted(shown, key=num.get)), encoding="ascii")
    return subprocess.call(PY + [str(Path(SCRIPTS) / "textcover.py"), str(log.parent), "build/strings.tsv", "--waive", "docs/text_unshown.tsv"], cwd=ROOT)


def _load_index():
    """Map English message text (and $d regexes) to build/strings.tsv hex keys."""
    strings = ROOT / "build" / "strings.tsv"
    if not strings.exists():
        return {}, {}, []
    key_of = {}
    for line in strings.read_text(encoding="utf-8-sig").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0]:
            key_of[parts[0]] = parts[1].strip()
    exact, stripped, pats = {}, {}, []
    for f in sorted((ROOT / "script").glob("*.json")):
        for e in json.loads(f.read_text(encoding="utf-8")).get("entries", ()):
            key = key_of.get(e["id"])
            en = e.get("en", "")
            if not key or not en:
                continue
            text = en.replace("[n]", "\n")
            exact.setdefault(text, []).append(key)
            stripped.setdefault(text.strip(), []).append(key)
            if "$d" in text:
                rx = re.compile("^" + re.escape(text).replace(r"\$d", r"\d+") + "$")
                pats.append((rx, key))
    return exact, stripped, pats


def convert(in_dir, out_dir):
    """Map MSG/TASK hex lines in log.txt files under in_dir to TEXT <key> lines under out_dir."""
    in_dir, out_dir = Path(in_dir), Path(out_dir)
    exact, stripped, pats = _load_index()
    for log in sorted(in_dir.rglob("log.txt")):
        keys, seen = [], set()
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split(None, 1)
            if len(parts) != 2 or parts[0] not in ("MSG", "TASK"):
                continue
            try:
                text = bytes.fromhex(parts[1].strip()).decode("cp932", "replace")
            except ValueError:
                continue
            hits = exact.get(text) or stripped.get(text.strip())
            if not hits:
                hits = [k for rx, k in pats if rx.match(text)]
            for k in hits:
                if k not in seen:
                    seen.add(k)
                    keys.append(k)
        rel = log.parent.relative_to(in_dir)
        dst = (out_dir / rel) if str(rel) != "." else out_dir
        dst.mkdir(parents=True, exist_ok=True)
        (dst / "log.txt").write_text("".join("TEXT %s\n" % k for k in keys), encoding="ascii")


if __name__ == "__main__":
    sys.exit(main())
