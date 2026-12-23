# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- platform-nds.md: a script VM's command table can be derived exactly by symbolic execution of the handlers (track `script pointer +
  constant`, fork on conditions, read the returned pointer): 331 commands in 2 s, no hand counting (`tools/re/seq_ops.py`).
- platform-nds.md: two function-pointer tables that look like a script VM can be the SDK's G3D bytecode (byte operands, `ldrb [r1,#1]`):
  find the game's own table from its debug strings instead.
- platform-nds.md: when text pointers are file offsets and code jumps are relative, append the new strings at the end of the file and
  never move code.
- platform-nds.md: `.NCBR` and linear `.NCGR` sprites: with width 0xFFFF each object is one contiguous w*h bitmap; otherwise the whole
  sheet is row-major (`tools/nitro.py`).
- platform-nds.md: Download Play titles and descriptions are UTF-16 strings in the main ARM9; a Shift-JIS scan misses them. The child ROMs'
  ARM9 is BLZ-compressed with whole Nitro files inside.
- platform-nds.md: a shipped debug printf is often still called with full arguments: hook it for a free trace of loads and states.
- emulator-qa.md §DeSmuME: exec hooks on a routine called every frame slow a run down (7,500 frames had not finished after 115 s): keep
  trace runs short, start them from a state, or run them in the background.
- pipeline.md: capstone imports `inspect`, which imports `dis`: a script named `dis.py` beside yours breaks it.
- `platform-nds.md` §ndspy `save()`: ndspy keeps one file id per start offset, so an empty file that shares its neighbour's offset is moved to the end of the ROM (FAT entry and header 0x80 change, `ndsrom.py` says not identical). Set `rom.sortedFileIds` from the original FAT, sorted by (start, end), before `ndsrom.save`; see `build.load()`.
- `setup.md` §Emulators: `emu.py` slots are shared machine-wide, so with other projects running a 40-second smoke can queue for minutes. Run smokes and phase checks as background tasks.
- `setup.md` §Emulators: `emu.py --selfcheck` presses Start at frame 900. This game's title takes touch only and shows its prompt after that: pass `--frames 1000 --mash-key t128,96`.
- `graphics.md` §Survey: render check before any sheet review: text screens over 64 tiles wide are 32x32 blocks with short edge
  blocks, double-size affine objects are offset by half their size, and contact sheets must split big images, not crop them. List
  the folders swept against the ROM's folders: here a 305-file folder and the room signs were first missed.
- `pipeline.md` §Extract: walk a string block end to end and compare the strings found with the pointers known. A list made from pointers
  alone missed the fifth of five equal UTF-16 titles here.
- `pipeline.md` §Extract: a script VM often sets a face or speaker number before each message; the face table's file names name the
  speakers, so every entry can carry who says it (`tbl/speakers.json`).
