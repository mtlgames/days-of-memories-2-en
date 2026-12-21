# Text engine, script format, and ARM9 strings

Verified by ARM9 disassembly (`0x0201C998..0x0201D95C`, `0x02024A44..0x02024B34`, `0x0202F1C4..0x0202F58C`) and a full parse of all **770 `.sbd` files** (2,039,949 bytes).

## Script format: `.sbd` bytecode (verified — 770/770 files)
Loaded dynamically via `0x0202F1C4` / `0x0202F224` (`"%d\\scr\\%s.sbd"` and `"end_%02d"`), reading the whole file into a heap buffer via `0x02011D60`.

- **Header (5 bytes):**
  - `+0`: `u8 = 0x01` (all 770 files)
  - `+1`: `u16_le = file_size` (exact match in **770/770** files; max current size `21,083` B `/4/scr/Kyo_X05.sbd`, format limit `65,535` B)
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

## ARM9 text regions (verified — Shift-JIS scan + pointer xrefs)
All ARM9 strings are null-terminated Shift-JIS.

| Address range | Contents | Notes |
|---|---|---|
| `0x02032C44..0x02032D80` | Shared UI prompts | Name entry (`名字`, `名前`, `を入力してください。`, `最大３文字です。`), map prompt (`移動先を選んでください。`), Extra unlock notice (`メニューから Ｅｘｔｒａ が選択できるようになりました。`) |
| `0x02033ABC..0x02033E77` | Gallery / scenario labels | Short hero/event labels (`庵`, `京`, `雫`, `舞`, `きもだめし`, `仮面の少女`, etc.) |
| `0x02033CF4..0x0203584E` | Name-entry kanji-by-reading tables | Kana + kanji lookup strings (used for JP name entry; keep/adapt with EN name entry) |
| `0x02035C0C..0x02038BE4` | Scenario 4 strings | Date/time labels, Save/Load/Ending/Sound prompts, speaker names, ending titles, character profiles (`誕生日：...`), credits (`$c`), default MC `井崎` `俊平` |
| `0x02038C9C..0x0203B958` | Scenario 5 strings | Speaker names, ending titles, profiles, credits (`$c`), default MC `大崎` `涼` (some ending titles around `0x0203A800` have 0 direct ptrs — check inline/table stride in phase 4!) |
| `0x0203BBC0..0x0203ED18` | Scenario 6 strings | Speaker names, ending titles, profiles, credits (`$c`), default MC `沙藤` `麻琴` |
| `0x0203F134..0x0203F2A9` | System/save error messages | Read/write error, corrupt backup notice, `初期化` |

Note: ARM9 also contains ASCII credit headers (`Scenario Script`, `Original staff`, `Nintendo DS staff`, `Test Team`, `Debug`, `SNK PLAYMORE`, `Staff`) at `0x020389BC..`, `0x0203B5E4..`, `0x0203E985..`.
