"""One-command check (the pre-commit hook runs it), side by side: every test file under tests/, and the text checks of batches.py.
Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPLIT = {"test_insert.py": "marker", "test_redraw.py": "only_named"}  # the slow files: each half beside the other
jobs = [(["tools/batches.py", c], "batches.py " + c) for c in ("check", "lint")]
for p in sorted((ROOT / "tests").glob("test_*.py")):
    half = SPLIT.get(p.name)
    jobs += [(["-m", "pytest", "-q", "-p", "no:cacheprovider", *pick, str(p)], p.name)
             for pick in ([["-k", half], ["-k", "not " + half]] if half else [[]])]
runs = [(name, subprocess.Popen([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")) for cmd, name in jobs]
bad = False
for name, run in runs:
    out = run.communicate()[0].strip()
    bad = bad or run.returncode != 0
    print(name, out if run.returncode else out.splitlines()[-1])
sys.exit(bad)
