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
