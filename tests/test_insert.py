"""Insertion: every pointer of the marker build shows the English meant for it, and nothing but text, fonts and the typing speed
changes (skipped without the dump)."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import font  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402
import ndsrom  # noqa: E402
import script  # noqa: E402
import seq  # noqa: E402
from ndspy import _common  # noqa: E402
from nftr import Nftr  # noqa: E402

needs_rom = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")


def test_font_width():
    assert font.width("il") == 4 and font.width("  ") == 2 * font.SPACE and font.width("あ") == 12
    for px in range(60, 70):
        assert font.width(marker.bar("abc", px)) == px + 1


def test_message_limits():
    assert insert.message("5% $d") == b"5%% $d"
    insert.message("x" * 247)
    for bad in ("x" * 248, "x" * 245 + "$d", "%" * 124):
        with pytest.raises(ValueError):
            insert.message(bad)


@pytest.fixture(scope="module", params=["marker", "english"])
def roms(request):
    """The dump, a build without the graphics (test_redraw.py has those), and the texts meant for it."""
    orig = build.ROM.read_bytes()
    old, new = build.load(orig), build.load(orig)
    texts = marker.build_texts(old) if request.param == "marker" else insert.english()
    insert.apply(new, texts)
    return old, build.load(ndsrom.save(new, orig)), texts


@needs_rom
def test_every_pointer(roms):
    old, new, want = roms
    refs = script.refs(old)
    arm9, files = bytes(new.arm9), {}
    for r in refs:
        if r.file == "banner":
            got = script.cstr16(new.iconBanner, r.place)
        elif r.file == "arm9":
            at = struct.unpack_from("<I", arm9, r.place - script.RAM)[0] - script.RAM
            got = (script.cstr if r.box == "help" else script.cstr16)(arm9, at)
        else:
            if r.file not in files:
                files[r.file] = bytes(new.files[new.filenames.idOf("file/seq/%s.seq" % r.file)])
            d = files[r.file]
            at = struct.unpack_from("<I", d, r.place)[0]
            got = script.cstr(d, at)
            if r.group == "credits":
                assert struct.unpack_from("<I", d, r.place - 4)[0] + font.width(want[r.entry]) == insert.CREDITS_RIGHT
        if r.entry in want:
            assert got == script.encode(want[r.entry], script.encoding(r.group)), r
        else:
            assert got == r.raw and not r.raw.strip(), r


@needs_rom
def test_nothing_else_changes(roms):
    """Outside the operands, the appended strings, the font's letters and the two ARM9 text blocks, every byte is the dump's."""
    old, new, _ = roms
    places = {}
    for r in script.refs(old):
        places.setdefault(r.file, set()).add(r.place)
    changed = set()
    for i, (a, b) in enumerate(zip(old.files, new.files, strict=True)):
        name = old.filenames.filenameOf(i) or ""
        if a == b:
            continue
        changed.add(re.sub(r"\d_\d", "#", name))
        if name == font.FILE:
            fa, fb = Nftr(a), Nftr(b)
            jp = [c for c in fa.map if c > 0x7E]
            assert all(fa.pixels(fa.map[c]) == fb.pixels(fb.map[c]) and fa.widths[fa.map[c]] == fb.widths[fb.map[c]] for c in jp)
            assert "".join("#" if v else "." for v in fb.pixels(fb.map[ord("g")])[9]) == font.GLYPHS["g"][9].ljust(11, ".")
            assert fb.widths[fb.map[ord("g")]] == (0, 5, 6)
            continue
        ok = set(places[name.split("/")[-1][:-4]])
        ok |= {p - 4 for p in ok} if "epilogue" in name else {k * 4 + 8 for k, c in seq.load(bytes(a)).cmds.items() if c[:2] == (12, 11)}
        diff = [k for k in range(0, len(a) - 3, 4) if a[k:k + 4] != b[k:k + 4]]
        assert len(b) >= len(a) and set(diff) <= ok, name
    assert changed == {font.FILE, "file/seq/event.seq", "file/seq/talk_n_#.seq", "file/seq/epilogue.seq"}
    a, b = bytearray(old.arm9), bytearray(new.arm9)
    words = [*script.HELP, *script.LOBBY, *(at for at, _, _ in insert.PATCHES)]
    for lo, hi in [insert.HELP_POOL, insert.LOBBY_POOL] + [(p, p + 4) for p in words]:
        a[lo - script.RAM:hi - script.RAM] = b[lo - script.RAM:hi - script.RAM] = bytes(hi - lo)
    assert a == b
    assert old.iconBanner[4:0x240] == new.iconBanner[4:0x240]
    for rom in (old, new):
        assert struct.unpack_from("<H", rom.iconBanner, 2)[0] == _common.crc16(bytes(rom.iconBanner[0x20:0x840]))
