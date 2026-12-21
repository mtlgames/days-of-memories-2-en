# Skill gotchas

- `graphics.md` §Lettering: a scaled TrueType font at about 4 px per letter fills in ("Raimon" became "Ra■non"), at every size and cutoff tried. Hand-drawn 3 px wide, 8 px tall pixel letters with a 1 px outline stay readable (`PIXELS` in `tools/gfx_draw.py`).
- `emulator-qa.md` §Visual QA: `vqa.py` zooms sheets only when width < 900 px; pairing 2-col 1x NDS menu sheets with JP twins gives 1040 px width (never zoomed), and 1024x3240 dialogue sheets get downscaled by `antigravity`'s image reader, causing false-positive "missing word/star/wrong speaker" findings — verify flagged items against JSON/JP and full-resolution tile crops.
- `emulator-qa.md` §Screen tour: dialogue calls without `{eol}` (`\x0b`) advance immediately without waiting for input, so `tools/tour.py` maps them to the combined next-call shot (`4/Alba_L05:0x0156`, `4/Iori_S02:0x020C`).
- `pipeline.md` §Checks: check `tools/check.py` after any text edit before finalizing QA; `5/mai_X02:0x1118` fit with default surname `Izaki` in-game but wrapped to 4 lines with 7-`W` `{fam}` placeholder.
