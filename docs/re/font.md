# Font and text rendering

All findings below are **verified** by ARM9 disassembly (`0x02011DF4..0x02012860`) and inspection of `/com/1212.bin`.

## Font asset: `/com/1212.bin`
- Loaded at `0x0203073C` (string pointer `0x0203F124` = `"/com/1212.bin"`), parsed by `0x02011DF4`.
- File size: **194,888 bytes** (8-byte header + 8,120 glyphs × 24 bytes/glyph).
- Header (8 bytes, `<HHHH`):
  - `width = 12` (offset 0)
  - `height = 12` (offset 2)
  - `bpp = 1` (offset 4)
  - `table_count = 0` (offset 6 — direct formula mode, no lookup table)
- Glyph layout: 1bpp, MSB-first, 2 bytes/row × 12 rows = **24 bytes/glyph**.
  - For half-width glyphs (columns `0..5`), only the top 6 bits of byte 0 are drawn. Byte 1 often contains `0xCD` (uninitialized heap padding from the original tool) and is ignored when drawing 6 px half-width glyphs.
  - Last non-zero glyph index: `8031` (indices `8032..8119` are zero-filled).

## Character code → glyph index mapping (`0x02012608..0x02012790`)
1. **1-byte half-width** (`0x20..0x7E`, `0xA1..0xDF`, `0xFE`):
   - `index = (byte & 0xFF) - 0x20`
   - `0x20` (space) is skipped without blitting (`0x02012598`).
   - `0xFE` renders glyph `222` (remapped from `$` via `$$` escape).
   - Advance width: **6 px** (`cell_w / 2`, `[sl, #1] >> 1`).
   - ASCII glyphs `0x21..0x7E` are already present and legible (5 px wide inside 6 px cells; checked `A`, `a`, `M`, `m`, `W`, `w`, `!`, `#`, `$`).
2. **Custom icon** (`0xFD <xx>`):
   - When `xx <= 0x80`, reads a `12×12` byte-per-pixel icon from RAM `0x020427E8 + (xx - 1) * 144`.
3. **2-byte Shift-JIS** (`b0` in `0x81..0x9F` or `0xE0..0xEA`; `b1` in `0x40..0x7E` or `0x80..0xFC`):
   - `row = b0 - 0x81` (`0x81..0x9F`) or `b0 - 0xC1` (`0xE0..0xEA`), else `(row=0, col=0x5F)`
   - `col = b1 - 0x40` (`0x40..0x7E`) or `b1 - 0x41` (`0x80..0xFC`)
   - `index = row * 0xBC + col + 0xE0` (`188 * row + col + 224`)
   - Advance width: **12 px** (`cell_w`).

Line height: **12 px** (`[r7, #8]`).

## Renderer entry points (for phase 5 VWF / word-wrap hooks)
| Address | Role | Notes |
|---|---|---|
| `0x02011DF4` | `font_init` | Reads `/com/1212.bin` header into font struct |
| `0x02011E6C` | `draw_string(font, ctx, str, align)` | `align`: 0=left, 1=center (half-step), 2=center; counts 1 unit per half-width byte, 2 per full-width SJIS char |
| `0x02011FA4` | `draw_line` | Parses `$` escapes before delegating to `0x020121B4` |
| `0x020121B4` | `draw_char` | Auto-wraps character-by-character with Japanese kinsoku rules (`0x020122AC`); **no English word-wrap** |
| `0x02012538` | `blit_glyph` | Computes glyph index and blits 1bpp pixels into 4bpp tile/bitmap canvas |
| `0x0203073C` | Font boot loader | Loads `/com/1212.bin` via `0x02011D60` |

## `$` escape codes inside `0x02011FA4`
- `$$`: emits literal `$` (`0xFE`).
- `$c<byte>`: sets text palette/color offset (`[font + 0x14]`). Used in credits (`Director\n$c   ...`).
- `$n` / `$N`: decimal/full-width decimal formatting (value hardcoded to 0 in `0x020120AC` / `0x02012110`).
- **Note:** Zero occurrences of `$` (`0x24`) exist in any `.sbd` script string. Literal `$` in English must be escaped as `$$`.

## Rendering note for phase 5
The engine natively renders 6×12 fixed-width ASCII with zero font patching, and word-wrapping can either be pre-wrapped in English strings or hooked cleanly into `0x020121B4` (optionally adding proportional VWF advance widths in `0x02011EA0`, `0x020121B4`, and `0x02012538`).
