# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 are the owner's standing answers, injected into the unattended run (2026-12-22), except where marked as the
skill's default.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-22 | Existing saves, memory cards, savestates | the user's, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-22 | Review agent for independent reviews | claude, codex, opencode, antigravity | `antigravity:gemini-4-neon-high`, through the skill's `scripts/review_agent.py`. Set by the harness prompt, which wins over this file. Replaced by D16. |
| D9 | 2026-12-22 | Git identity, publishing | - | Identity already set: don't change it. Commit and push to main; never run `gh release create` or change the repo's visibility. The run ends at a built and verified release zip. On 2026-12-24, after playing the build, the user asked to publish v1.0; later releases need their word again. |

D10 onwards: made by the agent under D6 (pre-approved); the owner can overrule them.

| # | Date | Question | Options | Decision and reason |
|---|---|---|---|---|
| D10 | 2026-12-22 | Font | 8x8 fixed, 8x16 fixed, proportional pixel font drawn into tiles at build time | Jersey 10 (OFL), proportional, about 7 pixels a letter, drawn by the build. The game has no text engine, so proportional text costs no code, and full terms fit (D4). Seen in the game with a full draft. Micro 5 (OFL) only where a cell is 16 pixels wide. |
| D11 | 2026-12-22 | Player names | keep 4 wide letters, 8 half-width letters | 8 letters in the same 8 bytes, so "Shirobon" is not cut (D4). Price: ranking names in saves of the Japanese game show wrong; the README must say so. |
| D12 | 2026-12-22 | Name-entry grid | three pages as in the original, one page | One page with capitals, small letters, digits and signs. English needs no more, and the kana tiles make room for the letters. |
| D13 | 2026-12-22 | Staff roll | reuse the kana sheet scheme, own script and sheets | Own script: each line is a picture, up to 160 pixels for a name, at the original's timing. |
| D14 | 2026-12-22 | Two terms with no official English | ビーダー: B-Der, B-Dar, B-Daman player; マスター攻略王: Strategy Master, Master Koryakuo | "B-Der", as English-speaking B-Daman fans write it (seen in a web search; the wiki itself could not be opened). "Strategy Master": it is a persona's title and also the top rank on the certificate, so it has to mean something. |
| D15 | 2026-12-22 | Nicknames in the staff roll | plain Hepburn, carry the joke over | ドッカーン みずの is "Kaboom Mizuno", beside "Bomber Fujiwara". えちおぴ and ウーゴン パリラー are spelled by sound (Echiopi, Ugon Parilla): no source for how they write themselves. |
| D16 | 2026-12-22 | Review agent, again | - | `claude:claude-opus-5-6:high`. Set by the harness prompt; replaces D8. |
| D17 | 2026-12-22 | Draw in Battle Mode | "It's a draw!" (73 px), "It's a tie!" (56 px) | "It's a tie!", and the same on the duel screen. The "!" of そこまで！ belongs to HURRY UP! too, so the two battle messages have 128 pixels, not 144; "Time's up!" takes 64. |
| D18 | 2026-12-22 | Word between two duel scores | "to", "-" | "-": four-digit scores leave 16 pixels, and "9600to8400" ran together. |
| D19 | 2026-12-22 | スカ, the blank of the parts roulette and of an egg | Dud, Miss, Blank | "DUD": three capitals fit both boards (20 pixels), and "Miss" would read as the stages' MISS!. |
| D20 | 2026-12-22 | リトライ in the stage pause menu, which leaves for the level select | Retry, Quit | "Retry". Three playtesters noticed that it doesn't restart the stage; the Japanese label says "retry" too, so it is the game's own naming. |
| D21 | 2026-12-22 | 今回の君のレベルは on the certified screen | level, rank | "Your rank this time is": the next screen is "B-Der Ranks!", and LEVEL 1-10 are sets of ten stages. |
