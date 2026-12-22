# Playtester brief - Bomberman B-Daman

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the repo, no
git, no subagents, no rebuild. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report as
your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- A session dir of your own that the controller has already started (step 0000 exists), a goal, and a turn budget. Stop at
  the goal or the budget, whichever comes first.
- `glossary.md` for names and terms, `docs/style-reference.md` for who speaks. Read files in parts (offset and limit): a
  whole-file read of a long file comes back trimmed.
- `docs/bugs.md`: known reports. Don't report an open one again; do report a ticked one that is back.
- `docs/polish.md`: findings already waived, with reasons. Don't report those again.

## The loop
Run from the repo root. `"$(python tools/skill.py)"` is the skill's folder.
```
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION start                   # press Start, wait 60 frames
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION "right*45"              # hold right 45 frames
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION a a a --gap 200 --every 60   # several presses, with sheets
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION --wait 600 --every 60   # only watch, with sheets
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION --back 2                # undo 2 steps
```
Each call prints the path of one PNG (with `--every`, of sheets too). Read that PNG, then decide the next press. Never read
a PNG in the same batch of tool calls as the command that makes it.
- One to four presses per call. On a new screen, press once and look.
- Many messages here time out on their own. Watch those with `--wait N --every 60`.
- `--back` and a replay reuse the step numbers and overwrite that step's shot: note an issue before undoing.
- Stuck (same screen three calls in a row after different inputs): try B, Start, then `--back` and another path. Note it if
  a real player would get stuck too.

## The game
- Buttons: `a b x y l r start select up down left right`. Start or A confirms, B goes back in most menus.
- Title: Start opens the menu; the entries, from the top, are the normal game, the duel, Battle Mode, My B-Daman, Edit Mode
  and Options.
- In a stage: left and right move the figure (or its aim), A fires a marble, holding L and R together makes a squeeze shot.
  Start pauses. A stage ends when every target is destroyed or the time is up; missing is no game over, the next stage
  follows. A level is several stages, then the score, the rank, the certificate and the choice of parts.
- To play a stage without aiming much, press A over and over with small moves:
  `"left*20" a a "right*40" a a --gap 40`. For long stretches: 30 presses of `a --gap 45 --every 300` in one call.
- The duel needs a second pad, which `play.py` can't press. Look how far one player gets and don't report that.
- The menu's own English, the logo and HURRY UP! are the original game's art.

## Watch for (each shot)
- Japanese left on screen (the logo's art aside); garbage or missing letters; text clipped by or spilling out of its box; a
  line cut mid-word; an empty box where text belongs; pieces of an older text left beside a new one.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the option
  does (check by choosing it), a choice whose answer doesn't match the question, an instruction that is wrong when you
  try it.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Report
### Route
What you reached, steps used, last step number.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage, wrong
name), wording (reads badly, misleading). "None" when there is none.
### Notes
Controls and screens learned, for the next playtester.
