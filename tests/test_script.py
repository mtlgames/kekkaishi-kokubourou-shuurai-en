"""Extraction: every string roundtrips, script/ matches the dump, and no Japanese in the ROM is unaccounted for (skipped without
the dump). Japanese inside the .seq files that no reference reaches is covered by test_seq.py."""
import json
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import script  # noqa: E402
import seq  # noqa: E402

needs_rom = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")

# ARM9 Japanese that is neither extracted nor a debug print ending in a line feed
DEBUG_NO_LF = {0x20C7E68, 0x20C7EA4, 0x20C80EC,  # face-file errors and trace
               0x20FA844, 0x20FA878}             # "bone 1/2 task setup" trace
NOISE = {0x2006004}                              # code that happens to decode
KANJI = re.compile("[\u3041-\u30fe\u4e00-\u9fff\uff01-\uff5e]")


@pytest.fixture(scope="module")
def rom():
    return build.load(build.ROM.read_bytes())


@pytest.fixture(scope="module")
def refs(rom):
    return script.refs(rom)


def test_codec():
    for raw, text in ((b"A\n\x82\xa0", "A[n]あ"), (b"[\x82", "[5B][82]"), (b"$d%\x07", "$d%[07]"), (b"\x87\x90", "[87][90]")):
        assert script.decode(raw) == text and script.encode(text) == raw
    with pytest.raises(ValueError):
        script.encode("a[wait]")


@needs_rom
def test_roundtrip(refs):
    for r in refs:
        enc = script.encoding(r.group)
        assert script.encode(script.decode(r.raw, enc), enc) == r.raw
    assert not [r for r in refs if re.search(r"\[[0-9A-F]{2}\]", script.decode(r.raw, script.encoding(r.group)))]


@needs_rom
def test_every_message_is_a_ref(rom, refs):
    """Every `c.3` operand of every script is extracted, and no reference points into the middle of a string."""
    have, n = {(r.file, r.place) for r in refs}, 0
    for i, d in enumerate(rom.files):
        name = rom.filenames.filenameOf(i) or ""
        if name.startswith("file/seq/") and d:
            for k, off, kind in seq.Seq(bytes(d)).offsets()[0]:
                if kind == "c.3":
                    n += 1
                    assert (name.split("/")[-1][:-4], k * 4) in have
                    assert d[off - 1] == 0, (name, hex(off))
    assert n == len([r for r in refs if r.group in ("event", "talk")]) > 17000


@needs_rom
def test_script_files_match_the_rom(refs):
    """script/ holds exactly the ROM's entries; only en and the translator's own fields may differ."""
    fresh = script.entries(refs)
    for stem, want in fresh.items():
        have = json.loads((script.SCRIPT / (stem + ".json")).read_text(encoding="utf-8"))["entries"]
        assert [{k: e.get(k) for k in w if k != "en"} for w, e in zip(want, have, strict=True)] == \
               [{k: v for k, v in w.items() if k != "en"} for w in want]
    assert {p.stem for p in script.SCRIPT.glob("*.json")} == set(fresh)


@needs_rom
def test_dump_keeps_english(refs, tmp_path):
    script.dump(refs, tmp_path)
    p = tmp_path / "event.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["entries"][3].update(en="Huh?", max=200, jp="edited")
    p.write_text(json.dumps(doc), encoding="utf-8")
    e = script.dump(refs, tmp_path)["event"][3]
    assert (e["en"], e["max"], e["jp"]) == ("Huh?", 200, "でも？")
    doc["entries"][3]["id"] = "event:gone"
    p.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(SystemExit):
        script.dump(refs, tmp_path)


@needs_rom
def test_no_other_japanese_in_code(rom):
    """ARM9 and overlays: what is not extracted is a debug print (ends in a line feed) or listed above."""
    arm9 = bytes(rom.arm9)
    known = {struct.unpack_from("<I", arm9, p - script.RAM)[0] for p in (*script.HELP, *script.LOBBY)} | DEBUG_NO_LF | NOISE
    overlays = [bytes(rom.files[i]) for i in range(len(rom.arm9OverlayTable) // 32)]
    assert len(overlays) == 12
    left = []
    for base, d in [(script.RAM, arm9)] + [(0, o) for o in overlays]:
        for m in re.finditer(rb"[^\0]{4,}", d):
            s = m.group()
            if not m.start() % 4 and base + m.start() not in known and seq.JP.fullmatch(s) and s[-1:] != b"\n" \
                    and len(KANJI.findall(s.decode("cp932", "ignore"))) >= 2:
                left.append((hex(base + m.start()), s.decode("cp932", "replace")))
    assert left == []
    lobby = {struct.unpack_from("<I", arm9, p - script.RAM)[0] for p in script.LOBBY}
    a, b = min(lobby) - script.RAM, max(lobby) - script.RAM  # the UTF-16 block: every string in it has a pointer
    found, o = set(), a
    while o <= b:
        s = script.cstr16(arm9, o)
        if s:
            found.add(o + script.RAM)
        o += len(s) + 2
    assert found == lobby
