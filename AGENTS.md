# Kekkaishi: Kokubourou Shuurai (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 build.py`        -> build/kekkaishi_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests; add `batches.py check` in phase 6; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kekkaishi_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Setup:    `python -X utf8 tools/phase0_check.py` (doctor.py + smoke, no shell substitution)
- Warp:     `emu.py ROM --out DIR --script tools/debug/warp.lua --var "SCENE='event_s3'" --frames 9000 --shot-every 60 --sheet` (scenes: `tools/debug/scenes.tsv`; all of them, saves and viewer: `tools/phase2_check.py`); never ask the user to play to a scene
- Strings:  `python -X utf8 tools/debug/view.py ROM --out DIR --ids event:7f4` (any message in the game's box; `--list`). Saves: `tools/debug/save.py`
- Extract:  `python -X utf8 tools/script.py dump` (safe to re-run: keeps the English)
- Release:  `python -X utf8 tools/release.py` (not built yet, phase 9); never publish without the user

## Paths
- Original ROM: `rom/Kekkaishi - Kokubourou Shuurai (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (qa-5, `fetch_emu.py desmume`; gitignored; URL in its `SOURCE.txt`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Load the ROM with `build.load()`, never bare ndspy: it keeps the original file order, which the byte-identical rebuild needs.
- Emulator slots are shared with the other projects on this machine: run emulator jobs in the background, never raise `EMU_SLOTS` or stop another project's emulator.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
