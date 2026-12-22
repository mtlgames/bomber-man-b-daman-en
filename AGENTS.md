# Bomberman B-Daman (SNES) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` (once per clone; the pre-commit hook runs the check). Emulator and tools: `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" mesen --version qa-3` (also `asar --version v1.91`, `flips --version v198`), then copy `tools/emu-config/mesen-settings.json` to `tools/mesen/settings.json`
- Build:    `python -X utf8 build.py`        -> build/bdaman_en.sfc (checks the dump against `rom.sha1` first); `--marker` -> build/bdaman_marker.sfc, every box filled to its width with its label's id
- Boxes:    `python -X utf8 tools/boxcheck.py [--write|--keep]` (width gate: tours the marker build, finds every box in the shots, checks `docs/boxes.tsv` and the English; ~90 s). Box places, widths, styles: `tools/layout.py`; drawing: `tools/english.py`, `names.py`, `staff.py`, `asm/main.asm`; how it works: `docs/re/english.md`
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; ~20 s)
- Writes:   `python -X utf8 tools/writes.py [ROM|--ranges]` (part of the check: only labels changed, against the original; a new poke needs a row in `tbl/writes.tsv`, a new hook that skips code one in `SKIPPED`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/bdaman_en.sfc --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Scenes:   `python -X utf8 tools/debug/regen.py [--only PREFIX]` (every scene of `tools/debug/scenes.tsv` from a cold boot, stress saves, record viewer; ~70 s, longer when other emulators share the machine; `--rom ROM --out DIR` tours another build). One scene: `emu.py ... --script tools/debug/warp.lua --var "SCENE='options'"`. Any label record: `tools/debug/viewer.py OUT 52`. Edited saves: `tools/debug/save.py`. Never ask the user to play to a scene: add it to `scenes.lua` + `scenes.tsv`
- Script:   `python -X utf8 tools/script.py dump|check|show ID|render OUT.png ID` (`dump` never touches an existing entry). Japanese on screen but not in the script: `tools/debug/vram.py` (dumps, ~60 s), then `tools/debug/onscreen.py`; pieces of old letters left in art: `tools/debug/beside.py`; drawings no scene shows: `tools/debug/unseen.py work/unseen` (15 s; look at every sheet)
- English:  `python -X utf8 tools/batches.py lint|fit "TEXT" --id ID|fix FILE.tsv` (rules and pixel widths per label; `\n` = next box; `fix` writes `id<TAB>English` rows into `script/`). `python -X utf8 tools/translated.py` = lint + tiles + story-review verdicts (an edited chapter needs a new review: briefs in `docs/*-brief.md`, `--chapters` lists them)
- QA:       `python -X utf8 tools/qa.py tour [--only NAME,..]|review|check` (every scene plus the playthroughs of `tools/debug/flows.tsv` on both ROMs, only what a change made stale; sheets in `work/qa/tour`; `review` asks the review agent, brief `docs/visual-qa-brief.md`; `check` gates the verdicts and `tools/textseen.py`, which finds every English line in the shots). After a fix: rebuild, `tour`, `review` (`--issues`: failed sheets again too), `check`. Pixels that differ from the original in a playthrough: `tools/debug/differs.py FLOW`
- Moved parts: `python -X utf8 tools/debug/shuffled.py` (~90 s; after any change to `tools/image.py`, the module that takes the ROM apart, moves parts and rewrites pointers)
- Doctor:   `python -X utf8 tools/doctor_check.py` (phase-0 check: repo wiring, guard, build + smoke)
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` -> `release/` (every gate, patch, re-apply, zip with `docs/patch/README.md`; run it in the background, 2-4 min; never publish without the user). Part of it: `tools/debug/jpleft.py` (Japanese letters left on any scene of the build, by pixels)
- Playtest: brief `docs/playtester-brief.md`, reports settled in `docs/bugs.md`; play a copy of the build (`work/playtest/rc.sfc`), so that a rebuild doesn't disturb it
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Bomber Man B-Daman (Japan).sfc` (HiROM + FastROM, 1 MiB, battery SRAM, no copier header; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: this repo's own copy in `tools/mesen/` (MesenCE QA fork, release `qa-3`, https://github.com/mtlgames/MesenCE/releases/download/qa-3/Mesen_qa-3_Windows.zip; gitignored; settings in `tools/emu-config/`). GUI keys: arrows, D = Start, E = Select, A = B, S = A. Also `tools/asar/`, `tools/flips/`; versions in each `SOURCE.txt`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/*.json` (229 labels: `jp`, `en`, tile positions; format in the `tools/script.py` docstring). Tables: `tbl/elements.tsv` (label list), `tbl/jp.tsv` (alphabet by ROM tile), `tbl/vram.tsv` (tiles each scene loads). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Independent emulator runs and test groups go in parallel (separate `--out` folders); keep a check script to about a minute.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
