# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1 Research and recon passed 2026-12-21; phase 0 Setup passed 2026-12-21). `build.py` only copies the dump until phase 3.
- **Done:**
  - Phase 0: hooks (`tools/hooks/pre-commit`, CHECK=`tools/check.py`), `rom.sha1`, DeSmuME QA fork qa-5 in `tools/desmume/`, `emu.py --selfcheck` ok (boot, input, Lua), `tools/routes/boot.txt` (cold boot to the scenario select menu), in-session guard canary blocked, `docs/decisions.md` D1-D7.
  - Phase 1: full recon in `docs/re/` (`rom-layout.md`, `font.md`, `text-engine.md`, `graphics.md`).
    - Uncompressed ARM9 (`0x02000000`, 260,344 B, 0 overlays, `bss_end=0x022626C0`, 2 autoload entries ITCM/DTCM); ~6.79 MiB unused cart padding in 32 MiB ROM.
    - Scenarios: `/4` (*Kare to Watashi no Atsui Natsu*, 320 `.sbd`, 12,121 strings), `/5` (*Koi wa Good Job!*, 244 `.sbd`, 10,770 strings), `/6` (*Junpaku no Tenshi-tachi*, 206 `.sbd`, 10,507 strings). No prior English patch exists.
    - Font `/com/1212.bin`: 12×12 1bpp, 8,120 glyphs, direct Shift-JIS/ASCII formula at `0x02012608`; native 6×12 half-width ASCII works out of the box.
    - `.sbd` bytecode VM (`0x0201C998`): 5-byte header (`01 <u16 size> 05 00`), 5 top-level ops (`01` IF, `02` JMP, `03` CALL, `40` wait, `41` end); `arg.type==3` holds `u16_le` string offsets. 770/770 parsed (99.91% byte coverage, 33,398 strings, 0 SJIS errors, 0 `$` bytes). Watch `0x0202F2DC`: 256-byte stack buffer (`strcpy`), exact speaker-name `strcmp` against ARM9 table, quote stripping.
    - Graphics survey: all 117 unique UI BG/OBJ assets (`/com`, `/{4,5,6}/sys`) + 46 scenario BGs rendered and OCR-checked (`ocr_jp.py` corroborated).
- **Next:** phase 2. Build the debug tool (`tools/debug/warp.lua` + `tools/debug/scenes.tsv`) to warp straight to any scenario/script/menu/ending/album/name-entry screen and a string viewer, then run `scene_states.py regen`.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
