# Visual-QA reviewer brief - Days of Memories (NDS)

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
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- Dialogue sheets are string-viewer crops of the bottom-screen text box (name plate + 3 lines), one tile per page,
  in script order; the top screen is cut off on purpose. Choice sheets (`*_ch_NN`) are bottom-screen crops of the
  choice menu (`0,192,256,168`, up to 5 options + star cursor). Tiles are grouped by record number, so the JP twin
  shows the same records (its page count may differ).
- A lone `{P22}`/`{P11}` is the player's name (Daichi, Yu, Dainosuke, Murakami, Amagi).
- The kana/kanji pages of the name-entry picker are intended Japanese (English is tab 0).
- A line that is only a music note (♪) is the game's own.
- Normal 2-3 line word-wrapping where the previous line is full and the last line holds a normal word (>= 5 chars,
  e.g. "Dainosuke-san!", "souvenirs!", "working.") is expected text wrapping, not a broken line break; flag only
  actual mid-word splits, overflows, or tiny <= 4-char orphans when the previous line clearly had room.
- The tiny 4-px subtitles inside the DoM1/2/3 thumbnail logos on `select`, `select_extra`, `extra_album`,
  `extra_ending`, and `extra_sound` are intentionally erased (unreadable at 4 px; `docs/decisions.md` D8).
- `extra_album`, `extra_ending`, `extra_sound`, and `backlog_dom1..2` are category/opening screen proofs; their
  opened detail views are covered separately by `album_heroines_*`, `ending_list_*`, `sound_list_*`, `ex_*`, and
  `stress_*`. Do not flag them as "detail view not toured".
- `credits_00` is a single-frame warp proof (fade/CG transition); full staff rolls are covered by `ex_credits*`.
- On `name_entry_*`, the A-Z/Symbols picker grid draws 8-px VWF glyphs inside 16x16 tiles (left-aligned by the game's
  OV1 tile renderer); on `field_dom3`, the circular gauge icons read `STR`, `INT`, `ANG` (standard 3-letter badges).
- Our proportional VWF font's uppercase `A` has a 1-px pointed apex (`..#..` over `.#.#.`); do not flag it as a stray dot or `Å`.
- Inline continuation records without `{H}` (e.g. `*Thump*,` / ` *Thump*`, `*Whack*,` / ` *Crack!*`, `*Cough*,` / ` *Cough*,`, or syllable-split lines ending in `{n}` like `Yes, don't you worry, my` / `dar-` / `li-` / `ng~` and `Otherwise, that's a` / `no-` / `no-`) append into a single box in real play and appear as separate tiles only in the string viewer; do not flag them as mid-sentence breaks or missing spaces.
- Our VWF space is 3 px wide (so `Mr. Big` and `! M-Mai-san?!` have a 3-px space after `.` / `!`; do not confuse a 3-px space with a missing space).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
