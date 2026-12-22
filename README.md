# Bomberman B-Daman English translation

Unofficial English fan translation of **Bomberman B-Daman** (Super Famicom, Hudson Soft, 1996): the source text and
tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and tutorials | Translated, reviewed and checked in the emulator |
| Menus and system messages | Translated, reviewed and checked in the emulator |
| Graphics with text | Translated, reviewed and checked in the emulator |
| Name entry | English letters, names of up to 8 letters (the original has 4) |
| Credits | Translated, reviewed and checked in the emulator |

Nothing is left in Japanese. The title logo has always been in English.

Notes for players:

- Start the patched game from power-on, not from a savestate of the Japanese game.
- Saves of the Japanese game load, but the names in their ranking show wrong letters.
- Tested in Mesen, not on a real console. The duel needs two controllers, as in the original.

Known issues: see [Issues](../../issues).

The patch is for this dump (No-Intro name `Bomber Man B-Daman (Japan)`, no copier header, 1,048,576 bytes):

| CRC32 | MD5 | SHA-1 |
|---|---|---|
| `9FEA854D` | `d66e6ecc1e56820f7bcb2ac68bb26c21` | `1f1698bfde71cabbcb7ea57bf0ba69141362e562` |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/bomber-man-b-daman-en
cd bomber-man-b-daman-en
# copy your dump to: rom/Bomber Man B-Daman (Japan).sfc
#   (1048576 bytes, no copier header, SHA-1 1f1698bfde71cabbcb7ea57bf0ba69141362e562;
#    the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/bdaman_en.sfc
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Hudson Soft's and is included only so
the translation can be checked against it. Bomberman B-Daman is (c) 1996 Hudson Soft; this project is not affiliated
with them or the current rights holder.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
