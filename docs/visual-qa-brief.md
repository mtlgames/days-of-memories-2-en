# Visual-QA reviewer brief - Days of Memories 2 (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (album, ending, sound, save/load, log) with no opened entry on the sheet
  (unless covered by its own menu case);
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- Dialogue sheets (`{4,5,6}_NN_MM`) are string-viewer crops of the text box (`0,121,256,192`, name plate + 3 lines),
  up to 40 pages per sheet in script order, zoomed 2x. Choice sheets (`{4,5,6}_NN_choiceMM`) are bottom-screen crops
  of the choice menu (`0,192,256,384`), up to 12 choices per sheet, zoomed 2x. Place sheets (`{4,5,6}_places_00`) are
  crops (`0,180,256,224`) showing each location name plate. Tiles are grouped by script order; the JP twin (where present)
  shows the same calls.
- Menu sheets (`menu_<case>`) show full 256×384 DS frames (up to 4 per row). Duplicate unchanged frames are dropped.
- Default player names are Makoto Sato (Scenario 4), Shunpei Izaki (Scenario 5), and Ryo Osaki (Scenario 6).
- On `menu_s{4,5,6}_stress_load`, the save slots are intentionally populated with `WWWWWWW WWWWWWW` (widest possible
  7+7 letter player names) and mixed dates/heroes/time slots to stress-test layout width.
- On `menu_launcher`, the tiny 4-px high subtitles inside the Scenario 4 and Scenario 6 logo thumbnail buttons are
  intentionally left blank (unreadable at 4 px; `docs/decisions.md` D9). Full English subtitles appear on each
  scenario's own title screen (`menu_s{4,5,6}_title`).
- Tiny kanji scenery on Scenario 4's map (`4/sys/map_01..03`, `4/sys/obj_05`: school crest `雷`, dojo sign `道場`)
  and distant background signs (e.g. `極限流` dojo banner in `4/bg/04_KYOKUGEN`) are scenery and kept on purpose (`docs/decisions.md` D11).
- Japanese painted into four event CGs (`5/ev/07_ATN01` sash and banner, `5/ev/17_KSM05s` photo caption,
  `5/ev/23_AI01s` police car, `5/ev/26_AI04` street sign) is kept as part of the artwork (`docs/decisions.md` D12).
- On `menu_s{4,5,6}_credits`, the staff roll uses the game's original fade/scroll timing; check that English names/roles
  are legible and not clipped at screen edges.
- Seven speaker plates that are wrong in the original Japanese (`5/karen_X03:0x0510`, `5/kasumi_X03:0x08DF`,
  `5/mai_X05:0x2984`, `5/mai_L01:0x05DF`, `5/atena_X03:0x0E6B`, `6/OP_02:0x387E`, `6/KS_0725_Malin:0x1C8D`) stay as
  in the original (`glossary.md`).
- A line that is only a music note (`♪`), heart (`♥`), star (`☆`), or ellipsis (`…`) is the game's own.
- Normal 2–3 line word-wrapping where the previous line is full and the last line holds a normal word (>= 5 chars) is
  expected text wrapping, not a broken line break; flag only actual mid-word splits, overflows, or tiny <= 4-char
  orphans when the previous line clearly had room.
- Our VWF font is proportional (space is narrow); do not confuse a normal proportional word space with a missing space.
- `menu_s{4,5,6}_name` shows the two-page English ASCII keyboard (uppercase and lowercase) replacing the original
  kana/kanji entry; `menu_s{4,5,6}_extra` opens the Extra menu, and album/ending/sound detail screens have their own
  `menu_s{4,5,6}_{album,endings,sound}` sheets.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
