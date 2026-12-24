# Gotchas for the skill (reference file it belongs in: fact)

- emulator-qa.md §Hooks: `L.on_exec` takes `(lo, hi, fn)`; passing only `(addr, fn)` fails with a Lua error on every run
  (exit 2). Test one screen before fanning out a tour.
- emulator-qa.md §Debug tool: hooking the main loop's "start screen" dispatch and writing the screen id on its first pass
  warps to any screen from a cold boot, with no save and no menu.
- pipeline.md §Recon: some games have no text strings at all. When a relative search finds nothing, log what each screen
  loads (tilemap records, packed blocks) instead of looking longer for an encoding.
- graphics.md §Survey: Mesen's `chrAddress` and `tilemapAddress` in a PPU dump are in **words**; `vram.bin` is in bytes.
  Using one as the other gives plausible but wrong tile sources.
- graphics.md §Survey: take several dumps per screen. Tiles often arrive after the map, and an early dump shows blanks.
- graphics.md §Survey: render table records that no code seems to use as well, with several screens' tiles: two looked
  like garbage and were text.
- emulator-qa.md §Hooks: `emu.getState()` in a hook that runs per object per frame made a 123-scene run take 3m20s
  instead of 1m05s. Stop calling it once the hook has nothing left to prove.
- emulator-qa.md §Debug tool: a game without strings still gets a viewer: point a per-frame `JSL` at a stub in blank ROM
  (`emu.write` to `snesPrgRom`) that calls the game's own label routine with an id from a mailbox byte. Reload a
  savestate between ids, compare VRAM with the ROM record, and still look at the sheets (hidden layer, wrong tiles).
- emulator-qa.md §Debug tool: `scene_states.py --sav-flag` runs the warp script with no SCENE, so its SCENE_OK check must
  not require that a warp happened (the template sets `warped` for this; a rewritten script can lose it).
- emulator-qa.md §State library: `scene_states.py` starts scenes in file order; list the longest runs first.
- pipeline.md §Identity: a byte-identical rebuild doesn't prove the pointer list is complete (a missed pointer still
  points at the right place). Build a second ROM with every movable part somewhere else, play all scenes, and compare
  shots **and** the loaded addresses with the original: shots alone missed a load that ran over a part boundary.
- pipeline.md §Identity: RLE packers can have a window quirk (here a run is seen only if its first 3 bytes fit in the
  63-byte literal). Diff the op lists of the few blocks that don't match before settling for decompress-equal.
- `dis65816.py`: the default map is LoROM. A HiROM game needs `--map hirom`, or it prints plausible garbage.
- SKILL.md ground rules: context-mode also trims Bash output above ~4 KB, not only whole-file Reads. Write to a file and
  Read parts of it.
- graphics.md §Survey: a sprite frame's tile numbers can be relative to a per-object offset. Try the offsets seen in OAM before
  ruling that no frame spells a word (here phase 1 blamed code that didn't exist).
- pipeline.md §Extract: a game without strings can still get a real roundtrip test. Name each tile by its ROM place, transcribe
  each drawing once into an alphabet, and decode tilemaps and frames with it. Comparing the result with the hand-typed survey
  found over ten errors in the survey.
- pipeline.md §Extract: one frame or record can be drawn in two contexts with other tiles (PERFECT! / パーツルーレット). List shared
  sources before redrawing.
- pipeline.md §Marker: for text that is drawn at build time, fill each box to its last pixel and search the shots for exactly
  those pixels. That measures every box without anyone reading sheets (`tools/boxcheck.py`: 458 boxes in 20 s). For outlined
  letters match the outline: the fill can have the background's colour.
- pipeline.md §Marker: marker text hides layout faults (leftover halves, wiped art, text under a seal). Also build a full draft
  with plausible English and look at every screen: it showed eight faults that the marker build had not.
- pipeline.md §Marker: list labels that point at the same data in the ROM, and fail the build when their English differs. The
  last one written wins without a word.
- pipeline.md §Width gate: a label that grows needs its "erase" record to grow too, and the caller may pass the address itself.
  Tour the way back out of each menu, not only the way in.
- platform-snes.md §Engine patching: tiles sent through a queue that is emptied at vertical blank need one buffer per tile drawn
  in the same frame. Reusing a buffer gives letters that are right alone and wrong in a row.
- SKILL.md ground rules: `python -` with an empty heredoc opens an interactive session and hangs the call.
- pipeline.md §Extract: the coverage test for tile text is to decode the VRAM and OAM of every debug-tool scene with the same
  alphabet and demand that each piece found is a listed label at a place that label is drawn to.
- translation.md §Batch design: `assets/batches.py` breaks on JSON whose `jp`/`en` hold real line breaks (a batch row becomes two TSV
  lines). Turn them into `\n` in `docs()` and back in `write_doc()`.
- translation.md §Batch design: `needs_english` takes full-width Latin ("２", "ＴＡＫＡＲＡ") for finished text; add ０-９Ａ-Ｚ when the
  English is drawn in another font.
- graphics.md §Edit and re-import: turning a letter's colours into paper leaves its soft edges as specks and eats art in the same
  colours. Zoom to 4 or more on the first redraw of each style; at full size it looks clean.
- graphics.md §Survey: a drawing laid over the end of a line holds a piece of the last letter in its own tiles (the 王 under the
  JBA stamp). No list of labels shows it: look at every unchanged tile next to a changed one, original beside English, zoomed.
- pipeline.md §Checks: when packed parts grow and move, a byte range check allows nearly everything (15 % of this ROM changed).
  Also follow every original pointer in both ROMs and compare what it leads to, tile by tile, with the list of label tiles
  (`tools/writes.py`).
- pipeline.md §Checks: the branch-into-a-hook scan must cover the code the hook skips, not only the bytes it overwrites. On the
  65816 a scan of every byte finds operands too (7 here): keep them in a list with the instruction each belongs to.
- emulator-qa.md §Debug tool: a scene added for the English build only can break the tools that read dumps of the original ROM.
  Re-run them after adding scenes.
- translation.md §Review: `review_agent.py` with claude can't run `batches.py fit`, so reviewers guess widths. Measure each
  suggestion before taking it.
- emulator-qa.md §Debug tool: warps alone miss leftovers. A message that wipes only its own (original) width, and a sprite tile
  shared with another message, showed only in playthroughs. Play each menu action to its end, too: erase, save, decline.
- platform-snes.md §Free tiles: a table of free tiles made from VRAM dumps misses animation frames that no dump caught. Count every
  frame of an object as used, and read the code before calling a frame unused.
- graphics.md §Edit and re-import: letters on shaded art have a shadow in the colours of the art. Where several copies of the art
  carry different letters, take each pixel from the copy whose letter does not cover it.
- graphics.md §Survey: draw every packed tile that NO scene dump shows, and look at all of it. Sprites that load only after a
  random or rare event (a roulette result, a dud egg) are in no dump, so the survey, the on-screen scan, the leftover scan and
  textcover all pass with Japanese left. Here: 5 drawings, found by the first playtester who played on to a second round.
- platform-snes.md: a table "object type -> sprite sheet" gives a static list of every sheet to look at, whatever the scenes
  reach.
- emulator-qa.md §Tour: check once that each playthrough shows the screen it is named after. The "options" route opened
  RANKING, because a used save adds CONTINUE to the title menu, and every verdict on its sheets was still "ok".
- pipeline.md §Checks: a leftover-Japanese scan by pixels has to skip layer pages that are scrolled off the screen.
- emulator-qa.md §Contact sheets: put "original art, same in the Japanese build" items into the visual-QA brief after the first
  round. A reviewer without the paired original (saves only the patched build can load) reports them again.
- human-qa.md §The Orca tab: right after `serve --orca` starts, the page can hang for some seconds; it answered later by itself.
- pipeline.md §Publish: `gh release create` straight after `gh repo edit --visibility public` got a 404; the same command worked
  a little later.
- `clean.py`: "saves are never touched" holds only for files it meets one by one. A folder it deletes whole takes the saves in it
  along (`work/qa/human/_run/`, `tools/mesen/Saves/`): copy the player's own to `work/saves/` first.
