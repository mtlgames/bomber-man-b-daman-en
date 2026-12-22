# Graphics-text survey

Every Japanese element a player can see. The game has no text strings except player names (`text.md`): all of this is
drawn with tiles, so **this list is the script**. `tests/test_recon.py` checks that every tilemap record and every
background set is accounted for here.

How it was made: a cold-boot warp to every screen kind (`tools/debug/tour.py`), a run of the whole staff roll, a static
sweep of all 1446 packed tile blocks (`tools/gfx_sweep.py`), and a render of all 218 tilemap records and all background
sets. All **verified** (seen on screen or rendered from the ROM with the game's own tiles) unless the row says guess.

Source notation: `map NN` = tilemap record (`tilemaps.md`), `set NN` = background set (`screens.md`), `spr TT/FF` =
object type / frame (`sprites.md`), `tiles` = first packed blocks holding the glyphs (`tools/gfx_where.py` lists all).
"/" in the Japanese is a line break.

## Japanese elements

| # | Screen | Japanese | Source |
|---|---|---|---|
| 1 | 01 18 1D 9E A0 character select | ビーダマンをえらんでね！ | map 00; tiles 0860DB |
| 2 | 1B my B-Daman | ボディはどの色にする？ | map 01; tiles 0862BF |
| 3 | 1B | 手と足はどの色にする？ | map 02; tiles 0862BF |
| 4 | 1B | 好きな顔はどれかな？ | map 03; tiles 0862BF |
| 5 | 1B | これでいいですか？ | map 04; tiles 0862BF |
| 6 | 1B, 01 | はい / いいえ | map 08; tiles 0860DB |
| 7 | 01 18 (duel, battle) | まだ続けるの？ | map 0B; tiles 0864AA |
| 8 | 02 09 90 certificate, rank line | ひよっこビーダー, みならいビーダー, ひとなみビーダー, チャレンジャービーダー, チャンピオンビーダー, スーパービーダー, ハイパービーダー, グレートビーダー, ドクター多摩野, マスター攻略王 | map 0C-15; tiles 0695E1 |
| 9 | 02 09 90 certificate, fixed text | 認定証; なまえ; ランク; とくてん; てん; マスター攻略王 (signature); the comment of row 10. The name, rank and score are drawn at run time | set 1C; tiles 0684D6 |
| 9a | 02 09 certificate, JBA stamp | the right half of 王: the stamp lies over the end of row 9's signature, and its tiles hold that ink too | map 20; tiles 068F80:E, 069160:2, redrawn by `ART` in `tools/layout.py` |
| 10 | certificate comment by rank (17 letters; the ！ after them is part of row 9's background) | ビーダーでんせつをつくるのはキミだ！ | map 72; tiles 0684D6 |
| 11 | " | キミがめざすのは、こうりゃくおうだ！ | map 73 |
| 12 | " | まだまだ！しゅぎょうはこれからだぞ！ | map 74 |
| 13 | " | ビーダーへのみちはとおくてきびしい！ | map 75 |
| 14 | " | シメうちテクはしょうりへのちかみち！ | map 76 |
| 15 | " | バトルモードだっておもしろいんだぞ！ | map 77 |
| 16 | " | クラスのともだちにじまんしちゃおう！ | map 78 |
| 17 | " | バーストショットマガジンをかってね！ | map 79 |
| 18 | " | ドクターたまのにもアツいおうえんを！ | map 7A |
| 19 | " | キミは、せかいいちのビーダーである！ | map 7B |
| 20 | 05 06 07 A1 A3 level score table | 点 on each of 10 rows, 10 levels | map 22-2B; tiles 06B249 |
| 21 | 05 06 07 A1 A3 | 得点 点 / 合計 点 | map 6D, 6E; tiles 06BF2F |
| 22 | 05 07 level select box | どのレベル/で遊ぶ？ | map 43; font C1:538E |
| 23 | none seen (no caller found) | どのレベルで遊ぶ？ and a second line made of unrelated glyphs | map 45 |
| 24 | 19 level certified, bubble | 今回の君のレベルは/(rank)だ！/もっとがんばれ！; banner マスター 攻略王 | set 0F; tiles 0760D9, banner 08016F |
| 25 | 19, rank pieces | ひよっこ, ビーダー, みならい, ひとなみ, チャレ/ンジャー, チャ/ンピオン, スーパー, ハイパー, グレート, ドクタ/ー多摩野, マスタ/ー攻略王 | map 2D-3B; tiles 0811D5 |
| 26 | 19, last line | もっとがんばれ; やったね; すごいぞっ; やるじゃーん | map 3C-3F; tiles 07645F |
| 27 | 19 (no caller found) | スーパービーダー and やったね as one piece each | map 09, 0A |
| 28 | 91 duel, 2P wins | 2 (one digit drawn over the 1 of １Ｐの勝ちっ！) | map 40 |
| 29 | 91 duel result | 対　で/１Ｐの勝ちっ！/がんばったね！; banner | set 20; tiles 0760D9 |
| 30 | 91 draw, near miss | ひきわけだ; おしいっ！ | map 41, 42; tiles 07645F |
| 31 | 9D master's score message | 今回の君のスコアは、/００００点だ！/さぁ、パーツチェンジだ！; banner | set 26 |
| 32 | 9F encouragement | がんばれっ！/ボクもおうえん/しているぞ！; banner | set 27 |
| 33 | A2 score message | 今回の君のスコアは、/点だ！; banner | set 28 |
| 34 | 92-98 tutorial demo, bubbles | JBA研究所の所長/ドクター多摩野だ | map 52; tiles 07BA4B |
| 35 | " | １個のビー玉で全て/の爆弾をこわせ！ | map 53 |
| 36 | " | 十字キーでビーダマ/ンを左右に動かし | map 54 |
| 37 | " | ボタンを押してビー/玉を発射するのだ | map 55 |
| 38 | " | Ａ、Ｂ、Ｘ、Ｙどのボタン/を押してもＯＫだ | map 56 |
| 39 | " | LやRボタンを使い/しめ打ちができる | map 57 |
| 40 | " | LとRを一緒に/押し続けながら | map 58 |
| 41 | " | ボタンを押すと/スピードアップだ | map 59 |
| 42 | " | Lだけを押し続けて/ボタンを押すと | map 5A |
| 43 | " | ビー玉は左にカーブ/していくんだ | map 5B |
| 44 | " | Rだけを押し続けて/ボタンを押すと | map 5C |
| 45 | " | ビー玉は右にカーブ/していくんだ | map 5D |
| 46 | " | LとRを押し続けて/いる時間により | map 5E |
| 47 | " | カーブやスピードの/調整ができるんだ | map 5F |
| 48 | " | 爆弾が爆発する時の/爆風を利用して | map 60 |
| 49 | " | 他の爆弾を誘爆/させるんだ！ | map 61 |
| 50 | " | ビー玉１発で全て/こわせるかな？ | map 62 |
| 51 | 03 08 ranking | ビーダー　トップ5！; default names しろボン, くろボン, JBA, ハニー, コテツ | set 1D; names: `text.md` |
| 52 | 99 B-Der ranking, title | ビーダー ランキング！ | map 7D; font C2:107D |
| 53 | 99, ladder | 1 マスター攻略王, 2 ドクター多摩野, 3-10 the eight ビーダー ranks | set 23 |
| 54 | 04 options | プレビュー, トライ, サウンド | set 1F; tiles 074456 |
| 55 | 04 option values | ステレオ, モノラル | spr 1B/04-05, tile offset +0x40; tiles 09B5BE |
| 56 | 04 ALL CLEAR confirm | 消していいですか？/はい いいえ, with its cursor states | map A0-A3; font C1:538E |
| 57 | 0B edit menu, help | さゆうキーで/ステージせんたく; L・R・セレクトで/ボタンせんたく | set 05; tiles 0D425C |
| 58 | 0B, left help redrawn alone | さゆうキーで/ステージせんたく | map B0 |
| 59 | 0B speed setting | おそい, ふつう, はやい (one map per state, with OK!) | map 82, 89-8D, 91-99; tiles 0D47A9 |
| 60 | 0B save question | セーブする, セーブしない (one map per state) | map 83, 8E-90; tiles 0D47A9 |
| 61 | 20-83 pause | つづける / リトライ (two layouts, two cursor states) | map AB-AE; font C2:107D |
| 62 | 05 07 A3 save question | セーブ/する/しない | map B2; font C1:538E |
| 63 | 20-83 stage start in endless mode | 最高記録 | map B8; font C2:107D |
| 64 | 20-83 stage score, under STAGE nn, PERFECT! and MISS! | (n)てん | code-built BG3 words (`81:B60E`; てん = 4x2 words at `01B688`); font C2:107D |
| 65 | 12 file select, bubble | どの/ファイルに/するの？ | set 08, map BA; tiles 0D8F95 |
| 66 | 12 DATA CLEAR chosen | どの/ファイルを/消すの？ | map BB; tiles 0D8F95 |
| 67 | 12 empty slot | DATAなし | map BE; tiles 0D88A3 |
| 68 | 12 used slot | (n)てん | 4x2 words at `01CD6D` (BG1); tiles 0D88A3 on |
| 69 | 12 new game on a used slot | 最初からプレイしますか？/はい いいえ, with its cursor states | map BF-C2; font 83:A99B |
| 70 | 12 clear a slot | 消していいですか？/はい いいえ, with its cursor states (C4-C6 redraw only はい and the cursors) | map C3-C6; font 83:A99B |
| 71 | 14 rules, bubble and rows | ルールを/きめてね; カスタムパーツ; (skull)ルーレット | set 0A; tiles 0D94A1, 074456 |
| 72 | 15 players, bubble | なんにんで/あそぶの？ | set 0B; tiles 0D9758 |
| 73 | 0F COM level, bubble | COMの/つよさは？ | set 1B; tiles 0D9E88 |
| 74 | 1A name entry | キミの名前は？; hiragana and katakana grids; tabs あ ア A; 終 | set 10; tiles 082EC6, 065537 |
| 75 | 1F custom parts, title | どんなパーツをつけるの？ | set 1A; tiles 08EE43 |
| 76 | 1F part names | ノーマルヘッド, スコープヘッド, ノーマルボディ, パワーウィング, バーストショットマガジン, ノーマルフット, ビーダーブレード, ノーマルビー玉, ジャイアントボム | spr 18/08-10; tiles 099B53 |
| 77 | 13 17 88 battle labels | そこまで！; ひきわけー; パーツルーレット | spr 0E/03-05, tile offset +0x80; tiles 094C29-096716 |
| 78 | 0A 0D 0E 1C victory | がんばれ！ (stadium banner, right side) | set 13 |
| 79 | 9A playable ending | お し ま い, one letter on each bomb | spr 2F/08-0B, tile offset +0x100; tiles 0C7A55, 0C7B5D |
| 80 | 9B staff roll | the credits below | spr 32, one frame a line; `sprites.md` |
| 81 | 13 after the parts roulette | ビーダーブレード　ＯＮ！; パワーウィング　ＯＮ！; ジャイアントボム　ＯＮ！ | spr 25/00, 26/00, 27/00, tile offset +0x100; tiles 095AFD, 095E1B, 0961D2 |
| 82 | 13 parts roulette, the blank | スカ | spr 10/05, tile offset +0x40; tiles 094661 |
| 83 | stages 24 and 40 (screens 37, 47), a sign in an egg | スカ | spr 36/23-29; tiles 043F11 |

Rows 81-83 were missed until a playtest on the release candidate: their sprites load only when a part is won or an egg breaks,
so no dump held them. `tools/debug/unseen.py` now draws every tile no dump shows; all of its sheets were read (2026-12-22).

## Staff roll

In order. Role lines are katakana, names hiragana.

| Role | Names |
|---|---|
| プロデューサー | いのうえ よしのり |
| ディレクター | かわだ ただゆき |
| サブディレクター | みかみ ゆきこ |
| ゲームデザイン | おおくぼ のりお |
| プログラム | しらたに まもる; すずき のりお |
| デザイン | じんの しのぶ; なかむら たかこ |
| サウンド・ディレクター | たきもと としあき; こん かよこ |
| コンポーズ | ぬきた けんゆう |
| サウンド・プログラム | さわぐち かずひこ; あいはら まさと |
| スーパーバイザー | じゅん・ちき・ちくま |
| サウンド・システム/サポート | たかはし かつのり |
| マスタリング | おおた ひろゆき; ほりお たかふみ |
| ゲームデザインサポート | なかた しんいち; あおやま ひかる; いわた よしひろ; そうま ひでき; こみやま つとむ; たかはし しょうた; えちおぴ; くぼた ひでゆき |
| スペシャルサンクス | TAKARA JBA; マスター/こうりゃくおう; ドクター たまの; やすい かずのり; きもと ひとし; かねだ ひろゆき; ウーゴン パリラー |
| ボンバーマン いいんかい | たかだ ひでお; こばやし しんいち; ボンバー ふじわら; ドッカーン みずの; なかがわ しゅうじ; にへい くみこ; さなべ あやこ; しんたく ゆうこ |
| エグゼクティブ/プロデューサー | なかもと しんいち |

## Checked, no Japanese

Tilemap records: map 05-07, 16-1F, 21, 2C, 47-4A, 4F, 51, 63-6C, 6F, 7C, 7E-81, 84-88, 9A, 9B-9D, 9F, A5-A9, AA, B3-B6, BC, BD, C9-D7, D8, D9.
These are colour and face pickers, digits, arrows, scenery, and labels already in English (PUSH START
BUTTON, the title menu, LEVEL n, PREVIEW!, ORIGINAL STAGE, EDIT, EDIT STAGE, GO!, DATA CLEAR).

Unknown: map 4B-4E (4x4 tiles on BG3; no caller found and no toured screen has tiles that make a picture there).

Background sets: set 01-03, 06, 07, 09, 0C, 0E, 11, 12, 16, 17, 19, 1E, 21, 22, 24, 25 (stages, logos, SCORE BOARD, title,
"You can not use a mouse with this game.").

Sprites already in English: BATTLE, START!, HURRY UP!, STAGE nn, GO!, PERFECT!, MISS, WIN, ON/OFF/MAN/COM, STAFF, THANK
YOU FOR PLAYING.

Not player-visible: the debug menu's strings (`text.md`), and spare lettering no record uses: つづける, リトライ and PAUSE in the
options font (`01598E`), PREVIEW and digits in the pause font (`02107D`).

## How complete it is (phase 4)

`tbl/elements.tsv` lists the 229 labels behind these rows and `tools/script.py` decodes them; `tests/test_script.py` compares
the text with this table. Four more checks, **verified** 2026-12-22:

- `tools/debug/unseen.py`: draws every tile that is loaded or packed but that no dump shows. This is the only one that finds
  what loads on demand (rows 81-83). After reading all its sheets: ランキング (`06ABA1`, `06AD0B`), 攻略王 (`076E89`), サ
  (`0C9E92`) and the debug menu's kana font are spare. No tilemap record or background set uses them.

- `tools/debug/onscreen.py`: all 865 pieces of Japanese in the 132 dumped scenes (backgrounds and sprites) are in the list. It
  only knows drawings in `tbl/jp.tsv`, and one scene (battle, mode 4) is checked for sprites only.
- `tools/script.py render --rest`: what the decoder leaves of each label was looked at, and holds no Japanese.
- The tiles no label uses in the packed blocks and fonts that hold letters were looked at: digits, Latin letters, art and the
  spare lettering above. Map 4B-4E stay unknown.

None of these can see half a letter inside a drawing, which is how the stamp (row 9a) was missed. `tools/debug/beside.py` shows
all art that touches a letter or a changed cell, original beside English. **Verified** 2026-12-22 on its sheets: the stamp was
the only such place on the backgrounds; all others hold frames, digits, cursors and scenery. It does not look at sprites.

Some records are drawn at a second place: 0C-13 also in the ranking (screens 03, 08) at column 16, where 16 tiles reach the
screen edge; BE once for each empty slot.
