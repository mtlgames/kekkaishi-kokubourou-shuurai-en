# Bugs

Playtest reports on the release candidate (December 2026), both sides, all eight chapters. A ticked line says how it was fixed or why
it stays. Sessions with every step: `work/playtest/` (local).

- [x] blocker - main menu with Score Attack unlocked: taps on Options and Back opened Score Attack - fixed: the redraw had recomputed the
  bounding rect of the button cells, which the game uses as touch area; `tools/gfx.py` now leaves it alone, a test in
  `tests/test_redraw.py` compares every one with the original
- [x] text - place signs "Back Courtyard" and "High School" covered the diamonds of the plank - fixed: narrow font (`gfx/maps.tsv`)
- [x] wording - the tap prompt was "TAP" in one place, "Tap" in another - fixed: "TAP" everywhere; six of the balloons had also lost
  their right border, whole again
- [x] wording - level-up box said "Health" and "Number of Kekkai", the Status screen "Life" and "Max Kekkai" - fixed (`gfx/result.tsv`)
- [x] wording - end of a mini-game round asked "Continue this game?" - fixed: "Keep playing?" (`gfx/stage.tsv`)
- [x] wording - lines that open with a lone "!" (`event:1520`, `talk_n_0_2:2d3cc`, `talk_n_0_3:2d428` and others) - fixed: "Ah!", "Huh!?"
- [x] wording - `event:39c8`, ellipsis in the middle of a clause - fixed
- [x] wording - `talk_n_0_1:2da9c`, who names the item - fixed
- [x] wording - `talk_n_0_1:18c80`, "they" pointed to nothing - fixed: "ayakashi"
- [x] wording - `talk_n_0_4:2fa5c` and `talk_n_0_4:30230`, stiff lines of Hakubi - fixed
- [x] wording - Yoshimori's tutorial plays in Masamori's first stage, with L as the Pole Kekkai - stays: the original does the same
- [x] wording - `talk_n_2_1:90c4` shows Yoshimori's portrait in Masamori's fight - stays: the original's own speaker tag
- [x] wording - `talk_n_0_1:2befc`, Madarao speaks after Masamori's fights - stays: the original's script lists it for his stages
- [x] wording - `event:68a8`, a sentence goes on in the next box without a leading "..." - stays: the box before ends in "but...", it reads
  on
- [x] results screen: "Total Tenketsu Points" lower than "Total Earned" - only after the playtest cheat; after real wins the sums are right
- [x] chapter 8 won with the playtest cheat goes to an unused talk and a black screen - not a bug of the translation: the Japanese ROM does
  the same. The cheat skips the "story finished" bit the boss script sets; with it set the build goes on from Kaguro to the results,
  the credits, the unlock message, the logo, the title and the save menu
