# How the English build draws its text

All of it **verified** by the marker build: `tools/boxcheck.py` fills every box to its last pixel and finds the letters again
in the emulator's shots.

## Lettering

`tools/layout.py` has a box (place, width, style) for each line of each label. `tools/english.py` renders the English with a
font, cuts it into tiles and writes the label's map or sprite frame. No text engine runs in the game.

- **One pixel closer:** a style's `tight` moves what follows "St" (ribbon) or a space (certificate) one pixel to the left.
  "Strategy" and "Buy Burst Shot Magazines!" fill their boxes to the last pixel that way.
- **Room for tiles:** `tbl/free.tsv` lists the tile blocks that only Japanese lettering uses (`tools/usage.py` makes it from the
  dumps of the original). A label takes tiles that are free on every screen that shows it.
- **More room:** screens whose sheets had too few get a sheet of their own. The sheet table `CD:0BB9` (47 entries) is copied to
  blank ROM and extended; its pointer is at `CD:0018`. Screens 94-97 share one header, so each gets a copy.
- **Never free:** digit tiles, which code picks at run time: tables `01B923` (stage), `01B9B0` (duel, master), `01BA3D`
  (certificate), `01BACA` (file select), `01C330` (level select).
- **Erase records:** a label that grew needs its blank record to grow too (`layout.ERASE`). Records drawn with `80:CF6E` take their
  address from the code, not from the table: the editor's help (B0, B1) is patched in `asm/main.asm`.
- **Shared maps:** records 6D/6E and AB/AC, the ribbon of sets 20/27/28, and the answers in A0/A3 are the same map in the ROM.
  They need the same English; the build reports a difference.

## Player names

8 letters of 8x16 pixels in the 8 bytes that held 4 letters of 16x16: a byte each, `row << 4 | column` of the grid, blank `86`.

- The grid has one page (`tools/names.py`). The half-width letters are the left tiles of the cells of page 1, which can't be
  opened any more.
- Letters go through the game's upload queue, which is emptied at the next vertical blank. Letters drawn in the same frame need
  different buffers: four are used in turn (`7F:7000`, `7200`, `7400`, `7600`).
- Saves of the Japanese game show wrong ranking names. Scores and files are read as before.

## Sprites

- **Roulette and PERFECT!** share frame 0E/05. Its sprite at x = 0 uses a tile that is a letter in battle and a copy of the E on
  the stage screens. Eight 16-pixel sprites are free, which gives "battle over" and "battle draw" 64 pixels each.
- **Shared letters:** the "!" of そこまで！ is also that of HURRY UP!. `tools/usage.py` counts every frame of an object that has a
  label, not only those a dump shows.
- **Ending bombs:** the letters pulse between three sizes, each a set of frames: 04-07, 08-0B and 0C-0F of type 2F.

## Staff roll

`tools/staff.py` writes a script, a sheet list and the sheets; `asm/main.asm` points the code at them. Each line is a picture of its
own. Lines start at the original's frames. The whole roll was played with all lines at full width: it ends about 200 frames later
than the original's 13700, because of slowdown with that many sprites, and about 40 later with lines of normal length.
