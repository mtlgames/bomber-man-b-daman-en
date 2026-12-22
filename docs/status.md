# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Last build: unmodified copy of the ROM (2026-12-22).
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`; `emu.py --selfcheck`
    passes on the original ROM; the Claude Code guard blocked the canary in session; keyboard input works in the Mesen
    GUI (D = Start took the title from PUSH START BUTTON to the menu, then to file select).
- **Next:** phase 1: earlier patches and docs, header, compression, text encoding, pointer tables, control codes,
  graphics-text survey into `docs/re/`.
- **Seen so far (cold boot, no analysis yet):**
  - Header: HiROM + FastROM, 1 MiB, battery SRAM, checksum valid.
  - Frames: Hudson logo ~200, JBA logo ~500, title ~1600; Start at 600 skips to the title menu (NEW GAME / DUEL /
    BATTLE, already English). After that: file select, then character select (`tools/routes/boot.txt`). Left alone, the
    title starts a demo with tutorial dialogue at about frame 3000.
  - Japanese on screen: file select speech bubble (どのファイルにするの？) and slots (DATAなし), character select prompt
    (ビーダマンをえらんでね！), demo dialogue in a speech bubble (starts JBA…).
  - The title logo is already in English (BOMBERMAN B-DAMAN).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
