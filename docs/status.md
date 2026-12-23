# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Last build: identity build, byte-identical to the dump (2026-12-24).
- **Done:** phase 0: hooks, guard, dump check, build and check commands, DeSmuME QA fork qa-5, xdelta3, boot route, rulings
  D1-D9.
- **Next:** phase 1. Head start from setup (seen in the files, nothing decoded or proven yet):
  - Game code YQ2J, 64 MiB, 2804 named files under `file/`, 12 ARM9 overlays all loading at 0x215ACA0, ARM9 and overlays
    uncompressed. Graphics are plain Nitro files (NCLR/NCGR/NCER/NANR/NSCR, plus `.nsc`), fonts are
    `file/obj/font/font.NFTR` and `font12.NFTR`.
  - Text: zero-terminated Shift-JIS inside the 58 `.seq` scripts (`file/seq/*.seq`, `file/scene/scene.seq`), which look like
    bytecode of 32-bit words with absolute offsets (guess), so longer text means relocating. Many strings there are debug log
    lines, not shown text. The 26 `talk_n_<0-2>_<1-9>.seq` hold ~1000 strings each and look like near copies: dedupe.
    `event.seq` (~330 strings) is the likely story script. The ARM9 has ~90 more strings, mostly debug prints.
  - Possible leftover debug tools for phase 2: `bossmenu.seq`, `cell_test.seq`, `yam_test.seq`, `stagesel.seq`, `scene.seq`.
  - `file/mb/kds_mg1-4.srl` are Download Play mini-game ROMs with their own text; check their signature before editing.
  - Text drawn as graphics seen so far: title logo, touch prompt, New Game / Continue, main menu buttons (Story, Mini-Game,
    Challenge Mode, Score Attack, Option, Back), the scroll banner lines.
  - `tools/routes/boot.txt`: logos, title, start menu, main menu. On the main menu, Story is at about t128,24.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by
  hand (unattended run).
