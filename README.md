# Kekkaishi: Kokubourou Shuurai English translation

Unofficial English fan translation of **Kekkaishi: Kokubourou Shuurai** (Nintendo DS, Namco Bandai Games, 2008): the
source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story, stage talk, speech bubbles, tutorials (both sides: Yoshimori with Tokine, Masamori) | Translated |
| Menus, mini-games, challenge and ranking screens, save and error messages | Translated |
| Graphics with text: title logo, chapter cards, name cards, banners, signs, buttons | Translated |
| Credits | Translated |
| Calligraphy and unreadable small print in the backgrounds | Japanese: decoration |
| Download Play, second DS: the list entry | Translated |
| Download Play, second DS: the mini-game it receives | Japanese: these programs are signed, a changed one would not start |
| Shouts and voice clips | Japanese audio, no subtitles |

Every scene was checked in the emulator (DeSmuME); nothing was tested on a real console. Known issues: none, see
[Issues](../../issues).

## Apply the patch

Base ROM: `Kekkaishi - Kokubourou Shuurai (Japan).nds`, 67,108,864 bytes, CRC32 `94CFCAF3`,
MD5 `967f8f4e3eee6fd0019fab83da7c8ea0`, SHA-1 `021f33288b1a0478c65123310ceea4b662a1393d`.

Apply the `.xdelta` file with [Delta Patcher](https://www.romhacking.net/utilities/704/) or `xdelta3 -d -s original.nds
patch.xdelta patched.nds`, then start the game from power-on (old savestates show wrong text). The zip's README has the
numbers of the patched ROM.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/kekkaishi-kokubourou-shuurai-en
cd kekkaishi-kokubourou-shuurai-en
pip install ndspy numpy pillow pytest
# copy your dump to: rom/Kekkaishi - Kokubourou Shuurai (Japan).nds
#   (67,108,864 bytes, SHA-1 021f33288b1a0478c65123310ceea4b662a1393d; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/kekkaishi_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Namco Bandai Games' and is included only so
the translation can be checked against it. Kekkaishi: Kokubourou Shuurai is (c) Yellow Tanabe / Shogakukan, Yomiuri TV,
Sunrise and Namco Bandai Games; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
