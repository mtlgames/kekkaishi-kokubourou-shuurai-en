"""The save editor keeps a save valid, and the string viewer's patch points still sit in the scripts it patches."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import build  # noqa: E402
import save  # noqa: E402


def blank():
    return save.pack(bytes(2 * save.BLOCK + 0x100), bytearray(save.SUM - save.HEAD))


def test_save_edit_roundtrip():
    data = blank()
    cfg = save.config(data)
    for name, value in (("1.story", 7), ("1.player", 2), ("1.flag.81", 1), ("flag.47", 1), ("all", 999)):
        save.edit(cfg, name, value)
    out = save.pack(data, cfg)
    assert len(out) == len(data) and out[:0x900] == out[0x900:0x1200]
    got = save.config(out)
    assert [save.word(got, 1, k) for k in ("used", "story", "player", "event", "w18")] == [1, 7, 2, 5, 999]
    assert got[0x20] == 0x80 and got[save.SLOT + save.STRIDE + save.FLAGS + 0x10] == 2
    save.edit(got, "flag.47", 0)
    assert got[0x20] == 0


def test_bad_first_copy_falls_back():
    data = bytearray(blank())
    data[0x40] ^= 1
    assert save.config(bytes(data)) is not None
    data[0x940] ^= 1
    with pytest.raises(ValueError):
        save.config(bytes(data))


@pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")
def test_viewer_points():
    import seq
    import view
    orig = build.ROM.read_bytes()
    rom = build.load(orig)
    for name, op, buf, nxt in (("event", 0x7E8, 0x1700, 0x804), ("talk_n_0_1", 0x173C, 0x6000, 0x1758)):
        q = seq.Seq(bytes(rom.files[rom.filenames.idOf("file/seq/%s.seq" % name)]))
        assert q.cmds[op // 4][:2] == (5, 0) and nxt // 4 in q.cmds
        assert any(a <= buf and buf + 250 <= b for a, b in seq.gaps_of(q)), "the text buffer must be string area"
    msgs = view.messages(orig)
    kinds = [m[1] for m in msgs]
    assert {k: kinds.count(k) for k in kinds} == {"event": 962, "stage": 442, "right": 353}
    assert len({m[:2] for m in msgs}) == len(msgs)
    assert max(len(m[2]) for m in msgs) < 248
