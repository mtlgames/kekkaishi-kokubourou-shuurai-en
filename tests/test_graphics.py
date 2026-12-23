"""The graphics-text survey names real files, the renderer pairs and lays out screens right, and the recon notes exist."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import nitro  # noqa: E402

RE = ROOT / "docs" / "re"


def survey():
    lines = (RE / "graphics-text.tsv").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "file\tkind\tjapanese\tenglish\tstyle\tnotes"
    return [r.split("\t") for r in lines[1:]]


def test_recon_notes_are_written():
    for name in ("files.md", "seq.md", "text.md", "graphics.md"):
        assert (RE / name).stat().st_size > 1000, name


@pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")
def test_survey_rows_name_rom_files():
    rom = build.load(build.ROM.read_bytes())
    names = {rom.filenames.filenameOf(i) for i in range(len(rom.files))}
    rows = survey()
    assert len(rows) > 500
    for r in rows:
        assert len(r) == 6 and all(r), r
        assert "file/" + r[0] in names, r[0]


def test_wide_screen_is_read_in_blocks():
    """72x33 tiles: 32, 32 and 8 wide blocks, then a last row of blocks one tile high."""
    w, h = 72, 33
    order = [(bx + x, by + y) for by, bh in ((0, 32), (32, 1)) for bx, bw in ((0, 32), (32, 32), (64, 8))
             for y in range(bh) for x in range(bw)]
    mark = {(33, 0), (64, 5), (71, 32)}
    body = struct.pack("<HHHHI", w * 8, h * 8, 1, 0, w * h * 2) + struct.pack("<%dH" % (w * h), *(p in mark for p in order))
    d = b"RCSN" + struct.pack("<HHIHH", 0xFEFF, 0x100, 24 + len(body), 16, 1) + b"NRCS" + struct.pack("<I", 8 + len(body)) + body

    class Two:
        bpp = 8

        def tile(self, i):
            return bytes([i]) * 64
    im = nitro.screen(d, Two(), [(0, 0, 0), (255, 255, 255)])
    assert {(x, y) for x in range(w) for y in range(h) if im.getpixel((x * 8, y * 8)) != (0, 0, 0)} == mark


def test_best_pairs_by_prefix_then_ending(tmp_path):
    for n in ("ui08_bg_dn.NCGR", "ui08_bg_dnb.NCGR", "ui08_bg_up.NCGR"):
        (tmp_path / n).touch()
    assert nitro.best(tmp_path / "ui08_bg_dn02.NSCR", ["NCGR"]).name == "ui08_bg_dn.NCGR"
    assert nitro.best(tmp_path / "ui08_bg_dn02b.NSCR", ["NCGR"]).name == "ui08_bg_dnb.NCGR"
