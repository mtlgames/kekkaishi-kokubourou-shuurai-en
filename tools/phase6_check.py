"""Phase 6 done-when, side by side: every line translated (batches.py check, lint), every chapter with a passed story review
(qa_gate.py), every live row of the graphics survey redrawn or kept for a reason (gfx.py check). Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
from skill import SCRIPTS  # noqa: E402

STORY = "work/qa/story/"
runs = [(c, subprocess.Popen([sys.executable, "-X", "utf8", *c], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace"))
        for c in (["tools/batches.py", "check"], ["tools/batches.py", "lint"], ["tools/gfx.py", "check"],
                  [str(Path(SCRIPTS) / "qa_gate.py"), "check", STORY + "manifest.tsv", STORY + "verdicts"])]
bad = False
for cmd, run in runs:
    out = run.communicate()[0].strip().splitlines()
    bad = bad or run.returncode != 0
    print(" ".join([Path(cmd[0]).name, *cmd[1:2]]), "FAILED" if run.returncode else "ok")
    print("\n".join("  " + s for s in (out[-25:] if run.returncode else out[-1:])))
sys.exit(bad)
