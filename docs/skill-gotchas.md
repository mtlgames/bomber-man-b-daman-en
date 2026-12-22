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
- SKILL.md ground rules: context-mode also trims Bash output above ~4 KB, not only whole-file Reads. Write to a file and
  Read parts of it.
