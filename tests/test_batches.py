"""The parts of tools/batches.py written for this game: line breaking, box limits, chapter ranges."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import batches  # noqa: E402
import font  # noqa: E402

BUBBLE = {"id": "x:1", "jp": "あ", "box": "bubble"}


def test_wrap_fits_and_is_even():
    en = "Do it right, and you'll knock it back and hurt him!"
    out = batches.wrap(en, BUBBLE)
    lines = out.split("[n]")
    assert " ".join(lines) == en
    assert all(font.width(s) - 1 <= 90 for s in lines)
    assert len(lines[-1]) > 6
    assert batches.width_problems(BUBBLE, out) == []


def test_wrap_keeps_counter_blank_line_and_counts_the_number():
    assert batches.wrap(" [n]$d left!", BUBBLE) == " [n]$d left!"
    assert batches.lines(" [n]$d left!") == [" ", "000 left!"]


def test_too_long_is_reported():
    assert batches.width_problems(BUBBLE, batches.wrap("word " * 60 + "end", BUBBLE))
    assert batches.width_problems(BUBBLE, batches.wrap("Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaah!", BUBBLE))


def test_soft_drops_only_wrap_breaks():
    batches.index = lambda: {"x:1": BUBBLE, "x:2": {**BUBBLE, "box": "help"}}
    assert batches.soft([("x:1", "one[n]two"), ("x:1", " [n]$d left"), ("x:2", "a[n]b")]) == [
        ("x:1", "one two"), ("x:1", " [n]$d left"), ("x:2", "a[n]b")]


def test_every_entry_is_in_one_chapter():
    ids = [e["id"] for _, es in batches.story(ROOT / "docs/synopsis.md") for e in es]
    assert len(ids) == len(set(ids)) == sum(len(es) for _, _, es in batches.docs())
