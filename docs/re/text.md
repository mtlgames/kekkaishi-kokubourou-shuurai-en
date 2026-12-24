# Text

## Encoding and control codes (verified: every string decodes as cp932, see `tests/test_seq.py`)

Shift-JIS, zero-terminated. Single-byte ASCII works everywhere text is drawn. Codes:

| Code | Meaning | Where |
|---|---|---|
| `0A` | line break | everywhere |
| `$d` | the number in the message's second operand, clamped to 0-999 | `c.3` messages only (`0x2050B38`) |
| `%` | the string is the format argument of a `vsprintf` (`0x2050A18`, `0x2050AA4`): write `%%` (read in the code, not tried in game) | messages |

Furigana are written inline in full-width brackets, often on a line of their own: they disappear in English.

## Where text lives (verified: no Japanese string in any script is unaccounted for)

| Text | Place | Pointer | Amount |
|---|---|---|---|
| Story events | `file/seq/event.seq`, between the code | `5.0 v13, offset` then `c.3 v12 v13` | 222 references |
| Stage speech bubbles | `file/seq/talk_n_<0-2>_<1-9>.seq` (26 files) | `5.0 v23, offset` then `c.3 v17 v23` | ~17,400 references |
| both, distinct strings | | | 1,671 strings with the few others, 26,000 characters; `script/` keys the stage lines by speaker and string |
| Staff credits | `file/seq/epilogue.seq` | table 0x2BD0-0x3018 of `(x, offset)`, offset 0 = blank line; the x centres each line, so it must be recomputed | 100 lines |
| Mini-game help | ARM9 `0x20F4114`, `0x20F4234`, `0x20F435C`, `0x20F4488` | one literal each at `0x20378E8`, `0x20378E4`, `0x20378DC`, `0x20378E0` | slots of 288, 296, 300, 300 bytes; buffer 0x1FF |
| Download Play list (UTF-16LE): 5 equal titles, 5 descriptions (the last one is the co-op boss rush) | ARM9 `0x20C84A4`-`0x20C8693` | registry structures `0x20C32A4`/`A8`, `0x20C32E0`/`E4`, `0x20C331C`/`20`, `0x20C3358`/`5C`, `0x20C3394`/`98` | slots of 36 bytes (titles) and 62-78 bytes; the SDK takes 47 and 95 characters |
| ROM banner title (UTF-16LE, 6 languages, all Japanese) | banner, version 1, 0x240 + 0x100 each | none | 127 characters |
| Password alphabet | `file/seq/pass.seq` 0x15B0, 58 kana x 4 bytes | `5.c` | compared by code, not drawn as text |

Not text: about 90 debug prints in the ARM9, the inline log strings of the scripts, `4.c/4.d` debug screen prints, the sprite
label names in `.NCER/.NANR/.h` files. The debug printf `0x206AFB4` still gets called: `tools/lua/trace.lua` logs it.

`epilogue.seq` 0x3480 and 0x3490 are two company names the credits table never points at.

## Extracted text (verified: `tests/test_script.py`)

`tools/script.py dump` writes `script/*.json` (format in its docstring): 1,946 entries, 33,607 characters. `refs()` lists all
~17,700 pointers with their entry id. Every string roundtrips, and no Japanese in the ARM9 or the 12 overlays is left over
except debug prints. The Download Play ROMs are not extracted.

Speaker of a message: the last `5.0 v14, n` (`event.seq`) or `5.0 v24, n` (`talk_n_*`) before it, also passed to `c.4 n`.
`n` is the second word of the face table at ARM9 `0x20C6B68` (28-byte records: side, person, expression, .., face file at +0x14).
The expression is `c.c n` (`v15` / `v25`). Names: `tbl/speakers.json`; the lower-case ones are only the face file's name.

## Passwords (verified by decoding, `tests/test_seq.py`)

Three passwords of up to 10 characters at 0x3D0, 0x8D0 and 0xDB0 (table at 0x3C0): Shift-JIS kana xor 0xF79A, ended by 0xF79A.
They are ひげん, うんざん, こうりん (voicing marks are separate keys). The keyboard is a picture (`ui/ui_pass`), so it can become
an English one if the alphabet table, the passwords and the picture change together.

## Drawing

- Message: `c.3` -> `0x202C0D0` -> `0x202BA50` stores it in a two-slot structure (pointer at `0x21163EC`, stride 0x224: active
  string at +0x20, waiting string at +0x12C) -> `0x2031C88(slot, 0, x, y, string)` -> typewriter `0x2031F08` -> SDK text canvas
  drawn into 16-colour sprites sized from the measured text (`0x204FFD4`, `0x204F9D0`). Verified live with the trace.
- **Longest message: 247 bytes** (the waiting slot is 0xF8 bytes; `$d` expansion also stops at 255 characters), but only with the
  debug printf `0x206AFB4` switched off: it formats every message into 128 bytes of stack, so the original crashes over 127 bytes
  (verified: a 200-byte message kills the game right after that print, and shows once the function returns at once).
- Origins: tables at `0x20C3254` (x: story, story, right bubble, left bubble) and `0x20C3264` (y, same order). The original has x 28,
  28, 145, 18 and y 126, 126, 27, 27; the English build moves them (`tools/insert.py` PATCHES).
- Which box: halfword `0x21163E8` = 0 story box, 1 bubbles. A stage script switches with `c.13` (story box) and `c.14` (bubbles), so
  every message between the two gets the story box: `script.story_box()`, the `box` field in `script/`. In a bubble the speaker's
  side (first word of the face record) picks left (3) or right (1, 2). Verified in the marker build.
- Letter and line gap come on top of the font: 1 and 3 px for messages (`0x2032170`-`0x20321A4`, main and sub screen), 1 and 4 px for
  the mini-game help (`0x2037768`), 0 and the line height for the credits. The English build uses letter gap 0 and line gap 2 for
  messages.
- Typing speed: `c.b n` = n frames between letters, once per script, 4 in the original, 2 in the English build.
- Credits, mini-game help and lobby names: `text_task` (`0x20B8E68` create, `0x20B9014` set text, `0x20B9184` gaps), glyph by glyph,
  x += glyph advance, `0A` = new line, at most 0x1FE bytes.
- Both paths take the advance from the font, so proportional English needs only new widths and glyphs in the NFTR.
- Box sizes and limits: `docs/boxes.tsv`.

## Fonts (`tools/nftr.py FONT --png OUT`)

| File | Cell | ASCII advance in the original | Used by |
|---|---|---|---|
| `file/obj/font/font12.NFTR` | 11x11, 1 bpp, line 11 | 12 px (fixed) | messages, help, credits (verified in game); English letters: `fonts/en11.txt` |
| `file/obj/font/font.NFTR` | 9x9, 1 bpp, line 9 | 5 px (fixed) | not seen yet |

Both: Shift-JIS maps, 7,111 glyphs, all ASCII present, widths per glyph. Font table at `0x20F560C`, loader `0x204F7C8`.
