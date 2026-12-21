# Save format layout (`Days of Memories 2`, YVOJ)

Backup type: **8 KiB EEPROM** (`8,192` bytes raw; DeSmuME `.dsv` appends a 122-byte footer = `8,314` bytes total).
Checksum: standard **CRC-32** (`zlib.crc32(data) & 0xFFFFFFFF`), stored little-endian in the last 4 bytes of every block (`0x020110B0`).

Verified against ARM9 (`0x02031434`, `0x02031468`, `0x0203155C`, `0x0201D2BC`, `0x0202F654`, `0x02020720`) and a real game-written save (`work/saves/s4_base.dsv`).

## Top-level regions
| Offset | Size | Count | Contents |
|---|---|---|---|
| `0x0000` | `0x0048` | 1 | Global header (`0x44` data + 4 B CRC-32) |
| `0x0048` | `0x0164` | 10 | Scenario 0 (`/4`, *Kare to Watashi no Atsui Natsu*) slots (`0x160` data + 4 B CRC-32) |
| `0x0E30` | `0x00F0` | 10 | Scenario 1 (`/5`, *Koi wa Good Job!*) slots (`0xEC` data + 4 B CRC-32) |
| `0x1790` | `0x00B8` | 10 | Scenario 2 (`/6`, *Junpaku no Tenshi-tachi*) slots (`0xB4` data + 4 B CRC-32) |

(Slot 0 is the Continue/autosave slot; slots 1–9 are manual Save/Load slots shown on pages 1–3.)

## Global header (`0x0000..0x0047`)
| Offset | Type | Field |
|---|---|---|
| `0x00` | `char[4]` | Magic `"DOM2"` (`32 4D 4F 44`? — actually ASCII `"DOM2"` = `44 4F 4D 32`, stored little-endian word `0x444F4D32` -> bytes `32 4D 4F 44`) |
| `0x04` | `u32` | Format version (`1`) |
| `0x08` | `struct[3]` | Per-scenario summary (`0x14` B each: `0x08`, `0x1C`, `0x30`) |
| `0x44` | `u32` | CRC-32 over `0x00..0x43` |

### Per-scenario summary (`0x14` bytes each)
| Offset | Type | Field |
|---|---|---|
| `+0x00` | `u32` | Reserved / misc flags (`0`) |
| `+0x04` | `u32` | **Endings + story flags**: bits `0..N-1` = unlocked endings (`0x02020720`); bits `28..30` = scenario flags; bit `31` (`0x80000000`) = cleared / start-from-date option (`0x0201AA3C`). Any bit in `0x7FFFFFFF` enables the **Extra** button (`0x02024D0C`). |
| `+0x08` | `u32` | **Sound/BGM unlocked bitmask** (`1 << bgm_id`, set at `0x0202F654`). |
| `+0x0C` | `u32[2]` | **Album CG unlocked bitmask** (64 bits, `1 << cg_id`, set at `0x0201D2BC`). |

## Save slot layout (all scenarios)
| Offset | Type | Field |
|---|---|---|
| `+0x00` | `u32` | Bitfield: `0..1` flags (`1` = occupied); `2..8` year (`-2000`); `9..12` month; `13..17` day; `18..22` hour; `23..28` minute. |
| `+0x04` | `char[8]` | Player family name (Shift-JIS, null-terminated) |
| `+0x0C` | `char[8]` | Player given name (Shift-JIS, null-terminated) |
| `+0x1A` | `s16` | Script VM PC (offset into `.sbd`) |
| `+0x1C` | `u32` | Packed `(day << 24) \| (location << 16) \| (time_slot << 8) \| sub_id` (or `0x80000000 \| ending_id` on ending saves) |
| `+0x20` | `u32[8]` | Story bit flags (256 bits) + trailing `s16` script variables |
| `end-4` | `u32` | CRC-32 over `0..end-5` |
