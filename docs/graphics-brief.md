# Graphics brief - Days of Memories 2 (NDS)

You redraw Japanese lettering in English. Only touch the assets in your dispatch. No git, no edits to `tools/gfx.py`,
`script/` or other people's drawing code.

## Tools
- `work/gfx/jp/<name>.png`: the original art, one PNG per screen (`com__bg_02.png` = `com/bg_02`) or sprite cell
  (`com__obj_02.c00.png`). `python -X utf8 tools/gfx.py render [GLOB ..]` makes them.
- `gfx/en/<name>.png`: your result, same size and name. Only colours of that asset's own palette (`gfx.palette()`),
  exact RGB: snap every pixel you draw. A screen can use 1024 different 8x8 tiles.
- `python -X utf8 tools/gfx.py check` imports every PNG and must exit 0.
- `tools/gfx_draw.py` has what you need: `load`, `save`, `coverage`, `letter` (cap-height centring, outline rings,
  gradients, snapping to colours), `grow`, `relabel`. Read it first and reuse it. Fonts are in `fonts/` (all OFL): no others.

## Rules
- Write a script that makes the PNGs, never hand-edit pixels one by one. Source changes with the file-edit tool, no heredocs.
- Remove every trace of the Japanese, its outline and its glow, then rebuild the background under it from the
  surrounding art (row or pattern copy). A flat patch on a gradient or plaid is a fail.
- Match the original: same place, colours, gradient, outline, slant and glow. A faded or embossed copy of a logo gets
  the same letters faded or embossed the same way.
- Spelling comes from the dispatch and `glossary.md`.

## Check
Make a contact sheet (jp above en, at 2x or 3x) and look at it with Read: readable letters, no leftovers, background
clean, nothing else changed. Fix and look again until each one passes.

## Final message
Files made, anything you could not match, and the `gfx.py check` line.
