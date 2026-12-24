"""Independent reviews through the review agent (docs/decisions.md D8), all jobs side by side. Run it in the background.

    review.py batch b001,b002,b003 b004,b005 ..   one review per argument -> work/review/<b001-b003>.md
    review.py story [NAME ..]                     every chapter without a current verdict -> work/qa/story/reports/<chapter>.md,
                                                  verdicts and Minors filed (docs/polish.md)
Each report ends with a `fixes` block (id<TAB>English); it is saved beside it as fix_<name>.tsv for `batches.py fix`."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
from skill import SCRIPTS  # noqa: E402

AGENT = "claude:claude-opus-5-6:high"
PY = [sys.executable, "-X", "utf8"]
STORY = ROOT / "work" / "qa" / "story"
TAIL = """
The Japanese lines hold `[n]` line breaks, often in the middle of a word; the English ones are broken by a tool: ignore breaks.
Limits: a `story` box holds about 150 letters, a stage `bubble` about 95. Box names are in script/*.json; suggest nothing longer.
After the Assessment add one last section, exactly in this form, with a full replacement line for every Critical and Important issue
(plain ASCII, one line each, a real tab, no `[n]` except a counter's leading ` [n]`):
```fixes
id<TAB>English
```
"""


def prompt(brief, what):
    return (ROOT / "docs" / brief).read_text(encoding="utf-8") + "\n" + what + "\n" + TAIL


def start(text, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(PY + [str(Path(SCRIPTS) / "review_agent.py"), AGENT, "--out", str(out)], cwd=ROOT, stdin=subprocess.PIPE)
    p.stdin.write(text.encode("utf-8"))
    p.stdin.close()
    return p


def fixes(report):
    found = re.search(r"```fixes\n(.*?)```", report.read_text(encoding="utf-8"), re.S)
    rows = [s for s in (found[1] if found else "").splitlines() if "\t" in s and not s.startswith("id\t")]
    (report.parent / ("fix_%s.tsv" % report.stem)).write_text("".join(s + "\n" for s in rows), encoding="utf-8", newline="\n")
    print("%s: %d fixes" % (report.relative_to(ROOT), len(rows)))


def batch(groups):
    jobs = []
    for g in groups:
        names = g.split(",")
        name = names[0] + "-" + names[-1]
        pairs = "work/review/%s.txt" % name
        subprocess.check_call(PY + ["tools/batches.py", "pairs", *names, "--out", pairs], cwd=ROOT)
        out = ROOT / "work" / "review" / (name + ".md")
        jobs.append((out, start(prompt("reviewer-brief.md", "Pairs file for this review: %s" % pairs), out)))
    bad = [out.name for out, p in jobs if p.wait()]
    for out, _ in jobs:
        if out.exists():
            fixes(out)
    return bad


def story(names):
    gate = PY + [str(Path(SCRIPTS) / "qa_gate.py")]
    subprocess.check_call(PY + ["tools/batches.py", "chapters"], cwd=ROOT)
    subprocess.check_call(gate + ["init", str(STORY / "manifest.tsv"), str(STORY / "chapters"), "--glob", "*.txt"], cwd=ROOT)
    todo = subprocess.run(gate + ["todo", str(STORY / "manifest.tsv"), str(STORY / "verdicts"), "--size", "1"], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8").stdout
    chapters = [p for p in sorted((STORY / "chapters").glob("*.txt")) if p.stem in todo and (not names or p.stem in names)]
    jobs = []
    for p in chapters:
        out = STORY / "reports" / (p.stem + ".md")
        jobs.append((p, out, start(prompt("story-reviewer-brief.md", "Chapter file: %s" % p.relative_to(ROOT).as_posix()), out)))
    bad = []
    for p, out, job in jobs:
        if job.wait():
            bad.append(p.stem)
            continue
        fixes(out)
        subprocess.call(gate + ["verdict", str(out), str(STORY / "verdicts" / (p.stem + ".tsv")), "--polish", "docs/polish.md"], cwd=ROOT)
    return bad


if __name__ == "__main__":
    if sys.argv[1:2] not in (["batch"], ["story"]):
        sys.exit(__doc__)
    failed = (batch if sys.argv[1] == "batch" else story)(sys.argv[2:])
    print("failed: %s" % failed if failed else "all reviews done")
    sys.exit(bool(failed))
