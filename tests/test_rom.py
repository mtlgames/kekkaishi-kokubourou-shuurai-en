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
