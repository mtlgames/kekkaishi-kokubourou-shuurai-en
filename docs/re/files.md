# ROM, files and free space

`python -X utf8 tools/unpack.py` writes every file to `work/files/`, the ARM9 and overlays to `work/bin/`.

- Game code YQ2J, 64 MiB cart, 0x3191BB6 bytes used (verified, header 0x80): about 14 MiB of 0xFF padding is free, so files can grow.
- ARM9 at 0x2000000, 0x108EF8 bytes, uncompressed; module parameters at 0x2000B84, two autoload blocks. 12 overlays, all at
  0x215ACA0, uncompressed, last byte used by any of them 0x2165CE0. No free run in the ARM9 has been proven; none is needed so far.
- Heap: scripts are loaded whole into one shared heap (allocator `0x206A250`), at file size, and a failed allocation is not handled. Free at
  the worst moment (`tools/lua/heap.lua`, original ROM, 2,500 frames each of story 1 and 5, stages 1, 4 and Masamori's 8): 1,141,312 bytes in a
  story talk, 549,120 in a stage. The marker build grows a stage script by up to 130 KB and runs; English needs about 30-45 KB.
- No text or graphics file is compressed or archived: plain Nitro files, loaded by path name.
- `file/bg/**/*.nsc` are collision maps (own header under the NCSC magic), not pictures.
- No video files. `file/sound` is one SDAT; voices are short battle calls (guess, not listened to).

## Download Play ROMs: `file/mb/kds_mg1-4.srl`

- Each is a complete ROM without files: the ARM9 is BLZ-compressed (`ndspy.codeCompression`) and its assets sit inside it as whole
  Nitro files. All are byte-identical to files of the main game except three NCGR (mini-game 2: 0x8F760; mini-game 3: 0x7FBD8 and
  0x88664), so one redraw serves both (verified by comparing the bytes).
- Each ends with a 136-byte RSA signature (`ac 01`) over header and code. Editing one breaks it: a real DS then refuses the download,
  while flashcarts and emulators may not. Whether to edit them is a phase 6 decision; default: leave them alone, since only the
  guest's screen of a wireless game uses them.
- `kds_bnr.nbfc/nbfp` is the Download Play icon. The title and description a guest sees in the DS menu come from the main ARM9
  (text.md), so they can be English without touching the signed ROMs; each child ROM also carries its own copy of them.

## Save

EEPROM, two equal copies of 0x900 bytes, at 0 and 0x900 (verified on a save the game wrote; code at `0x206BC50`, `0x206BCD8`,
`0x206B924`). Editor: `tools/debug/save.py`.

| Offset in a copy | Content |
|---|---|
| 0x000 | `Kekkaishi 1.00  ` (16 bytes) |
| 0x010 | settings block, 0x8E8 bytes, at `0x2113E90` in RAM (offsets below count from here) |
| 0x8F8 | sum of the 0x8F8 bytes before it, 32 bits |

Settings block: 0x20 shared flags 40-7F (8 bytes); 0x118 + slot * 0x134, three slots: used, player, ?, story (+0xC), event (+0x10), ?,
seven numbers (+0x18-0x30, new game 50, 500, 100, 300, 204 or 409, 0, 0), flags (+0x34, 0x100 bytes, flow.md); 0x4B4 on: ranking
tables, five entries each. The first number is life (50 on the status
screen of a new game, scene `item_p0`); the other six are not worked out.
