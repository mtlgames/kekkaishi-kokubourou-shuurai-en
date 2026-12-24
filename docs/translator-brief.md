# Translator brief - Kekkaishi: The Kokuboro Invasion (NDS, 2007)

You translate part of the Japanese script into English for a fan patch. It is a side-scrolling action game after the shonen manga
Kekkaishi: two teenagers trap monsters (ayakashi) in magic boxes at night in their school. Fast, funny, sometimes sad.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all
translation yourself; do not dispatch subagents, and don't machine-translate with a script. Read files over ~4 KB in parts (Read with
offset 1 and limit 200); a whole read of a big file, or long shell output, comes back cut.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match this voice.
2. `glossary.md` - binding names and terms (`build/terms_<batch>.txt` lists the rows a batch uses).
3. `docs/synopsis.md` - plot, who is who, late reveals. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. `[n]` is a line break of the Japanese layout, often in the middle of a word: join the lines
and translate the whole message. Lines are in file order; a story scene reads in sequence, stage barks (box `bubble`) mostly stand
alone. Some sentences run over two or three entries: make the pieces read in sequence.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`, no `[` or `]`.
**Write each message as one paragraph without `[n]`: the tool breaks the lines.** One exception: a message starting with a blank line
(`　[n]あと$d匹よ！`) keeps it: ` [n]$d left to go!` (space, `[n]`, text).
`$d` is a number the game fills in: keep it, never glue a suffix on it, and it can be 1 ("$d left!", not "$d enemies left").

## Limits
`story` 206 px x 4 lines (soft target 110 letters, hard limit about 150), `bubble` 90 px x 6 lines (soft target 70 letters, hard limit
about 95; no word over 16 letters, so stretch a scream to at most 14). Check a line with
`python -X utf8 tools/batches.py fit "text" --box bubble`, or `--id ID` for every rule.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Jokes must still land.
- Keep the speaker audible (the voice table). A line any speaker could have said is a mistake.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep the meaning and
  report `LONG: id`.
- Honorifics stay, hyphenated (Tokine-chan, Gen-kun). Given name first.
- Jutsu calls: 結！ "Ketsu!", 滅！ "Metsu!", 解！ "Kai!", 方位！ "Hoi!", 定礎！ "Joso!", 天穴！ "Tenketsu!". The reading in brackets
  （けつ！） is furigana: drop it. Stretched calls stretch: 結ぅぅ！！ "Ketsuuu!!".
- Thoughts in （） stay in round brackets, one pair per message.
- A line that Yoshimori and Tokine (or Madarao and Hakubi) both say in their own voice gets two different English lines.
- The same Japanese from the same speaker in a bubble and in a story scene gets the same English.
- `あと～匹` with a literal ～ (no number) = "a few left".
- 妖 is "ayakashi", never demon or monster. "Kekkai", never barrier.

## Consistency
Never edit `glossary.md` or anything in `tools/`. For a recurring name or term not in the glossary, pick a form, use it, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
