"""tools/seen.py reads sprites and background blocks out of dumped video memory (no dump of the game needed)."""
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import seen  # noqa: E402

PIXELS = np.arange(256).reshape(16, 16) % 16  # a 16x16 picture, 16 colours


def packed(px):
    t = px.reshape(2, 8, 2, 8).swapaxes(1, 2).reshape(-1)
    return bytes(int(a) | int(b) << 4 for a, b in zip(t[::2], t[1::2]))


def test_sprites():
    vram = bytearray(0x100000)
    vram[0xA0000 + 5 * 64:0xA0000 + 5 * 64 + 128] = packed(PIXELS)
    want = {seen.digest(16, 16, PIXELS.astype(np.uint8).tobytes())}
    oam = bytearray(struct.pack("<HHHH", 0x200, 0, 0, 0) * 128)  # all off
    disp = 1 << 12 | 1 << 4 | 1 << 20  # sprites on, 1D mapping, steps of 64 bytes
    for y, x, up in ((10, 20, want), (200, 20, set()), (10, 300, set()), (250, 500, want)):
        struct.pack_into("<HHH", oam, 8, y, x | 1 << 14, 5)
        assert seen.sprites(vram, oam, disp, 0xA0000) == up, (x, y)
    assert not seen.sprites(vram, oam, disp & ~(1 << 12), 0xA0000)


def test_blocks_undo_flips():
    vram, tile = bytearray(0x100000), PIXELS[:8, :8]
    vram[0x4000 + 32:0x4000 + 64] = bytes(int(a) | int(b) << 4 for a, b in zip(tile.reshape(-1)[::2], tile.reshape(-1)[1::2]))
    struct.pack_into("<H", vram, 0x800, 1 | 0x400)
    io = bytearray(0x60)
    struct.pack_into("<H", io, 8 + 2, 1 << 2 | 1 << 8)  # BG1: tiles at 0x4000, map at 0x800
    assert seen.blocks(vram, io, 1 << 9, 0, True) == {seen.digest(8, 8, tile[:, ::-1].astype(np.uint8).tobytes())}
    assert not seen.blocks(vram, io, 1 << 8, 0, True)
