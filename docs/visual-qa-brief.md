# Visual-QA reviewer brief - Bomberman B-Daman

You review sheets from the English build's QA tour and give each one a verdict. Read-only on everything except your one
verdict file: no edits to the repo, no git, no subagents.

`python tools/qa.py review` sends the part from "## Judge" on, with the glossary, to the review agent. Each image is the
English build on the left and the original Japanese ROM on the right, at the same frame. Ids:
- a scene name (`options`, `cert_3`, `demo_57`, `part_2_1`): one shot after a warp;
- `<flow>_<nn>` (`battle_02`, `normal_05`): up to nine frames of a playthrough, left to right and then down;
- an image without a right half: a stress save with the longest names and highest scores, which the original can't load.

## Judge
All text in this game is drawn into its artwork, so faults look like broken pictures as often as like broken text.

An `issue` is any of:
- Japanese still visible in the English half (kana or kanji, or pieces of them beside or under the English);
- text overflowing its box or bubble, clipped, touching or crossing a frame, or running off screen;
- text off-centre where the original centres it: an option beside its cursor, a label, a bubble;
- garbage tiles, wrong or missing glyphs, stray pixels across or beside letters;
- a hole or a wiped patch in the artwork where the original has art;
- a word split over two lines, a sentence that stops halfway, words that run together or have a wide gap inside a sentence;
- an empty box where the original has text;
- a cursor or icon covering a letter; two choices joined on one line; text left over from the previous screen;
- a name, rank or term that differs from the glossary, a spelling mistake, or English that does not fit what the screen shows.

A defect that repeats across sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is never
a reason for `ok`: say what you see and let the controller weigh it.

Not bugs, `ok`:
- a fade, a mosaic or a black frame between two screens, and blocks of colour during a mosaic;
- anything identical in the original's half: broken sprites on the `victory_2p`, `victory_3p` and `victory_4p` scenes (a warp
  skips the player setup), English the game had already (PERFECT!, HURRY UP!, VICTORY, SCORE BOARD, TIME, DATA CLEAR);
- balls, sprites and scores that differ between the halves of a playthrough: the two runs can drift apart, so a screen may
  show a few frames earlier or later, or be another moment of the same flow;
- "pts" in the score tables: the cell is 16 pixels wide;
- name entry: the original has three pages of kana and Latin letters and names of 4 wide letters; the English has one page and
  names of 8 narrow letters;
- staff roll: names are romanized, the lines sit where the original's do, and lines at the top or bottom edge are scrolling;
- `view_09_19`, `view_0A_19`, `view_45_07` and `view_B0_0B`: labels drawn over another screen by a debug tool. The game never
  shows the first three, so judge only whether the label itself is English and whole, not what it covers;
- ending: each bomb carries one letter, and the letters change size;
- "0 -      0" on the duel screen: the gap holds scores of four digits;
- the blue wallpaper of the menus with bombs, heads and names drawn over each other: a phase of its animation, also in the
  original;
- the host's pointer stick over the ends of the tutorial lines, and his hair or raised hand over the end of "Strategy" on the
  yellow banner: both cover the Japanese at the same place;
- Yes and No a little left of the middle: each word stands right after the place of its cursor, which the game sets;
- "Don't Save" that fills its button, and the red JBA stamp close to the end of a long comment on the certificate: there is no
  more room, and the stamp lies over the signature in the original;
- "1 points" on `files_low`: an edited save. Real scores are multiples of 5;
- "ALL JAPAN B-DAMAN ASSOCIATION" under the JBA logo with narrow gaps, and the stage banners close below it: original art and
  places;
- "100 points" after a stage a little right of the middle: the number stands where the original has it, also right of the middle;
- the stray piece of text over "Left/Right:" on `view_B0_0B`, and the garbled third line of `view_0A_19`: the record viewer draws
  one record over another there; the game doesn't;
- "pts" that is too small to read in a sheet of nine frames: the `level_*` scenes show it larger;
- the small lettering on the four walls of the battle arena: "BOMBERMAN B-DAMAN" in the original's own art (checked at full
  size);
- text too small to judge in a sheet of nine frames of a playthrough: compare it with the scene of the same screen
  (`com_level`, `battle_*`, `rules`, ..), and call it an issue only if you see a fault, not because of the scale.

## Verdicts
One line per id in the chunk: `id<TAB>ok|issue<TAB>what and where` (for an issue: which frame, which text, what is wrong).
