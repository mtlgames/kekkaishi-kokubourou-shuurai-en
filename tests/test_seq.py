"""Every .seq script decodes with the derived command table and every Japanese string in it is accounted for (skipped without
the dump). This is the recon proof behind docs/re/seq.md and docs/re/text.md."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import seq  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")

# Japanese no traced offset names, with the reason it is safe
CREDITS = (0x2BD0, 0x3018)         # epilogue.seq: pairs (x, string offset); an entry with offset 0 is a blank line
KANA = (0x15B0, 0x16A0)             # pass.seq: the 58 kana the password keyboard types, 4 bytes each, compared by code
UNUSED = {"item.seq": {"a28", "a8c", "3d70"},  # two debug prints in dead code and a blank
          "epilogue.seq": {"3480", "3490"}}    # two company names the credits table skips


@pytest.fixture(scope="module")
def scripts():
    rom = build.load(build.ROM.read_bytes())
    names = {rom.filenames.filenameOf(i) or "": d for i, d in enumerate(rom.files)}
    return {n.split("/")[-1]: seq.Seq(d) for n, d in names.items() if n.startswith("file/seq/") and d}


def test_every_command_decodes(scripts):
    assert len(scripts) == 56
    assert {n: q.errors for n, q in scripts.items() if q.errors} == {}


def test_no_lost_text(scripts):
    credits = scripts["epilogue.seq"].data
    listed = {"%x" % struct.unpack_from("<I", credits, o)[0] for o in range(CREDITS[0] + 4, CREDITS[1], 8)}
    left = {}
    for n, q in scripts.items():
        known = UNUSED.get(n, set()) | (listed if n == "epilogue.seq" else set())
        for off, text in seq.lost_text(q):
            if off not in known and not (n == "pass.seq" and KANA[0] <= int(off, 16) < KANA[1]):
                left.setdefault(n, []).append((off, text))
    assert left == {}


def test_passwords():
    """The three passwords are Shift-JIS kana xor 0xF79A, ended by a zero after the xor."""
    rom = build.load(build.ROM.read_bytes())
    d = rom.files[rom.filenames.idOf("file/seq/pass.seq")]
    out = []
    for t in (0x3D0, 0x8D0, 0xDB0):
        s, w = b"", struct.unpack_from("<H", d, t)[0]
        while w != 0xF79A:
            s, t = s + struct.pack("<H", w ^ 0xF79A), t + 2
            w = struct.unpack_from("<H", d, t)[0]
        out.append(s.decode("cp932"))
    assert out == ["ひけ゛ん", "うんさ゛ん", "こうりん"]
