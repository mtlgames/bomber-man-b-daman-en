# Synopsis

A shooting game with the B-Daman toy: a figure in the shape of a Bomberman holds a marble in its belly and fires it. There
is no plot. The player clears stages for points, earns a rank and a certificate from the JBA (All Japan B-Daman
Association), fights duels and battles for up to four, puts custom parts on the figure and builds stages.

Who is who: `docs/style-reference.md`. The Strategy Master hosts and judges; Dr. Tamano runs the JBA lab and explains the
controls; both are also the two highest ranks.

The chapters below are the script in the order a player meets it (`tools/batches.py chapters`).

## Tutorial demo
Dr. Tamano explains. One sentence often runs over two bubbles: 54-55, 58-59, 5A-5B, 5C-5D, 5E-5F, 60-61.
scripts: tutorial.json

## Menus and play
File, name, character, level, stages.
scripts: file.json name_entry.json select.json level.json stage.json options.json edit.json

## Ranks and results
The Strategy Master's messages, the certificate, rankings. Labels of one rank appear in five places.
scripts: level_cert.json master.json certificate.json ranking.json

## Battle, parts and ending
scripts: battle_menu.json parts.json battle.json scenery.json staff.json
