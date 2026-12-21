# Graphics-text survey

Verified by rendering **all 117 unique Nitro BG/OBJ assets** from `/com`, `/4/sys`, `/5/sys`, `/6/sys` and **all 46 scenario backgrounds** from `/{4,5,6}/bg` (2026-12-21). No Nitro graphics are compressed.

## Duplicate / shared file notes (verified — MD5)
- Byte-identical across `/4/sys`, `/5/sys`, and `/6/sys`: `subbg_03` (`NCGR/NCLR/NSCR`), `subobj_01.NCGR`, `obj_01.NCGR`, `obj_02.NCGR`. Edit/re-import all three copies together (or deduplicate in the build).
- Scenario-specific: `LOGO`, `map_01..03`, `subbg_01..02`, `obj_03..06`.
- `/4/sys/win_01..03` (message and choice window frames) contain **no text**.
- `/com/obj_01` (`New Game`, `Continue`, `Load Game`, `Extra`), `/com/obj_03..05` (portrait thumbnails), `/com/a_04..06_*` (album thumbnails), `/com/e_obj_02..04` (ending thumbnails), `/com/snk` (SNK Playmore logo), and `/{4,5,6}/sys/obj_05..06` (map icons/portraits) contain **no Japanese text**.
- All 46 scenario backgrounds (`/{4,5,6}/bg`) were inspected: no UI text (only ambient art like the `極限流` dojo banner in `4/bg/04_KYOKUGEN` and distant street signs in `4/bg/06_TOWN`, `5/bg/13_SHOPPING`).
- Tiny ambient building signs on Scenario 4's map (`4/sys/map_01..03` and `4/sys/obj_05` #1–2 school crest `雷`, #10–11 dojo sign `道場`); `5/sys/obj_05` uses English signs (`Cream Studio`, `SPORTS CLUB`, `BAR`). Kept as scenery (D11).

## Japanese tile-drawn graphics inventory (all in scope per D5)

### Logos & title/menu banners
| Asset(s) | Format | Japanese text | Notes |
|---|---|---|---|
| `/com/bg_05` | BG (NCGR+NCLR+NSCR) | `デイズ オブ メモリーズ 2` (small subtitle under English *Days of Memories 2*) | Main launcher logo. The big lettering is English already; only the small katakana strip was redrawn as "Days of Memories 2" |
| `/4/sys/LOGO`, `/4/sys/subbg_01..02`, `/com/bg_02`, `/com/e_bg_01`, `/com/s_bg_01`, `/com/obj_02` (#0–1) | BG / OBJ | `〜彼と私の熱い夏〜` (subtitle under *Days of Memories*) | Scenario 4 logo (7 variants/copies: full, pink/yellow watermarks, album/ending/sound bg, launcher button normal/selected) |
| `/5/sys/LOGO`, `/5/sys/subbg_01..02`, `/com/bg_03`, `/com/e_bg_02`, `/com/s_bg_02`, `/com/obj_02` (#2–3) | BG / OBJ | `恋はグッジョブ！` | Scenario 5 logo (7 variants/copies) |
| `/6/sys/LOGO`, `/6/sys/subbg_01..02`, `/com/bg_04`, `/com/e_bg_03`, `/com/s_bg_03`, `/com/obj_02` (#4–5) | BG / OBJ | `〜純白の天使たち〜` (subtitle under *Days of Memories*) | Scenario 6 logo (7 variants/copies) |

### Common UI screens (`/com`)
| Asset | Type | Japanese text |
|---|---|---|
| `/com/a_bg_01` | BG | Header `アルバム`, bottom badge `イベントCG閲覧率` (`%`) |
| `/com/e_bg_01..03` | BG | Header `エンディング`, bottom badge `エンディング閲覧率` (`%`) |
| `/com/s_bg_01..03` | BG | Header `サウンド` |
| `/com/namebg_01` | BG | Header `プレイヤー名入力`, field labels `名字`, `名前` |
| `/com/nameobj_02` | OBJ (18 cells) | Tabs `かな・漢字` (#2–3), `英数字・記号` (#4–5), buttons `決定` (#6–7), `デフォルト` (#8–9), `消す` (#10–11) |
| `/com/obj_06` | OBJ (12 cells) | Extra menu buttons `アルバム` (#0–1), `エンディング` (#2–3), `サウンド` (#4–5) |
| `/com/a_obj_02` | OBJ (8 cells) | Scen 4 full names: `草薙 京`, `八神 庵`, `K'`, `アッシュ・クリムゾン`, `テリー・ボガード`, `リョウ・サカザキ`, `ロック・ハワード`, `アルバ・メイラ` |
| `/com/a_obj_03` | OBJ (8 cells) | Scen 5 full names: `桜華院 カレン`, `麻宮 アテナ`, `藤堂 香澄`, `キサラ・ウェストフィールド`, `アイ`, `キング`, `不知火 舞`, `巳沢 雫` |
| `/com/a_obj_04` | OBJ (8 cells) | Scen 6 full names: `壱塚 あやめ`, `壱塚 つぐみ`, `エリザベート・ブラントルシュ`, `ルイーゼ・マイリンク`, `アリス・ガーネット・ナカタ`, `桃子`, `まりん`, `ニノン・ベアール` |
| `/com/a_obj_06` | OBJ (18 cells) | Scen 4 album tabs: `京`, `庵`, `K'`, `アッシュ`, `テリー`, `リョウ`, `ロック`, `アルバ`, `その他` (2 states each) |
| `/com/a_obj_07` | OBJ (18 cells) | Scen 5 album tabs: `カレン`, `アテナ`, `香澄`, `キサラ`, `アイ`, `キング`, `舞`, `雫`, `その他` (2 states each) |
| `/com/a_obj_08` | OBJ (18 cells) | Scen 6 album tabs: `あやめ`, `つぐみ`, `エリザベート`, `ルイーゼ`, `アリス`, `桃子`, `まりん`, `ニノン`, `その他` (2 states each) |

### In-game system UI (`/{4,5,6}/sys` — shared copies)
| Asset | Type | Format | Japanese text |
|---|---|---|---|
| `/{4,5,6}/sys/subbg_03` | BG (3 identical copies) | 8bpp tiled | `データを上書きします。\nよろしいですか？` |
| `/{4,5,6}/sys/obj_01` | OBJ (3 identical copies) | 4bpp tiled | Day-of-week badges `(日)(月)(火)(水)(木)(金)(土)` (#12–18), transition banner `それから` (#24–25) |
| `/{4,5,6}/sys/obj_02` | OBJ (3 identical copies) | 4bpp tiled | In-game HUD buttons `ログ` (#0–1), `コンフィグ` (#2–3) (`TOUCH SCREEN` #4–5 already English) |
| `/{4,5,6}/sys/subobj_01` | OBJ (3 identical copies) | 4bpp tiled | `セーブ` (#10–11), `ロード` (#12–13), `メッセージ速度` + `普通`/`速い`/`ページ` (#14–25), `1ページ`/`2ページ`/`3ページ` (#28–33), `タイトルにもどる` (#40), `はい` (#41–42), `いいえ` (#43–44) |

### Map location labels (`/{4,5,6}/sys` — per scenario)
| Asset | Type | Japanese text |
|---|---|---|
| `/4/sys/obj_03` | OBJ (11 cells) | `雷門学園`, `イリュージョン`, `ネオジオランド`, `極限流道場`, `OROCHi` (EN), `繁華街`, `公園`, `自宅`, `河川敷`, `ホール`, `工場` |
| `/4/sys/obj_04` | OBJ (25 cells) | 3-state map buttons for first 8 locations (`雷門学園` .. `自宅`, #1–24) |
| `/5/sys/obj_03` | OBJ (14 cells) | `スタジオ`, `住宅街`, `神社`, `スポーツジム`, `警察署`, `イリュージョン`, `オフィス街`, `ペット美容室`, `海岸`, `ネオジオランド`, `繁華街`, `舞の部屋`, `主人公の部屋`, `プール` |
| `/5/sys/obj_04` | OBJ (25 cells) | 3-state map buttons for first 8 locations (`スタジオ` .. `ペット美容室`, #1–24) |
| `/6/sys/obj_03` | OBJ (9 cells) | `病室`, `ラウンジ`, `診察室`, `屋上`, `プラネタリウム`, `礼拝堂`, `バイオスフィア`, `地下室`, `手術室` |
| `/6/sys/obj_04` | OBJ (25 cells) | 3-state map buttons for first 7 locations (`病室` .. `バイオスフィア`, #1–21; #22–24 blank) |

- `/com/obj_02` #0-1 and #4-5: the 4 px subtitle is left blank in English (D9); #2-3 are redrawn.

## Event CGs (`/{4,5,6}/ev`, 141 pictures, each with a smaller `s` copy)
All 282 rendered with `gfx.render` and looked at. Japanese is only in painted scenery, kept (D12): `5/ev/07_ATN01`
(sash `一日警察署長` "Police Chief for a Day", campaign banner behind Athena), `5/ev/17_KSM05s` (photo caption
`入賞作品 〜巫女舞〜 井崎俊平`), `5/ev/23_AI01s` (police car `尾坂`), `5/ev/26_AI04` (street sign).

## Character portraits (`/{4,5,6}/chr`, 77 assets, 458 cells)
All 458 cells rendered with `gfx.render` and checked with `ocr_jp.py` (2026-12-21): **0 Japanese text** (8 hits were all `十` on Ayame's gold cross necklace in `6/chr/00_Ayame_a`).

## Remaining survey checks (phase 8)
- Check in-game runtime menu sheets via `ocr_jp.py` and visual QA to confirm no text graphics are embedded outside `/com` and `/{4,5,6}/sys`.
