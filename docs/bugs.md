# Bugs

Reports of the playtesters and of players, one line each, ticked with how each was settled. Steps refer to the session
named in the heading (`work/playtest/`, not in git).

## Release candidate 1 (2026-12-22, SHA-1 e7309887)

### tutorial (title, tutorial, options)
- [x] pause menu of a stage: "Retry" doesn't restart the stage, it opens the level select. Ruled D20: リトライ does the same
  in the original.

### menus (files, edit mode, My B-Daman; name entry in `menus-name`)
- [x] 0010-0011: "Retry", as above. Ruled D20.
- [x] 0053-0056: "Want to keep playing?" where nothing is played. Fixed: "Want to keep going?" (map_0B).

### battle (rules, three matches)
- [x] 0036, 0046: ジャイアントボム ON! after the parts roulette. Fixed: "Giant Bomb ON!" (spr_27_00).
- [x] 0043-0046: ビーダーブレード ON! Fixed: "B-Der Blade ON!" (spr_25_00).
- [x] 0044: パワーウィング ON! Fixed: "Power Wing ON!" (spr_26_00).
- [x] 0036, 0046: スカ on the roulette's blank. Fixed: "DUD" (spr_10_05).
- [x] found while fixing these, not by a tester: スカ on the sign in the striped egg of stages 24 and 40. Fixed: "DUD"
  (spr_36_29).

### ending (playable ending, staff roll)
None.

### normal (all ten levels)
- [x] 0038-0039: "Retry", as above. Ruled D20.
- [x] 0062-0063: "Save?" doesn't say that the new score is lower than the saved one. Ruled: the original asks no more than
  セーブ　する　しない, and the cursor starts on No.
- [x] 0027: the certified "level" is what the next screen calls a rank, and LEVEL 1 is a set of stages. Fixed: "Your rank
  this time is" (set_0F).

## Release candidate 2 (2026-12-22, SHA-1 44558a4e)

### parts (custom parts, its ten stages, the master's score, the next change of parts)
- [x] 0022: Start freezes a stage of this mode without a menu or a word. Ruled: replayed on both ROMs, the original does the same.

### duelend (duel result; level 10, rank, name entry, ranking, certificate, ending, staff roll; options)
None. An 8-letter name came back as typed on the ranking and the certificate, also after a power cycle. Not played: a duel from
the title, which needs a second pad (its screens are covered by warps in the QA tour).
