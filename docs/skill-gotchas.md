# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `platform-nds.md` §ndspy `save()`: ndspy keeps one file id per start offset, so an empty file that shares its neighbour's offset is moved to the end of the ROM (FAT entry and header 0x80 change, `ndsrom.py` says not identical). Set `rom.sortedFileIds` from the original FAT, sorted by (start, end), before `ndsrom.save`; see `build.load()`.
- `setup.md` §Emulators: `emu.py` slots are shared machine-wide, so with other projects running a 40-second smoke can queue for minutes. Run smokes and phase checks as background tasks.
- `setup.md` §Emulators: `emu.py --selfcheck` presses Start at frame 900. This game's title takes touch only and shows its prompt after that: pass `--frames 1000 --mash-key t128,96`.
