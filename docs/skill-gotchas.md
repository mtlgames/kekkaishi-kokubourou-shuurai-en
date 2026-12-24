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
- `pipeline.md` §Marker: a crash on the first long message can be the game's own debug printf, not the text engine: it formatted every
  message into a 128-byte stack buffer and dropped it. The longest original line was 79 bytes, so only the marker build's 200-byte lines
  showed it. Trace the leftover prints up to the crash; the fix is one `bx lr`.
- `pipeline.md` §Width gate: the text canvas can add its own letter gap (NNS `hSpace`, 1 px here) on top of the font's advance: patch it to
  0 when the new font has its own gap, else a proportional font comes out loose and every pixel budget is wrong.
- `emulator-qa.md` §Debug tool: a viewer that finds a script in RAM by signature must not use the string pointer as part of it: the first
  build that repoints strings breaks it.
- `pipeline.md` §Width gate: `boxes.py` has no way to say "drawn by the console's own menu" (DS banner title, Download Play list): these need
  a row without a shot; here `tools/phase5_check.py` leaves them out and prints their names.
- `pipeline.md` §Checks: a NDS build moves every file, so `romdiff.py` over the whole image says little and is slow: give it the bytes before
  the first file, and compare files one by one. For redrawn graphics, compare every cell and screen of a touched tile file with the
  original and fail on any that no redraw row names (`tests/test_redraw.py`).
- `emulator-qa.md` §Visual QA: a sheet maker that globs a shared shots dir picks up blocks left by a run on the original (43 "all Japanese"
  sheets here). Delete the blocks the current run does not name before making sheets, and a block's own old shots before each run: one with
  fewer messages than last time keeps the rest (`tools/debug/view.py`).
- `qa_gate.py init` looks for `*sheet*.png` by default and says nothing about the PNGs it leaves out: 11 new sheets were missing from the
  manifest. Give `--glob "*.png"` every time and compare the count with the folder.
- `qa_gate.py`: don't rewrite sheets while a review runs. The verdict file is written at the end, so it counts for the new pixels nobody saw.
- `platform-nds.md`: a sprite the game zooms is scaled around its own middle and clipped to its own box: a label cut into several objects
  flies in as loose pieces. Give it one 64x64 object.
- `emulator-qa.md` §Visual QA: which redrawn labels a tour has really shown can be checked by machine: dump VRAM and OAM in the tour and look
  for the changed tiles (`tools/seen.py`). DS sprites drawn by the 3D engine are in no dump: match their shape in the shots.
- `platform-nds.md`: rare screens (a second DS, a rare result) can be shown without playing to them by writing other commands into the
  loaded script (`tools/debug/patches.tsv`) or by swapping the cell number a sprite shows (`cells=`); a cell bank in RAM is only
  halfword-aligned, so search it by halfwords.
- `emulator-qa.md` §inkbox: before calling a button off centre, run the same rect on the original's shot: the DS menus here have two
  copies of the "Back" button, one drawn 1 px to the left by the game itself.
- `platform-nds.md`: the bounding rect in a cell's header (NCER, attribute bit 0) can be the button's touch area: a redraw that
  recomputes it from the new objects makes buttons overlap (Score Attack took the taps of Options). Leave it alone and test that it
  is byte-equal. Screenshots never show this bug, only a tap near a button's edge does.
- `emulator-qa.md` §Agent playtest: several playtesters at once wrote the same helper script in the shared scratchpad: tell each one to
  keep its helpers in its own session folder. In an action game give them a start state per boss room (warp plus a poked start room):
  60 calls did not get anyone from a stage's start to its boss.
