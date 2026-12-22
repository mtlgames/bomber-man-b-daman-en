# Bomberman B-Daman - English patch v{VERSION}

Unofficial English fan translation of the Super Famicom game (Hudson Soft, 1996). All text is in English: the tutorial,
menus, name entry, messages, certificates, rankings, the text drawn into the graphics, and the staff roll.

## How to patch

You need your own dump of the Japanese game, "Bomber Man B-Daman (Japan)", without a copier header (.sfc), with exactly
this size and these checksums:

{BASE}

1. Open the `.bps` file in this zip with a BPS patcher (Floating IPS, Rom Patcher JS or similar).
2. Choose your Japanese dump as the original and save the output as a new file.
3. The patched ROM should match:

{PATCHED}

## Notes

- Start the patched game from power-on. Don't load savestates made with the Japanese game: they bring the Japanese
  graphics back until the next screen, or show garbage.
- Saves of the Japanese game load with their scores, but the names in their ranking show wrong letters: the English version
  stores names of up to 8 letters where the original had 4. Clear the data in the options, or start with an empty save, to
  avoid that.
- Tested in the Mesen emulator. Not tested on a real console.
- The duel needs two controllers, as in the original.
- Report bugs at https://github.com/mtlgames/bomber-man-b-daman-en/issues
- Do not share patched ROMs.

## Credits

Translation, tools and testing: minhnhattonthat, with extensive AI assistance (Claude by Anthropic). Corrections are
welcome. Fonts: Jersey 10 and Micro 5 (SIL Open Font License). Bomberman B-Daman is (c) 1996 Hudson Soft; this patch is not
affiliated with them or the current rights holder.
