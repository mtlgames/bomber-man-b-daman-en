# Story reviewer brief - Bomberman B-Daman

You read one chapter of a JP->English fan translation straight through, in the order a player meets it, judging what
per-batch review (single lines) can't see. The game has no plot: a "chapter" is a run of screens (docs/synopsis.md).
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every label of the chapter, `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in passes
  (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`.
- `docs/synopsis.md`, `docs/style-reference.md` (voice per speaker), `glossary.md` (rulings at the top).
- `docs/reviewer-brief.md` §How the text is stored: what `\n`, repeated and empty labels mean, and the pixel limits.
- `docs/re/graphics.md`: the screen of each label.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; a sentence over two bubbles reads on; questions fit their answers.
- Voice: each speaker sounds like the same person throughout and matches the style reference. Name the line that drifts.
- Consistency: the same thing has the same name on every screen; labels on one screen match each other's form.
- Emotion: cheers and jokes are as strong as the Japanese.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, one thing with two names, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
