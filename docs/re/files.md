# ROM, files and free space

`python -X utf8 tools/unpack.py` writes every file to `work/files/`, the ARM9 and overlays to `work/bin/`.

- Game code YQ2J, 64 MiB cart, 0x3191BB6 bytes used (verified, header 0x80): about 14 MiB of 0xFF padding is free, so files can grow.
- ARM9 at 0x2000000, 0x108EF8 bytes, uncompressed; module parameters at 0x2000B84, two autoload blocks. 12 overlays, all at
  0x215ACA0, uncompressed, last byte used by any of them 0x2165CE0. No free run in the ARM9 has been proven; none is needed so far.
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

DeSmuME creates it on first boot; the ID string is `Kekkaishi 1.00`, two copies with a checksum (seen in the trace). Phase 2 needs
the details for stage unlocks.
