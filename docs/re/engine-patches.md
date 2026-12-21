# Engine patches, English text rules and boxes (phase 5)

All verified in-game in the marker build (`build.py --marker`), shots in `work/qa/shots/boxes/`. Code: `tools/engine.py`
(each patched word is compared with the original first), `tools/font_en.py`, `tools/insert.py`, `tools/fit.py`.

## What changed
| Patch | Why |
|---|---|
| Resident block at `0x022626C0` (old arena start) as a third autoload entry; arena low moved past it | Hooks, width table and all moved ARM9 strings |
| VWF advance + word wrap in draw_char (`hook_char`, `0x02012234`) | Breaks at spaces, and at a letter after an ellipsis or em dash |
| Pixel-exact centre/right alignment (`hook_align`, `0x02011E94`); glyph blit 8 columns (`0x02012664`) | Alignment used cell counts |
| Typewriter: twice the letters per tick (`0x0201DAB4`..`0x0201DAE4`) | English lines have about twice the letters |
| Dialogue canvas 204 -> 212 px | Room up to the page icon (x=224) |
| Message log: 256-byte text and 32-byte name slots after the old struct; UI context `0x3A78` -> `0xAC80` | The old slots held 128 and 17 bytes |
| Name entry types ASCII, 7 letters, two pages (upper, lower) | 3 kanji before; save fields are 8 bytes |
| Save slots: given name first, date/time half-width and moved right | Two 7-letter names collided with the date |
| Default names copied from the block (`hook_name4/5/6`) | Inline byte stores before |

## Writing English (`en` fields in `script/`)
- Dialogue holds the body only. The speaker tag and the trailing codes come from the Japanese, the name from its `speaker`
  entry in `arm9.json`. Don't put line breaks in: the engine wraps. `{n}` is a hard break; `{page}` starts a new message
  with the same speaker when a line needs more than 3 rows. Keep `{giv}`/`{fam}`.
- Leave out the outer 「」 of a spoken line: the game strips them after a known speaker, but would draw ASCII quotes.
- One message is at most 255 bytes with codes. A script file is at most 65,535 bytes; the marker text (135 letters in every
  line) fits, 50-letter choices in every script on top of it do not. The build stops on both.
- Ending and sound titles live in fixed 32-byte fields: 31 letters.
- Name prompt: noun (`名字`/`名前`) + tail share one line and the noun is redrawn alone, so both nouns need the same width.
- Load/save hint: verb + tail are drawn one after the other.
- `reset_word` is a word inside dialog art (`subbg_03`, `データを＿＿ます。`): word and redrawn art must read together
  (plan: "This will [load] data. / Are you sure?").
- Limits per box: `docs/boxes.tsv`. `python -X utf8 tools/fit.py` checks every string; its wrap matches the engine at the
  pixel (a 212 px line stays, 213 px wraps, `work/qa/t_fill212`, `t_fill213`).

## Reaching rare screens
- Choice box: `warp.lua` `SCENE='s6_choice'` with `--debugger`.
- Script opcodes are renumbered per scenario (table at `ctx+0x80`, internal number = index). The staff roll is internal
  `0x15` = script op `0x14` / `0x16` / `0x17` in `/4` / `/5` / `/6`, two arguments.
- Staff roll, "Thanks for playing", Extra-unlocked notice: `python -X utf8 tools/debug/credrom.py IN.nds OUT.nds`, then warp
  `SCENE='s4_dialogue'` with `VIEW_SBD='Alba_X05'` (`/5` `ai_X04`, `/6` `ES_0731_Alice`), `NO_KEYS=1`, `--debugger`,
  4200 frames.
- Corrupt-save notice: `--sav` with a damaged header. Save-reset dialog: hold L+R at boot.

## Japanese left in the marker build
Only known leftovers: `/4/scr/OP_0701_1.sbd` debug menu (unreachable), name-entry kanji lists (no longer used), and old
strings nothing points at. Everything else still Japanese on screen is artwork (`graphics.md`).
