"""Build build/kekkaishi_en.nds from the checked dump. No edits yet, so the output is byte-identical to the original."""
import struct
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom" / "Kekkaishi - Kokubourou Shuurai (Japan).nds"
OUT = ROOT / "build" / "kekkaishi_en.nds"


def load(orig):
    rom = ndspy.rom.NintendoDSRom(orig)
    # ndspy keeps one file id per start offset, so an empty file sharing its neighbour's offset moves to the end.
    fat, size = struct.unpack_from("<II", orig, 0x48)
    rom.sortedFileIds = sorted(range(size // 8), key=lambda i: struct.unpack_from("<II", orig, fat + 8 * i))
    return rom


def build_bytes(orig):
    return ndsrom.save(load(orig), orig)


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(build_bytes(ROM.read_bytes()))
    print(OUT.relative_to(ROOT))
