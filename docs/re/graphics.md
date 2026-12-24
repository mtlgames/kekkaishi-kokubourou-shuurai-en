# Graphics and text drawn as graphics

`python -X utf8 tools/unpack.py` first, then `tools/nitro.py sheet OUTDIR DIR..` (contact sheets with file names) or
`tools/nitro.py one FILE OUT.png [--ncgr F] [--nclr F]`. Paths below are under `file/` in the ROM.

## Formats (verified: every NSCR, NCER, NCGR and NCBR in the ROM renders, 0 failures)

- Plain, uncompressed Nitro files. NCGR = 8x8 tiles, NCBR = linear bitmap; both 4bpp and 8bpp occur.
- **NSCR**: screens wider than 256 px are stored as 32x32-tile blocks, row by row; blocks at the right and bottom edge are only
  as big as what is left. Stage maps go up to 2048x960 and 1792x3072.
- **NCER**: with a linear NCBR of undefined width each object is one contiguous w*h bitmap. Objects with the double-size affine
  flags (attr0 bits 8 and 9) sit in the middle of a box twice their size: add w/2, h/2 (verified on `bossdemo/obj_name.NCER`,
  whose kanji have gaps without it).
- A screen names no tile file. `nitro.best()` guesses it from the file names (**guess** per file; the loader's own list was not
  traced). Known misses: `mini_game/mini_g_2/m2_dwon_BG1-3` use `mini_g2_dwn_bg0.NCGR`, `m2_up_BG` uses `mini_g2_up_bg0.NCGR`,
  `ui/ui_night/ui01_bg_up05` and `up06` use `ui01_bg_up2.NCGR`. Pass `--ncgr` for these.
- `.nsc` files are collision maps. The `mod/` NSBMD models are the barrier boxes; their 24 textures hold no text (verified).

## Text drawn as graphics

[graphics-text.tsv](graphics-text.tsv) has one row per label: file, kind, Japanese, a draft English, the style to match, notes.
531 rows in 106 files. `[?]` marks an unsure reading (19 rows): settle those against the script before drawing. The English is a
draft for the graphics phase, not a glossary ruling. Coverage of the sweep:

| Folder | Result |
|---|---|
| `ui/` | 377 rows, most of the work: menus, messages, stage and chapter names, passwords, save and link errors |
| `opening_ending/`, `mini_game/`, `obj/`, `bossdemo/`, `efect_etc/` | 126 rows: story cards, credits art, mini-games, title, versus, boss names |
| `bg/` | 28 rows, all signs in the stages: room names, tennis fence, floor plaques, calligraphy, orange box |
| `boss/`, `event/`, `player/`, `zako/` | swept, no text |

- Stage signs live in shared map tiles: check with the NSCR which other places use a tile before drawing over it. Posters and
  notices in `bg/map_n01a` and `map_n02a` are unreadable texture and stay as they are.
- `bg/map_n03c/02` is the same picture as `bg/map_n03a/02`, but no string in the ARM9, overlays or scripts names it: only `map_n03a` is edited.
- The boss names in `bossdemo/obj_name.NCER` are animated cells that fade or slide one kanji at a time, so an English name needs new cells.
- **Download Play**: the art inside `mb/kds_mg1-4.srl` is byte-identical to files in the main ROM except three backgrounds without
  text that differ only in their padding (verified by hash). One redraw could serve both, but those ROMs are signed: see [files.md](files.md) before editing one.
- Not checked: whether every listed file is really loaded by the game (some `_new` / `b` / `test` files may be leftovers). The
  survey is a static sweep; the marker build's tour (phase 5) is the cross-check for anything it missed.
