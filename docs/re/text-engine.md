# Text engine, script format, and ARM9 strings

Verified by ARM9 disassembly (`0x0201C998..0x0201D95C`, `0x02024A44..0x02024B34`, `0x0202F1C4..0x0202F58C`) and a full parse of all **770 `.sbd` files** (2,039,949 bytes).

## Script format: `.sbd` bytecode (verified — 770/770 files)
Loaded dynamically via `0x0202F1C4` / `0x0202F224` (`"%d\\scr\\%s.sbd"` and `"end_%02d"`), reading the whole file into a heap buffer via `0x02011D60`.

- **Header (5 bytes):**
  - `+0`: `u8 = 0x01` (all 770 files)
  - `+1`: `u16_le = file_size` (exact match in **770/770** files; max current size `21,083` B `/4/scr/Kyo_X05.sbd`, format limit `32,767` B: string offsets are read as signed 16-bit)
  - `+3`: `u16_le = 0x0005` (code entry offset in all 770 files)

- **Top-level instructions** (`0x0201C998` dispatcher):
  | Byte | Size | Format | Meaning |
  |---|---|---|---|
  | `0x01` | 10 B | `01 <arg0:3B> <arg1:3B> <cmp:1B> <else_off:u16_le>` | Conditional jump (`cmp`: 0`==`, 1`!=`, 2`<`, 3`>`, 4`<=`, 5`>=`, 6`||`, 7`&&`). Fall through if true, else jump to `else_off`. |
  | `0x02` | 3 B | `02 <target:u16_le>` | Unconditional jump |
  | `0x03` | `3 + 3*argc` B | `03 <subop:1B> <argc:1B> <arg:3B>...` | Call opcode (mapped per scenario via `[ctx+0x80]`, 31 slots). `subop 0` = message, `subop 1` (scen 4/5) or `2` (scen 6) = choice. |
  | `0x40` | 1 B | `40` | Yield / wait (sets VM state=2, falls through to `pc+1`) |
  | `0x41` | 1 B | `41` | End script (sets VM state=3) |

- **Argument encoding (3 bytes):** `<type:u8> <val:u16_le>`
  - `type 0`: immediate integer
  - `type 1`: variable index (`[ctx+0x50][val]`)
  - `type 2`: bit flag index (`[ctx+0x4C]`)
  - `type 3`: **string offset** (`u16_le` offset from start of `.sbd` file to null-terminated Shift-JIS string)

## Coverage across all 770 `.sbd` files (verified)
- Scenario `/4/scr`: **320 files**, **12,121 unique strings** (98 unique speakers)
- Scenario `/5/scr`: **244 files**, **10,770 unique strings** (44 unique speakers)
- Scenario `/6/scr`: **206 files**, **10,507 unique strings** (22 unique speakers)
- Total: **33,398 unique strings** (`1,615,095` bytes of string data).
- Uncovered bytes: **1,808 bytes** out of 2,039,949 (**99.91%** reached from offset 5):
  - `/4/scr/OP_0701_1.sbd`: unreachable leftover debug menu (`BGMテスト#SEテスト#終了`, code `0x18..0x36F`, strings `0x697..0x9B0`).
  - `/6/scr/K_0730.sbd`: 1 trailing `0x41` byte.
  - Remaining gaps: unreachable dead `02 XX XX` jumps in 21 files.
- Shift-JIS decode errors: **0**. Literal `$` bytes in strings: **0**.

## Script string control codes (verified — `0x0202F2DC`, `0x0202F4F4`, `0x02024A44`)
| Byte | Meaning | Notes |
|---|---|---|
| `0x00` | String terminator | Null-terminated |
| `0x0A` (`\n`) | Newline / end-of-box | `32,903` uses |
| `0x0B` | End-of-line marker (precedes `0x0A`) | Stripped by `0x0202F2DC` when matching speaker names |
| `0x0D` (`\r`) | Speaker/body separator | Split on by `0x0202F2DC`; converted to `0x0A` by `0x0202F4F4` |
| `0x0F` | Player **family name** | Substituted from `[state+0x14]` in `0x0202F4F4` (`504` uses) |
| `0x10` | Player **given name** | Substituted from `[state+0x1C]` in `0x0202F4F4` (`16,605` uses) |
| `0x12`, `0x13`, `0x14` | Speaker/emphasis tag trio (`21,124` each) | E.g. `\x14\x12\x10\r\x13『...』`; stripped before speaker-name comparison |
| `#` (`0x23`) | Choice option separator | Parsed by `0x02024A44` (2–5 options per choice) |

## Critical engine constraints (verified — disassembly)
1. **256-byte stack buffer in `0x0202F2DC`:** `sub sp, sp, #0x108` followed by `strcpy` (`0x0200ED88`). **Any `.sbd` message string ≥ 256 bytes will overflow the stack!** Enforce `< 256` bytes in `batches.py` (or widen the buffer/hook `0x0202F2DC` in phase 5).
2. **Exact speaker-name matching in `0x0202F2DC`:** Text before `\r` (with `0x0B/0x12/0x13/0x14` stripped) is `strcmp`'d against the scenario's ARM9 speaker name table (`[ctx+0xA0]`, count `[ctx+0xA4]`). Translated speaker names in `.sbd` **must** match the translated ARM9 speaker table verbatim.
3. **Quote stripping in `0x0202F3E8..0x0202F4D4`:** When a speaker matches, the engine strips opening `「`/`『` (`8175`/`8177`) and closing `」`/`』` (`8176`/`8178`). Check behavior when switching to ASCII quotes in phase 5.
4. **Choice box (`0x02024A44`):** Draws choices directly with `draw_char` (`0x020121B4`), starting at `x=0x10`, `y=0x2A (+0x18 if 2 choices, +0x08 if 3 choices)`, row stride `(8 - count) * 8` px.
5. **Save/Load slot name field (observed in-game 2026-12-21):** A 7+7 ASCII name (`TestFam TestGiv`, 15 half-width chars = 90 px) collides with the date `7/1` in the Load screen slot header. Measure/cap max ASCII name length or adjust slot date x-offset in phase 5.

## ARM9 text regions (verified — pointer xrefs + full sweep + `tests/test_extract.py`)
All ARM9 strings are null-terminated CP932 Shift-JIS (with `$c<byte>` color tags in credits, decoded as `{color:XX}`). Extracted to `script/arm9.json` (**414 entries**: 366 `todo`, 48 `data` — 48 `name_entry_jp`).

| Address range | Contents | Notes |
|---|---|---|
| `0x02032B94..0x02032D80` | Shared UI prompts (`shared_ui`, 11) | `最初からはじめる#%d月%d日からはじめる`, name entry (`名字`, `名前`, `を入力してください。`, `最大３文字です。`), map prompt (`移動先を選んでください。`), Extra unlock notice, `& Thanks for` / `      playing you!` |
| `0x02033AB8..0x02033E77` | Gallery / scenario labels (`label`, 20) | Short hero/event labels (`庵`, `京`, `雫`, `舞`, `きもだめし`, `仮面の少女`, `ｴﾝﾄﾞﾚｽ･ｽﾊﾟｲﾗﾙ`, etc.) |
| `0x02033CF8..0x0203584E` | Name-entry kanji-by-reading tables (`name_entry_jp`, 48) | Pointer slots at `0x02033ACC..0x02033B8C`; tagged `status: "data"` (keep/adapt with EN name entry in phase 5) |
| `0x02035BE4..0x02038BE4` | **Scenario 5** (*Koi wa Good Job!*) strings | Shared UI prompts/date-time labels (`0x02035BE4..0x02035CE4`, 18), speaker table (`0x02037310`, 44/44 exact matches), ending tables (`0x020375B8` ×15, `0x020377BC` ×19), 8 profiles, credits (`$c`), default MC `井崎` `俊平` (`0x02038BD4`/`0x02038BDC`) |
| `0x02038C9C..0x0203B958` | **Scenario 6** (*Junpaku no Tenshi-tachi*) strings | Speaker table (`0x0203A2DC`, 22/22 exact matches), ending tables (`0x0203A7DC` ×16, `0x0203A9E0` ×15), 8 profiles, credits (`$c`), default MC `大崎` `涼` (`0x0203B94C`/`0x0203B954`) |
| `0x0203B9F8..0x0203BB90` | Shared DS staff credits | `Original staff`, `Nintendo DS staff`, `Executive Producer`..`Assistant Product Manager` |
| `0x0203BBC0..0x0203ED18` | **Scenario 4** (*Kare to Watashi no Atsui Natsu*) strings | Speaker table (`0x0203D5A8`, 95/98 exact matches; other 3 are `{giv}`, SFX with `\r`, `部下－１`), ending tables (`0x0203D728` ×13, `0x0203D92C` ×12), 8 profiles, credits (`$c`), default MC `沙藤` `麻琴` (`0x0203ED08`/`0x0203ED10`) |
| `0x0203F134..0x0203F2B0` | System/save error messages (`save_error`, 5) | Read/write error, corrupt backup notice, `初期化`, initializing notice |

### Fixed-stride ending title tables (verified — 90 entries)
Each scenario has two ending-title struct arrays preceded by a `u32 count`, with fixed `0x20`-byte null-padded Shift-JIS slots (`max = 31` bytes each; trailing bytes strictly `0x00`):
- Scenario 5: `0x020375B8` (15 entries), `0x020377BC` (19 entries)
- Scenario 6: `0x0203A7DC` (16 entries), `0x0203A9E0` (15 entries)
- Scenario 4: `0x0203D728` (13 entries), `0x0203D92C` (12 entries)

## Extraction format (Phase 4 — `tools/extract.py`, `tbl/jp.tbl`, `script/`)
- `tbl/jp.tbl`: 3,459 lines — control codes (`00={end}`, `0A={n}`, `0B={eol}`, `0D={r}`, `0F={fam}`, `10={giv}`, `12={t12}`, `13={t13}`, `14={t14}`, `2463={color:1}`), printable ASCII (`0x20..0x7E`), half-width katakana (`0xA1..0xDF`), and all 3,281 2-byte CP932 characters used across `.sbd` and ARM9. Zero duplicate Unicode mappings.
- `script/{4,5,6}/<stem>.json`: 770 files, **33,398** unique `(file, offset)` strings (`max = 255` B for the `0x0202F2DC` stack buffer).
- `script/arm9.json`: **414** entries (158 `speaker`, 90 `ending`, 48 `name_entry_jp` [`status: "data"`], 34 `credit`, 24 `profile`, 20 `label`, 18 `ui`, 11 `shared_ui`, 6 `mc_name`, 5 `save_error`).
