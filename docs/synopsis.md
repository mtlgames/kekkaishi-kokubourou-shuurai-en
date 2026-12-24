# Synopsis

For translators and story reviewers. The game retells the Kokuboro arc of the manga in 8 chapters. Written from the extracted
script. `scripts:` lines feed `batches.py chapters`: `FILE@FROM-TO` takes the entries of a file whose id offset (hex) is in that range.

## Who is who
- **Yoshimori Sumimura** (14, he) and **Tokine Yukimura** (16, she): heirs of two feuding kekkaishi families. Every night they guard
  Karasumori Academy, built on land that makes ayakashi stronger. He once let her get badly hurt and fights so that nobody gets hurt again.
- **Madarao** (his) and **Hakubi** (hers): 400-year-old dog spirits who smell out ayakashi. Avoid pronouns for Madarao.
- **Shigemori** (Yoshimori's grandfather), **Tokiko** (Tokine's grandmother), **Masamori** (his brother, 21, without the heir's mark,
  chief of the Night Troops of the Shadow Organization; his partner is the shadow carp **Kurohime**).
- **Gen Shishio** (he): ayakashi-majiri of the Night Troops, sent as the kekkaishi's assistant. Curt, lonely. His instructor is
  **Atora Hanashima** (she), who tames ayakashi beasts (**Raizo**). He hurt his own sister once and never apologised.
- **Kokuboro**: ayakashi organisation in a castle in another world. The **Princess** (a great fox, dying, bored), **Byaku** (her
  steward, controlled, loves her without saying so), **Gagin** (loud fire warrior), **Sanan**, and **Kaguro**, who wears a human skin
  ("Kaguro (disguised)") until chapter 8, then shows his bandaged self. He was human once: that is said only in the last fight.

## Late reveals: don't give them away early
- The dark-haired man on the roof (speaker "Kaguro (disguised)") gives no name until chapter 5; before that, only "he" / "that guy".
- In chapter 8 another ayakashi wears the same skin: Yoshimori notices he is not Kaguro.
- Gen dies in chapter 7, stabbed from behind by Kaguro. Yoshimori's anger in chapter 8 is about him.
- Yoshimori's plan to seal Karasumori forever is a secret he tells Masamori in chapter 1 and Tokine only in chapter 3.

## Plot
1. Yoshimori and Tokine race for one ayakashi; she wins. Shigemori scolds him. The winter cherry draws ayakashi. Tutorial stage.
2. A giant toad and its larvae stink up the school (both dogs collapse). Masamori comes home, finishes off the scorpion ayakashi, and
   mocks his brother. Yoshimori says he will seal Karasumori.
3. Three white siblings (Shirahago) attack Tokine. A man watches from the roof and escapes: human outside, ayakashi inside.
4. Gen arrives and is hostile to Yoshimori. Hakubi explains ayakashi-majiri. The head in the wheel says the kekkaishi have a price on
   their heads. The three beat it together.
5. Four officers of Kokuboro demand Karasumori. Yoshimori refuses.
6. Atora trains the three in teamwork: catch Raizo.
7. Kokuboro attacks with the Princess in the cloud. Gen and Yoshimori beat Gagin; Kaguro stabs Gen, who dies satisfied. They retreat.
8. Yoshimori lets himself be taken to the castle, Tokine follows. He meets the Princess, then beats Kaguro. The castle falls; Masamori and
   Shigemori bring them home. Byaku and the Princess die together.

## Opening and home scenes
All cut scenes between stages, chapter 1 to 8 in order.
scripts: event.json@0-cbdf

## Stage barks
Shown in a small bubble while playing: short, quick to read. `$d` is a number. Order is not a conversation, except inside a boss tip.
scripts: talk_n_0_1.json@0-18000 talk_n_0_9.json@0-23000

## Boss scenes
In story order, chapters 1 to 8. Ranges start a new scene.
scripts: talk_n_0_1.json@18001-2b200

## Stages one to four
scripts: talk_n_0_1.json@2b201-fffff talk_n_0_2.json talk_n_0_3.json talk_n_0_4.json

## Stages five to eight
scripts: talk_n_0_5.json talk_n_0_6.json talk_n_0_7.json talk_n_0_8.json talk_n_0_9.json@23001-fffff

## Masamori stages
Masamori alone, with Kurohime silent at his side: he answers her as if she had spoken.
scripts: talk_n_2_1.json

## System texts
Mini-game rules, Download Play list, banner, credits.
scripts: arm9.json banner.json credits.json

## Leftovers
No player sees these: Tokine alone, and a talk no chapter reaches.
scripts: event.json@cbe0-fffff talk_n_1_1.json talk_n_1_9.json
