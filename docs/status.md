# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Last build: identity build, byte-identical to the dump (2026-12-24).
- **Done:**
  - Phase 0: hooks, guard, dump check, build and check commands, DeSmuME QA fork qa-5, xdelta3, boot route, rulings D1-D9.
  - Phase 1 (2026-12-24): notes in `docs/re/` (index in its README). The `.seq` script format is decoded with a derived table of 331
    commands (`tbl/seq_ops.json`), all 56 non-empty scripts walk without an error and every Japanese string in them is accounted for
    (`tests/test_seq.py`). Text encoding, control codes, fonts, drawing path, pointers and free space are recorded. The survey of text
    drawn as graphics has 531 rows in 106 files (`docs/re/graphics-text.tsv`).
- **Next:** phase 2, a warp / debug tool in `tools/debug/` that reaches any scene, and savestates for the tour.
  - Start from `bossmenu.seq`, `stagesel.seq`, `stagesel0.seq`, `cell_test.seq`, `yam_test.seq` and `scene/scene.seq`: probably leftover
    debug menus (guess, not opened in game). A script loads another with commands `4.7` / `4.16`, so redirecting one load may be enough.
  - `tools/lua/trace.lua` with `tools/tracelog.py` logs every message drawn and the game's own debug prints. Exec hooks are slow:
    keep those runs short.
  - Stage unlocks need the save format (two copies, checksum), only sketched in `docs/re/files.md`.
  - Set phase 2's `check` in `docs/status.json` to the exact command before starting.
- **For later phases:**
  - Text insertion: append new strings at the end of the `.seq` file and repoint; never move code. A trial on `event.seq` grew it from
    55,572 to 73,092 bytes; not yet run in the emulator.
  - The 26 `talk_n_*` scripts are near copies: dedupe before translating.
  - Settle the 19 graphics readings marked `[?]` against the script text before drawing.
  - The `%` handling of the message formatter is read from code only: test it in the marker build.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking.
  - The four Download Play mini-game ROMs are signed. Default: leave them Japanese, because editing one makes a real DS refuse the
    download. Only the guest in a wireless game sees them.
  - Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by hand (unattended run).
