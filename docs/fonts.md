# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/en11.txt` | drawn for this project | same as the repo | yes | all ASCII in `font12.NFTR`: messages, mini-game help, credits | - |
| `fonts/Knewave-Regular.ttf` | Google Fonts, 1.001, (c) 2010 Tyler Finck | SIL OFL 1.1 (`fonts/OFL-knewave.txt`) | yes | brush lettering drawn as graphics (`tools/gfx.py`) | - |
| `fonts/LilitaOne-Regular.ttf` | Google Fonts, 1.002, (c) 2011 Juan Montoreano | SIL OFL 1.1 (`fonts/OFL-lilitaone.txt`) | yes | labels drawn as graphics | - |
| `fonts/Boogaloo-Regular.ttf` | Google Fonts, 1.002, (c) 2011 John Vargas Beltrán | SIL OFL 1.1 (`fonts/OFL-boogaloo.txt`) | yes | narrow labels drawn as graphics | - |

`python -X utf8 tools/font.py --png OUT` draws a sample. Average width in running text: 5.2 px a letter, space 4 px.
