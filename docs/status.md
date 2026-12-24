# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started. Last build (2026-12-24): all text and all live graphics in English, 48 scenes seen in the emulator.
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
  - Phase 6 (2026-12-24): all 1,946 entries in English, reviewed per batch and per chapter (four story rounds, all 8 chapters `ok`;
    Minors ticked or waived in `docs/polish.md`). Graphics: `tools/gfx.py` redraws the lettering from `gfx/*.tsv` (894 rows) at build
    time; `gfx/*.done` has one line per live survey row, done or `kept: reason`. `gfx/art/` holds changed pixels only (title logo,
    thank-you screens, door signs, floor plaques, credits logo; the last three groups come from `tools/gfx_signs.py`).
    All of it: `tools/phase6_check.py`; re-run it after any `glossary.md` edit (every row is enforced on dialogue; a graphics-only
    term that is also a common word gets a suffix, `持ち物 (menu label)`). In-game look: `tools/tour.py OUT SCENE ..` (last frame of many scenes on one sheet).
- **Next:** phase 7. Set its `check` in `docs/status.json` (lint, control codes, `phase5_check.py --gate`, `romdiff.py` allowed ranges,
  no `- [ ]` left in `docs/polish.md`). Then look at these, seen or reported while drawing:
  - Object banks that grew by over 100 tiles: `ui03_obj_dn` +384, `pro_up_obj` +320, `ui29_obj_dn` +292, `epi_obj` +176, `ui21_obj_dn`
    +160. The prologue, result, unlock and ranking scenes showed no damage; the epilogue cards after the credits were not seen.
  - Not seen in game yet: boss names (one chunk per kanji slot, Tsu/chi/gama), BATTLE START / OVER banners, map name banners, door signs
    and floor plaques, credits logo, thank-you screens, fight results of the mini-games.
  - Chapter 4's card title ends close to its closing bracket; "Go with Yoshimori & Tokine!" runs over the edge of its picture.
- **For later phases:**
  - The limits of the Download Play strings and the banner title are guesses: the DS menu draws them, the emulator can't show it.
  - Kept in Japanese: 29 ranking titles the game hides (`ranking.seq` 0x3FC), the password screen (never opened), wall calligraphy, box
    labels, the faint daruma, tiny marks in the sepia screenshots of the credits.
  - `event.seq` from 0xCBE0 (11 lines) is a leftover no chapter reaches. The password screen and the sound test exist but the game's flow
    never opens them. Tokine alone (player 1) is not offered either: the menus have Yoshimori with Tokine, or Masamori.
  - Phase 8: `open_all` shows the first of seven unlock messages, `epilogue` one page of the credits: run them with `--var TAP=1
    --var STAY=1` or more frames to see the rest.
  - `qa_gate.py` dates a verdict by when it first saw its text: two rounds with the same wording read as no current verdict. Name the
    round in the note.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking.
  - The four Download Play mini-game ROMs are signed. Default: leave them Japanese, because editing one makes a real DS refuse the
    download. Only the guest in a wireless game sees them.
  - Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by hand (unattended run).
