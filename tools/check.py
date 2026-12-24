"""One-command check (the pre-commit hook runs it): every test file under tests/, side by side. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPLIT = {"test_insert.py": "test_marker_build"}  # slow, and builds its own ROM: runs beside the rest of its file
jobs = []
for p in sorted((ROOT / "tests").glob("test_*.py")):
    slow = SPLIT.get(p.name)
    jobs += [(p, ["-k", slow]), (p, ["-k", "not " + slow])] if slow else [(p, [])]
runs = [(p.name, subprocess.Popen([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", *pick, str(p)], cwd=ROOT,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"))
        for p, pick in jobs]
bad = not runs
for name, run in runs:
    out = run.communicate()[0].strip()
    bad = bad or run.returncode != 0
    print(name, out if run.returncode else out.splitlines()[-1])
sys.exit(bad)
