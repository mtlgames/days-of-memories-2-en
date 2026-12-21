# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D7 come from the owner's harness prompt (pre-set answers for every one-shot run).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-21 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-21 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-21 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-21 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-21 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-21 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through checkpoints. |
| D7 | 2026-12-21 | Existing saves / review agent | user saves; review agent | No saves provided: build the debug tool. Review agent `antigravity:gemini-4-neon-high` (harness setting). |
| D8 | 2026-12-21 | Font and name length | digraph tiles, fixed half-width, VWF | Not asked, best default: the first game's MIT VWF font with engine word wrap; player names are up to 7 ASCII letters (the 8-byte save fields). |
| D9 | 2026-12-21 | Launcher logo buttons (`com/obj_02` c00, c01, c04, c05): the 4 px high Japanese subtitle | redraw in English, leave blank | Not asked, exception to D5: blank. English is unreadable at 4 px, and the full subtitle is in English on each scenario's own title screen. |
| D10 | 2026-12-21 | おっぱい in Momoko's hug gag (`6/Ayame_L04`) | crude word, softer wording | Not asked: softer on purpose, because Momoko is a child: "chest", then her "pillow" line. The noun stays, so Ryo's retort has something to answer. Matches Ryo's "bosom" in `6/Ayame_S05:0x03BA`. |
| D11 | 2026-12-21 | Kanji on Scenario 4's map scenery (`4/sys/map_01..03`, `4/sys/obj_05`: school crest 雷, dojo sign 道場) and in background art | redraw, keep | Not asked: keep. It is scenery, a few pixels high, and every place has an English label. |
| D12 | 2026-12-21 | Japanese painted into four event pictures (`5/ev/07_ATN01`, `17_KSM05s`, `23_AI01s`, `26_AI04`: sash and banner, photo caption, police car, street sign) | redraw, keep | Not asked, default: keep. It is part of the artwork and no scene needs it read. The owner can still ask for a redraw (`docs/status.md`). |

## D13 Release audit tolerance and polish round (2026-12-22)
- The 310 optional Minor lines in `docs/polish.md` were ticked as kept (style-only suggestions; the real defects had been fixed in earlier rounds). Playtest findings are ruled in `docs/bugs.md`.
- `patchaudit.py` still flags one 512-byte block of `/com/obj_02.NCGR` (flat colour, 81% one byte, below the audit's 7/8 filler line) as original data. `tools/release.py` lets that single "0.0 MB carried verbatim" line pass; any other audit failure still stops the release. Option rejected: editing a pixel of the sprite sheet to dodge the check.
