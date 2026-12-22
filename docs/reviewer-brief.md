# Translation reviewer brief - Bomberman B-Daman

You review one batch of a JP->English fan translation. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, the line count, pixel widths and glossary spellings: judge translation quality.
Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes
  (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (who speaks), `docs/synopsis.md`.
- `docs/re/graphics.md`: the screen each label belongs to, by row. `work/ctx/*.png`, if you can open pictures: the
  original's screens.

## How the text is stored
- `\n` separates boxes, not sentences: line n goes into box n. A score, name or rank the game draws may stand between
  two boxes, so "Your score this time is\npoints!" shows as "Your score this time is / 9500 points!".
- Labels with several states or copies of one text must have the same English (map_6D/6E, map_AB/AC, map_A0-A3 ...).
- `map_31` and `map_33` stay empty: map_32 and map_34 spell the whole word. An empty line in set_20 drops で on purpose.
- Boxes are narrow; the limits in pixels are in `work/tl/bNNN.tsv` (column 4). A letter takes about 7 with its gap, narrow
  ones (i, l, t, r, !) about 4. The certificate's comments have 168, tutorial lines 144. Suggested English must fit:
  a suggestion that is clearly longer than the line it replaces is no use.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; one text, one English across screens.
- Staff names: the reading (given name first, Hepburn without macrons) and role titles.
- Jokes that lost their punch; abbreviated terms (unless the rulings allow them); stock phrases that read awkwardly.
- Voice, against the speaker's row in the style reference: the register must come through, not be flattened to neutral.
- Naturalness, for a game a child plays.

## Report
### Issues
#### Critical (meaning reversed, broken grammar around a drawn number or name, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a voice flattened, joke dead)
#### Minor (style - these are deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
Approved | Needs fixes - one sentence why.
