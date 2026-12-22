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
- pipeline.md §Extract: the coverage test for tile text is to decode the VRAM and OAM of every debug-tool scene with the same
  alphabet and demand that each piece found is a listed label at a place that label is drawn to.
