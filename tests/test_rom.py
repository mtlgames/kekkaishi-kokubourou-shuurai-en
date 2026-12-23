"""The dump is the supported one, and the ROM container rebuilds byte-identical (skipped without the dump)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import check_rom  # noqa: E402
import ndsrom  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")


def test_dump():
    check_rom.check()


def test_container_identity():
    orig = build.ROM.read_bytes()
    assert ndsrom.save(build.load(orig), orig) == orig


def test_grown_file():
    """A script that grows moves the files after it; everything else must survive the rebuild."""
    orig = build.ROM.read_bytes()
    rom = build.load(orig)
    fid = next(i for i in range(len(rom.files)) if (rom.filenames.filenameOf(i) or "").endswith("/event.seq"))
    want = list(rom.files)
    want[fid] = rom.files[fid] = rom.files[fid] + b"\x55" * 0x4000
    out = ndsrom.save(rom, orig)
    new = build.load(out)
    assert new.files == want
    assert (new.arm9, new.arm7, new.arm9OverlayTable) == (rom.arm9, rom.arm7, rom.arm9OverlayTable)
    assert len(out) == len(orig)
    used = int.from_bytes(out[0x80:0x84], "little")
    assert used > int.from_bytes(orig[0x80:0x84], "little") and set(out[used:]) == {0xFF}
    assert out[0x15E:0x160] == orig[0x15E:0x160]
