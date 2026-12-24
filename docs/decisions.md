# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-24 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer. |
| D2 | 2026-12-24 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-24 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-24 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms; engine work before shortening. |
| D5 | 2026-12-24 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original logo stays only if there is no official English version. |
| D6 | 2026-12-24 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-24 | Existing saves or savestates | supply, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-24 | Review agent | `agent:model:effort` | `claude:claude-opus-5-6:high`, run with `review_agent.py` (set by the harness, wins over any other value). |
| D9 | 2026-12-24 | Publishing | release now, stop at the zip | Never run `gh release create` or change the repo's visibility; stop at a built, verified release zip. |
| D10 | 2026-12-24 | Title | Kokubourou, Kokuboro | Kekkaishi: The Kokuboro Invasion; "Kokuboro" is the official spelling (default under D2, owner may change it). |
| D11 | 2026-12-24 | Decoration nobody reads | redraw all, keep | Kept: wall calligraphy, blurred box labels, the faint daruma. Page arrows 左 / 右 say L / R: a word does not fit. The sharp みかん box in `map_n03a` is not decoration: it says Oranges. |
| D12 | 2026-12-24 | Ranks after a drawn digit (位) | place, No., nothing | Nothing: a column of 1-5 reads as a ranking, and a word after the digit gives "1place". Agent's default, owner may change it. |
| D13 | 2026-12-24 | Units after a drawn number (分, 秒) | minutes / seconds, min. / sec. | "min." and "sec." everywhere, the one exception to D4: there are 26-30 px between the digits. Agent's default, owner may change it. |
