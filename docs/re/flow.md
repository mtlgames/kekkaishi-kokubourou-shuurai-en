# Screen flow (modes), story flags, warp points

Used by `tools/debug/warp.lua`. Read in the ARM9 code.

## Mode loop

- `SYS` = `0x21125E8`: `+0x18` mode, `+0x2C` state of the running screen (0 load, 0x10 running, 0x80 clean up, 0xFF gone), `+0x34`
  backup error (not 0: the error screen).
- `G` = the word at `0x211624C`: `+0` status bits (0x200 boss rush, 0x1000000 mission complete, 0x2000000 failed, 0x4000000 retry
  chosen, 0x20000000 story finished), `+0x1C` player (0 Yoshimori, 1 Tokine, 2 Masamori), `+0x24/28/2C` level, area, stage of a
  replay, `+0x38` story (chapter), `+0x3C` event (5 first), `+0x74/78` answers of the last screen, `+0x8C` save slot, `+0x94` flags.
- `0x20255F8` is the whole game flow: it writes a mode, calls `0x201EE54` (run that mode once, r0-r2 become `G+0x68/6C/70`), and
  branches on `G+0x74`. A script ends its screen with `b.5 0 44 128` (`SYS+0x2C` = 0x80) after storing its answer with `b.5 2 116`.

| Mode | Screen | Mode | Screen |
|---|---|---|---|
| 1 | stage (r0 story, r1 event; or level, stage, area) | 0x10 | `result` |
| 2, 0x1F | dead: `0x201EE54` answers "SYS_MODE Error" | 0x11 | `clear` (sound test), never started by the flow |
| 4 | `logo` | 0x13, 0x14 | `lobby` (wireless), `mgmenu` |
| 5, 0x1E | `title`, `tmenu` (0 new, 1 continue) | 0x15-0x18 | mini-games 1-4 |
| 6, 7 | `chrsel`, `datasel` | 0x19 | `ranking` (r0 = 0-32; only 0 shows its title, see `warp.lua`) |
| 8 | `stagesel` (score attack) | 0x1A, 0x1B | `bossmenu`, boss rush |
| 9 | `option` | 0x1C | `open` (what a clear unlocked) |
| 0xA, 0xB | `prologue`, `epilogue` | 0x1D | `pass`, never started by the flow |
| 0xC | `retry` (game over) | 0x20 | `error` (`SYS+0x34` = 1, 2, 4, 5), after a screen returned -2 in `SYS+0x30` |
| 0xD | `mainmenu` (0 story, 1 mini-games, 2 boss rush, 3 score attack, 4 options) | 0x22 | `chapter` card |
| 0xE | `event` (story talk) | | |

Story: prologue once (flag 80 clear), then for each chapter: 0x22, 0xE, 1, 0xC on a loss, 0x10; after the last one 0xB and 0x1C.
There are eight chapters; story 9 is the end marker (table `0x20C9EDC`). The talks depend on the chapter only. `event.seq` has a
ninth one (from 0xCBE0, 11 lines broken for a narrower box): a leftover, no chapter reaches it. `talk_n_<0-1>_9` is loaded inside a
stage when flag 3DF is set; what sets it is not worked out. The game offers two sides: Yoshimori with Tokine (player 0), Masamori (2).

## Flags (`G+0x94`, one bit each, `0x206C21C` set, `0x206C24C` clear, `0x206C280` test)

- 40-7F are shared by all save slots: 40 a slot is in use, 47 character select, 64 65 66 69 mini-games, 46 boss rush cleared,
  67 68 main-menu entries, 42-45 set by endings. The others belong to the slot.
- 80 prologue seen, 81 cleared, 82 cleared with every character. 26-2C: messages the `open` screen shows, then clears.

## Warp

End any running screen with an answer: write `G+0x74`, then `SYS+0x2C` = 0x80. For modes the menus don't offer, patch the four
constants of the options branch (`0x2027668`, `74`, `80`, `88`): it runs one mode with r0-r2 and returns to the main menu.
Any room: `0x2032A14(story, event)` answers `level << 16 | stage` for the room a chapter starts in (table `0x20CAB24`, four equal words a
chapter); `tools/tour.py`'s `room=LEVEL/STAGE` makes it answer something else. A room is a record of 0x50 bytes at `0x20C9F30` (level,
area, ?, its three background layers at `0x20CA780`..): 1 school yard, 2 and 3 school corridors by night, 4 roof, 5 tennis fence and pool,
6 sports field, 8 to 11 inside Kokuboro. Stages count from 1, 8 and up are the boss rooms (table `0x20CA8E0`, by boss).
Win or lose a stage: set status bit 0x1000000 or 0x2000000 and `G+0x1FC` = 0x1E.
Boss talk and name card in any stage: flag 110 clear, `G+0x200` = boss, `G+0xC` = 5, `G+8` = 0 (what `0x2022BF4` does; the states are at
`0x2020D84`, the card is the task `0x2090710`). Bosses: 2 Tsuchigama, 3 Sasorigama, 4 Shirahago, 5 Okubiguruma, 6 the Four, 7 Raizo,
8 Gagin, 10 Kaguro; 1 and 9 have no card.

The epilogue's narration cards (`epi_obj`) are a leftover: `epilogue.seq` creates them hidden (`6.3 vN 32 1`) and never shows them
(`6.3 vN 32 2`, as the prologue does). The credits run about 13,500 frames, any tap skips them, and the main menu follows.
