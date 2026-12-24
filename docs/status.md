# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started. Last build (2026-12-24): Japanese text with the English letters and code patches.
- **Done:**
  - Phase 0: hooks, guard, dump check, build and check commands, DeSmuME QA fork qa-5, xdelta3, boot route, rulings D1-D9.
  - Phase 1 (2026-12-24): notes in `docs/re/` (index in its README). The `.seq` script format is decoded with a derived table of 331
    commands (`tbl/seq_ops.json`), all 56 non-empty scripts walk without an error and every Japanese string in them is accounted for
    (`tests/test_seq.py`). Text encoding, control codes, fonts, drawing path, pointers and free space are recorded. The survey of text
    drawn as graphics has 531 rows in 106 files (`docs/re/graphics-text.tsv`).
  - Phase 2 (2026-12-24): `tools/debug/`. `warp.lua` reaches 101 scenes from a cold boot in a few hundred frames (every menu, chapter
    card, story talk, stage per player, result, retry, mini-game, ranking, error, ending; `scenes.tsv`), states and proof shots in
    `work/states/`. `view.py` shows any of the 1,676 distinct messages in the game's box. `save.py` edits saves (format in
    `docs/re/files.md`). How it works: `docs/re/flow.md`. All of it: `tools/phase2_check.py`. It skips finished parts, but any edit to `warp.lua` or `view.lua` makes the viewer
    show every message again (about 25 minutes), and two runs at once write over each other: start one, in the background.
  - Phase 3 (2026-12-24): `tests/test_rom.py`: the rebuild is byte-identical, and a grown `event.seq` leaves every other file, the ARM9
    and the header CRC intact. No text or graphics file is compressed or archived, so there is no compressor to prove.
  - Phase 4 (2026-12-24): `tools/script.py dump` writes `script/*.json`, 1,946 entries with speaker, stages and jp. Roundtrip and coverage
    in `tests/test_script.py`. Stage lines are deduped by speaker and text; `refs()` gives every place an entry goes back to.
  - Phase 5 (2026-12-24): `build.py` inserts the English of `script/` (`tools/insert.py`: strings appended to their `.seq` and repointed,
    ARM9 texts in place, code patches, halved letter wait) with our own proportional letters (`fonts/en11.txt`, 5.2 px average) in the
    message font. Box limits: `docs/boxes.tsv`, measured with `build.py --marker` (every text shows its id and fills its box). The
    original crashes on messages over 127 bytes (a leftover debug printf, now off): the limit is 247. All of it:
    `tools/phase5_check.py`, in the background: finished parts are skipped, two runs at once write over each other. Passed: 37 scenes,
    1,830 marker messages, 8,965 lines end inside their box.
- **Next:** phase 6 (translate). `[n]` is the line break in `script/`, so set `NEWLINE = "[n]"` when copying `batches.py`. Widths:
  `python tools/font.py --widths OUT.tsv`; limits per entry: its `box` field in `docs/boxes.tsv`, the smaller one if it has two;
  `tools/phase5_check.py --gate` checks every English line in pixels.
- **For later phases:**
  - Phase 6: put names to the speakers `mino`, `sasori`, `kuro`, `shira`, `hitoka`, `okubi`, `sanan` (`tbl/speakers.json`, faces in
    `file/ui/face`), then run the dump again. `unused` marks lines only in the leftover talk or in Tokine-alone stages: translate them
    last. That is a reading of the menus, not proven for `talk_n_1_9`.
  - Phase 6: the four mini-game rule texts share 1,184 bytes in the ARM9 (`HELP_POOL`), one takes at most 510.
  - Phase 6: the limits of the Download Play strings and the banner title are guesses: the DS menu draws them, the emulator can't show it.
  - Graphics: `ui21_obj_dn` holds 33 ranking titles, but the game hides 29 of them (`ranking.seq` 0x3FC, proven by flipping the flag:
    they then show). Only the four 結界術修行・改 ones (5, 10, 20, 50 questions) are seen: draw those first, the rest is optional.
  - Phase 6: `event.seq` from 0xCBE0 (11 lines) is a leftover no chapter reaches. The password screen and the sound test exist but
    the game's flow never opens them. Tokine alone (player 1) is not offered either: the menus have Yoshimori with Tokine, or Masamori.
  - Phase 8: `open_all` shows the first of seven unlock messages, `epilogue` one page of the credits: run them with `--var TAP=1
    --var STAY=1` or more frames to see the rest.
  - Settle the 19 graphics readings marked `[?]` against the script text before drawing.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking.
  - The four Download Play mini-game ROMs are signed. Default: leave them Japanese, because editing one makes a real DS refuse the
    download. Only the guest in a wireless game sees them.
  - Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by hand (unattended run).
