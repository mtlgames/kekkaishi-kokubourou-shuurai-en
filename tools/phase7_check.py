"""Phase 7 done-when: the build, the one-command check (tests, romdiff.py ranges, text lint), the width gate and the phase 6 gates (reviews,
graphics survey) pass, and docs/polish.md is ticked. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
open_items = [s for s in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines() if s.lstrip().startswith("- [ ]")]
runs = [(c, subprocess.Popen([sys.executable, "-X", "utf8", *c], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace"))
        for c in (["build.py"], ["tools/check.py"], ["tools/phase5_check.py", "--gate"], ["tools/phase6_check.py"])]
bad = bool(open_items)
print("polish.md: %d open" % len(open_items))
for cmd, run in runs:
    out = run.communicate()[0].strip()
    bad = bad or run.returncode != 0
    print(" ".join(cmd), "FAILED\n" + out if run.returncode else "ok")
sys.exit(bad)
