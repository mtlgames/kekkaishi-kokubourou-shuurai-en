# Visual-QA reviewer brief - Kekkaishi: The Kokuboro Invasion (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Sheets
- Scene sheets (`work/qa/tour/*.png`): one or two moments of a scene, at double size, a pink line between them. Each moment is both
  DS screens: the top screen above, the touch screen below. The original's sheet is the same moment (animations may differ by some frames).
- Message sheets (`work/qa/tour/talk/*.png`): only the cut-out message boxes, a different message in each. No original beside them.

## Judge
An `issue` is any of:
- Japanese still visible (decoration listed below is fine);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its button, a label, a title;
- garbage tiles, wrong or missing glyphs, stray pixels across letters, pieces of the old Japanese lettering beside the English;
- letters you can't make out at double size, or a letter that reads as another one;
- broken line breaks: a word split mid-line, a one-word last line where the line before had room to share;
- an empty box or plate where the original has text;
- a cursor, icon or number covering a letter; two labels running into each other; text left over from the previous screen;
- a plate, frame or picture damaged where the original's is whole;
- a name or term that differs from the glossary; a misspelt word; a label whose English does not fit what the screen is for.

A defect that repeats across sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is never a reason
for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a banner still flying in, a black or white screen between two scenes;
- a different animation frame, enemy or background position than in the original's sheet;
- anything identical in the original's sheet;
- kept Japanese (owner's ruling): calligraphy on walls and hangings, blurred posters and box labels, the faint daruma, the round
  one-kanji crests on clothes and barriers, tiny marks inside the sepia pictures of the credits;
- the password screen (scene `password`) stays Japanese: the game never opens it;
- the diamond plaques on the stair walls of the Kokuboro castle give the floor as a digit (壱, 弐, 参 in the original);
- ranks are a bare digit without a word after it, so the place of 位 is empty (on `c_mg1up` sheets no digit is up either); units are "min." and "sec.";
- the debug-like jump of the tour itself: a scene may start without the screen before it;
- the message sheets show every message with the portrait of one fixed character: the speaker's picture never matches, that is the viewer;
- `$d` numbers show as 0 in the message sheets; the messages "0 left to go!" / "0 more to go!" / "Still got 0 left!" start on the
  second line in the original too;
- the text's position in its bubble is fixed; a letter one or two pixels from the frame is fine as long as it can be told from it;
- boss name cards stack the name in two or three hyphenated pieces ("Rai-" / "zo"), one per kanji of the original's upright name;
- "Yes" under an error notice: the original says はい there too, and the same button sprite answers the game's real questions;
- the tennis club's fence sign has four 16-pixel plates: "TE NN IS !!" (部, "club", does not fit);
- the gauge at the lower left of a stage pulses between green and pale mint in both ROMs: the two halves catch other frames;
- the English and the original half may be a step apart in a menu (a dialog open in one, not yet in the other): the next sheet has it;
- `c_banner`, `c_start` and `c_startb` sheets put rare sprite pieces on a scene by hand: a lone "BAT" or half a banner is that;
- the title's small slanted "The Kokuboro Invasion" is one frame of the logo flying in; the settled one is on the next tiles;
- the dark tuft over "Start" in Kekkai Combination is an ivy on the building behind it;
- letters of "Stage Clear!" cut off square only while they are still zooming in: the DS clips an enlarged sprite. Settled letters must be whole;
- the cast list of the credits scrolls over the character art: full names are the owner's ruling, and they are clear before and after;
- "to join" sits indented on the second line of "Waiting for players", like the original's 待っています, so that the moving dots follow it;
- "Ten" meets the start of the black brush stroke, and the greyed "Metsu" is pale grey on grey: 天 and 滅 do the same in the original;
- the top of red-to-yellow lettering is dark red on black ("Fight Alone!"), the original's colours; every letter and dot is there;
- "0 left, huh!" and "0 left, hm?" start on the second line like the other "0 left" messages above;
- the name on a place plate fades in: pale beige letters on it are that moment, in the original's sheet too. Long names use a smaller face or two lines;
- "Question" under the counter of Kekkai Training Plus: the number is a sprite of its own above it, as in 1問目, and the word ends at the
  screen edge because the original's circle does;
- the brush face's capital K is hardly taller than its small letters; it is an `issue` only where it reads as another letter;
- short lines broken early on purpose at a pause ("But..." alone on a line of a dramatic message).

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which half, which screen, which text, what is wrong).
