"""Phase 8 done-when, no shell substitution: on the build as it is now the smoke run passes, every tour was played on it, every sheet has a
current `ok` of the visual reviewer, every redrawn label and every string was on screen, and centred text is centred. Exit 1 on any failure.
Before it: build.py, tools/tour.py, `qa_gate.py init`, the reviews (docs/status.md)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import tour  # noqa: E402
from skill import SCRIPTS  # noqa: E402

QA = ROOT / "work" / "qa"
RAW = QA / "raw" / "en"
specs = tour.tours()
key = tour.keys(specs)
old = [n for n in specs if not (RAW / n / "done").exists() or (RAW / n / "done").read_text(encoding="utf-8").strip() != key("en:" + n)]
print("%d tours not played on this build %s" % (len(old), old[:5]))
S = Path(SCRIPTS)
cmds = [[str(S / "emu.py"), str(build.OUT), "--out", str(QA / "smoke"), "--route", "tools/routes/boot.txt", "--smoke"],
        [str(S / "qa_gate.py"), "check", str(QA / "manifest.tsv"), str(QA / "verdicts")],
        ["tools/seen.py", str(RAW)], ["tools/textcov.py"]]
for shot, options, rects in tour.table("centred.tsv"):
    cmds.append([str(S / "inkbox.py"), str(RAW / shot), *rects.split(), *options.split()])
runs = [(c, subprocess.Popen([sys.executable, "-X", "utf8", *c], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")) for c in cmds]
bad = bool(old)
for cmd, run in runs:
    out = run.communicate()[0].strip()
    bad = bad or run.returncode != 0
    print(Path(cmd[0]).name, *cmd[-1:], "FAILED\n" + out if run.returncode else "ok")
sys.exit(bad)
