"""Build the English ROM from the checked dump. usage: build.py [--marker]

build/kekkaishi_en.nds holds the English of script/*.json (untranslated entries stay Japanese). With --marker every text is replaced
by its own id, filling its box (tools/marker.py), in build/marker.nds."""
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
MARKER = ROOT / "build" / "marker.nds"


def load(orig):
    rom = ndspy.rom.NintendoDSRom(orig)
    # ndspy keeps one file id per start offset, so an empty file sharing its neighbour's offset moves to the end.
    fat, size = struct.unpack_from("<II", orig, 0x48)
    rom.sortedFileIds = sorted(range(size // 8), key=lambda i: struct.unpack_from("<II", orig, fat + 8 * i))
    return rom


def build_bytes(orig, marked=False):
    import insert  # these import this module
    import marker
    rom = load(orig)
    insert.apply(rom, marker.build_texts(rom) if marked else insert.english())
    if not marked:
        import gfx
        gfx.apply(rom)
    return ndsrom.save(rom, orig)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--marker"]):
        sys.exit(__doc__)
    check_rom.check()
    out = MARKER if sys.argv[1:] else OUT
    out.parent.mkdir(exist_ok=True)
    new = build_bytes(ROM.read_bytes(), marked=bool(sys.argv[1:]))
    if not out.exists() or out.read_bytes() != new:  # an equal build keeps its date: scene_states.py --resume goes by it
        out.write_bytes(new)
    print(out.relative_to(ROOT))
