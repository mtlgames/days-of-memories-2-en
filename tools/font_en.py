"""English VWF font: font/en_font.txt -> glyphs in /com/1212.bin, the advance table and the byte map.

ASCII keeps its own bytes (0x20..0x7E). Every other glyph takes a half-width katakana byte from 0xA1 up; the Japanese
text that used those 11 kana is all translated.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "font" / "en_font.txt"
KANA0 = 0xA1
HEADER, GLYPH = 8, 24  # 1212.bin: 8-byte header, 12 rows x 2 bytes per glyph; half-width index = byte - 0x20


def load():
    """-> {byte: (char, advance, [12 rows])}"""
    lines = [l for l in SRC.read_text(encoding="utf-8").splitlines() if not l.startswith("# ")]
    glyphs, extra = {}, KANA0
    for i in range(0, len(lines), 13):
        code, _, adv = lines[i].split(" ")
        ch, adv, rows = chr(int(code[2:], 16)), int(adv), lines[i + 1:i + 13]
        for r in rows:
            if len(r) != 8 or set(r) - {"#", "."} or "#" in r[adv:]:
                raise ValueError(f"glyph {code}: bad row {r!r} (advance {adv})")
        if ord(ch) < 0x7F:
            byte = ord(ch)
        else:
            byte, extra = extra, extra + 1
        glyphs[byte] = (ch, adv, rows)
    if extra > 0xE0:
        raise ValueError("too many extra glyphs")
    return glyphs


def widths(glyphs) -> bytes:
    """Advance per byte value for every 1-byte code."""
    w = bytearray(256)
    for b in range(KANA0, 0xE0):
        w[b] = 6
    for b, (_, adv, _) in glyphs.items():
        w[b] = adv
    w[0xFE] = w[0x24]  # `$$` is drawn as 0xFE
    return bytes(w)


def char_map(glyphs) -> dict[str, int]:
    return {ch: b for b, (ch, _, _) in glyphs.items()}


def patch_font(font: bytes, glyphs) -> bytes:
    out = bytearray(font)
    for b, (_, _, rows) in glyphs.items():
        pos = HEADER + (b - 0x20) * GLYPH
        for y, row in enumerate(rows):
            out[pos + y * 2] = int(row.replace("#", "1").replace(".", "0"), 2)
            out[pos + y * 2 + 1] = 0
    return bytes(out)
