# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/Jersey10-Regular.ttf` | https://github.com/scfried/soft-type-jersey, version 1.001 (project URL and version as named in the files) | SIL OFL 1.1, `fonts/Jersey10-OFL.txt` | yes | all English text, at 56/3 in `tools/layout.py` | wide letters redrawn at 7 pixels for player names (`tools/names.py`); outlines, colours and slope added |
| `fonts/Micro5-Regular.ttf` | https://github.com/scfried/soft-type-micro, version 1.001 (as above) | SIL OFL 1.1, `fonts/Micro5-OFL.txt` | yes | "pts" in the score tables, at 11 | none |
