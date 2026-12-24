# Graphics brief - Kekkaishi: The Kokuboro Invasion (NDS)

You redraw Japanese text drawn as graphics (banners, plates, menu sheets, credits) in English for a fan patch.
Work only on the groups named in your dispatch, one at a time in the order given, each one finished before the next.
Do all the drawing yourself; do not dispatch subagents.

## Read first
1. `work/gfx/<group>.txt` - your rows: line number in `docs/re/graphics-text.tsv`, file, kind, Japanese, draft English, style, notes.
   The draft English was written before the glossary: the glossary wins (Kekkai Juggling, Kekkai Training Plus, Kokuboro ..).
2. The pilots `gfx/mainmenu.tsv` (cells) and `gfx/option.tsv` (a screen), and the first lines of `tools/gfx.py`. Copy their approach.
3. `glossary.md`: names exactly as in it. Where the same phrase is already in `script/*.json` (grep the Japanese), use that English.

## You may write only
- `gfx/<group>.tsv` (the drawing rows) and `gfx/<group>.done` (one line per survey row), and pictures in `work/gfx/out/<group>/`.
  Don't edit `tools/`, the build, `glossary.md` or another group's files; don't run the build or an emulator, don't commit.
  If you need a change to shared code, finish what you can and describe it in your report.

## gfx/<group>.tsv: file, cell, text, options (real tabs, exactly 4 columns, no header)
- File: path under `file/`, cell banks WITHOUT extension (`ui/ui_mmenu/ui10_obj_dn`), screens with it (`..../ui16_bg_dn.NSCR`, cell `-`).
- Text: `|` starts a new line, `^` switches to the second colour and back. Empty text only removes the Japanese.
- Options, separated by blanks, `key=value`:
  - `objs=0-3`: the objects of the cell that hold the lettering (see `gfx.py info`). They are replaced by new objects over the same
    place. Use it when the lettering has its own objects apart from the plate. One row per cell then holds all its text.
  - `box=X,Y,W,H`: instead, paint inside this rectangle, for lettering drawn on its plate (screens always need it). `bg=N[,N]` are the
    paper colours, the first one fills the box; `keep=N,N` leaves those colours alone. `box=.. new=1` with `objs=`: new objects, placed there. `whole=1`: as one 64x64 object, for a label the game zooms
    (put these rows after the file's other rows: `twins()` also matches tiles a new object reuses).
    On a button always add `frame=1`: shapes that go on outside the box (the plate's edge) stay. Old ink that touches the edge stays too:
    clear those pixels with extra rows (`box=X,Y,W,1 bg=N`, no text). `clear=0`: draw the letters only.
  - `font=label|brush|narrow|pixel` (`label` is the default; `brush` for brush titles; `narrow` when tight; `pixel` = 8 px message font
    for tiny text), `size=`, `min=` smallest size, `sp=` extra letter space, `gap=` line gap, `align=l|c|r`, `valign=m|t`.
  - Colours are copied from the old lettering. When that goes wrong (stripes, blank, wrong colour): `fill=N,N,..` colour indices top to
    bottom, `ring=N[,N]` outlines from the inside out (`0` = none), `pal=N`; `fill2 ring2 pal2` for the `^` text; `like=X,Y,W,H` and
    `alt=X,Y,W,H` read the first and second style from a part of the cell; `as=CELL:OBJS` takes the colours of another cell.
- Cells that share objects or tiles change together: give the row once, for the first of them, and look at the others in `show`.

## Tools (from the repo root; only `python -X utf8 tools/gfx.py ...`)
`info STEM`, `show STEM OUT.png [CELLS]`, `show FILE.NSCR OUT.png [X,Y,W,H]`, `style STEM CELL [X,Y,W,H]`, `check GROUP`. Tool output over 4 KB is
cut: ask for a few cells at a time, and send long output to a file.

## Style
- Per label class one font, size and fill, like the pilots. Full words, no abbreviations: smaller size or `font=narrow` first; if it still
  won't fit, use a shorter full wording that says the same and report it.
- Match the original's colour, outline and position; plates and artwork stay whole. Letters with descenders stay inside the plate.
- Object banks may grow, but video memory is tight: prefer `box=` or few objects; `show` prints "N tiles more", report anything over 100.
- Same cell in several states (normal, pressed, disabled): draw every state.
- Vertical name plates: rotate nothing; write the name horizontally if there is room, else one letter per line is NOT acceptable: report it.
- Decoration nobody reads (wall calligraphy of 16x16 px, blurred box labels, the faint daruma) may stay: `kept: reason`.
  Signs a player can read (Infirmary, Library ..) are redrawn.

## gfx/<group>.done
One line per row of your group file: `LINE<TAB>done`, or `LINE<TAB>kept: reason` (LINE = the number at the start of the row).
Write `done` only after you looked at that cell in a `show` picture.

## Check every image, offline
- Read the `show` picture of every cell you changed: every letter readable and whole, nothing left of the Japanese, plate intact, no
  stripes or stray pixels, all states done. Fix and look again until it is right.
- `check GROUP` exits 0.

## Report (your final message, short)
Per group: rows done, rows not done and why, wording you shortened, new terms (`JP<TAB>EN`), shared-code changes you need.
