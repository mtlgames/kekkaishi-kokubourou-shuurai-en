# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/en11.txt` | drawn for this project | same as the repo | yes | all ASCII in `font12.NFTR`: messages, mini-game help, credits | - |

`python -X utf8 tools/font.py --png OUT` draws a sample. Average width in running text: 5.2 px a letter, space 4 px.
