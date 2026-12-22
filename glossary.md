# Glossary - Bomberman B-Daman

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-san, -kun). The script has none. Name order: Western, given name first.
- Romanisation source: official English name where one exists, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Graphics text: all translated; an original Japanese logo stays only if it has no official English version.
- Abbreviations: full names and terms everywhere; change the engine before shortening. One exception: "pts" in the score
  tables, where the cell for 点 is 16 pixels wide. Everywhere else the word is "points".

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?
- American spelling (color). Sentence case for questions and speech; capitals for names, ranks, parts and menu entries.
- "NO DATA" is in capitals because the game's own English menu text next to it is ("DATA CLEAR").
- One line of English per box (docs/re/english.md); a score, name or rank the game draws may stand between two boxes.
- Who speaks, and how: docs/style-reference.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| しろボン | Shirobon | 8 | default ranking name; the build has these five in `tools/names.py`. Romanized, against D2: a name field holds 8 letters (D11), "White Bomber" has 12 | White Bomber |
| くろボン | Kurobon | 8 | default ranking name; romanized for the same reason | Black Bomber |
| JBA | JBA | 8 | All Japan B-Daman Association, on its logo in English | |
| ハニー | Honey | 8 | default ranking name | |
| コテツ | Kotetsu | 8 | default ranking name | |
| ドクター多摩野 / ドクターたまの | Dr. Tamano | | head of the JBA lab, hosts the tutorial; also the second-highest rank | Tamano-san |
| マスター攻略王 | Strategy Master | | the host with the headband, a star B-Der of the JBA; also the highest rank. A persona's title, so translated (D14) | Strategy King |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ビーダー | B-Der | | someone who plays with B-Daman; the community's spelling (D14) | B-Dar, Beader |
| ビーダマン | B-Daman | | the toy and the characters | Bead |
| ビー玉 | marble | | | ball, bead |
| しめ打ち / シメうち | squeeze shot | | squeezing the toy's arms (L and R) while it fires | |
| 爆弾 | bomb | | | |
| バトルモード | Battle Mode | | | |

## Ranks
"(rank) B-Der", lowest first; then Dr. Tamano and Strategy Master.
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ひよっこ | Rookie | | "chick": a greenhorn | Beginner |
| みならい | Apprentice | | | |
| ひとなみ | Average | | | |
| チャレンジャー | Challenger | | | |
| チャンピオン | Champion | | | |
| スーパー | Super | | | |
| ハイパー | Hyper | | | |
| グレート | Great | | | |

## Parts
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ノーマルヘッド | Normal Head | | | |
| スコープヘッド | Scope Head | | | |
| ノーマルボディ | Normal Body | | | |
| パワーウィング | Power Wing | | | |
| バーストショットマガジン | Burst Shot Magazine | | holds spare marbles | |
| ノーマルフット | Normal Feet | | | Normal Foot |
| ビーダーブレード | B-Der Blade | | goes on the feet | |
| ノーマルビー玉 | Normal Marble | | | |
| ジャイアントボム | Giant Bomb | | a marble | |
| (part)　ＯＮ！ | (part) ON! | | the part won in the parts roulette goes on | |
| スカ | DUD | | the blank of the parts roulette, and the sign in an egg without a dinosaur | Miss (that is MISS! of the stages) |

## Decisions from earlier batches
- staff roll: ドッカーン みずの -> Kaboom Mizuno (a nickname after the sound of an explosion, next to Bomber Fujiwara).
- staff roll: じゅん・ちき・ちくま -> Jun Chiki Chikuma, the composer's own spelling.
- ending bombs: お し ま い -> E N D ! (one letter per bomb).
