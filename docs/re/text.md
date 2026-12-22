# Text and encoding

**There is no dialogue text engine.** Everything a player reads is prepared tilemaps, sprites or background art
(`graphics.md`). A relative search for kana strings over the whole ROM found nothing, and every message on the toured
screens traced back to a tilemap record, a background set or sprites. Two real string formats exist:

## Player names (verified: the default names decode, and match the ranking screen)

16-bit little-endian codes, 4 per name: `page << 8 | row << 4 | column` = the position on the name-entry grid
(screen 1A). Page 0 hiragana, 1 katakana, 2 Latin and digits. Blank = `0186`.

| Row | Page 0 | Page 1 | Page 2 |
|---|---|---|---|
| 0 | あいうえおらりるれろ | アイウエオラリルレロ | ABCDE01234 |
| 1 | かきくけこぁぃぅぇぉ | カキクケコァィゥェォ | FGHIJ56789 |
| 2 | さしすせそっゃゅょー | サシスセソッャュョー | KLMNO |
| 3 | たちつてとがぎぐげご | タチツテトガギグゲゴ | PQRST |
| 4 | なにぬねのざじずぜぞ | ナニヌネノザジズゼゾ | UVWXY |
| 5 | はひふへほだぢづでど | ハヒフヘホダヂヅデド | Z. |
| 6 | まみむめもばびぶべぼ | マミムメモバビブベボ | |
| 7 | やゆよわをぱぴぷぺぽ | ヤユヨワヲパピプペポ | |
| 8 | (5 tab cells) ん | (5 tab cells) ン | |

Default ranking names: 5 x 8 bytes at ROM `008845` (しろボン, くろボン, JBA, ハニー, コテツ), copied to SRAM `0052`.
Four letters fit "JBA" and "Kuro", not "Shirobon": longer names need engine work (phase 5).

## Debug strings (verified, developer-only)

The leftover debug menu (`screens.md`) draws strings with `80:CF7C`/`80:CF76` (far entries `80:CF56`, `80:CF5E`).
Length byte, then JIS X 0201 (ASCII and half-width katakana; `DE`/`DF` dakuten drawn above), `FF nn` = variable.
Character to tile map at `80:D050`. 24-bit pointer tables: `83:B19B` (screen names, index = screen id + 1) and
`83:BA95` (tools, ids F0 up). A player can't open this menu, so it isn't translated.

## Pointer formats in use

- 24-bit little-endian, everywhere: tilemap records (7-byte entries), background sets, screen headers, sprite tables,
  debug strings, staff-roll sheets.
- 16-bit within the pointer's own bank: the layer lists of a background set.
