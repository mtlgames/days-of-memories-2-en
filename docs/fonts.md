# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `font/en_font.txt` | Drawn for the first Days of Memories patch (`../days-of-memories-en`, `tools/font_en.py`) | MIT (same as repo) | yes | All English text (written over the half-width glyphs of `/com/1212.bin`) | Cut to 8x12 cells |
| `PIXELS` in `tools/gfx_draw.py` | Drawn for this patch | MIT (same as repo) | yes | Map place buttons (`sys/obj_04`), where scaled fonts smear | none |
| `fonts/MPLUSRounded1c-Black.ttf`, `fonts/MPLUSRounded1c-ExtraBold.ttf` | Google Fonts, M PLUS Rounded 1c | OFL 1.1 (`fonts/OFL-mplus.txt`) | yes (rendered pixels) | Buttons, headers (`tools/gfx_draw.py`) | none |
| `fonts/LilitaOne-Regular.ttf` | Google Fonts, Lilita One | OFL 1.1 (`fonts/OFL-lilitaone.txt`) | yes (rendered pixels) | UI lettering (`tools/gfx_draw.py`) | none |
| `fonts/SairaExtraCondensed-Bold.ttf` | Google Fonts, Saira Extra Condensed | OFL 1.1 (`fonts/OFL-sairaextracondensed.txt`) | yes (rendered pixels) | Names, place names under the map cursor, album tabs (`tools/gfx_draw.py`) | none |
