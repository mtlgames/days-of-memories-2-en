# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started (phase 3 Identity build passed 2026-12-21; phase 2 Debug tool passed 2026-12-21; phase 1 Research and recon passed 2026-12-21; phase 0 Setup passed 2026-12-21).
- **Done:**
  - Phase 0: hooks (`tools/hooks/pre-commit`, CHECK=`tools/check.py`), `rom.sha1`, DeSmuME QA fork qa-5 in `tools/desmume/`, `emu.py --selfcheck` ok (boot, input, Lua), `tools/routes/boot.txt` (cold boot to the scenario select menu), in-session guard canary blocked, `docs/decisions.md` D1-D7.
  - Phase 1: full recon in `docs/re/` (`rom-layout.md`, `font.md`, `text-engine.md`, `graphics.md`).
    - Uncompressed ARM9 (`0x02000000`, 260,344 B, 0 overlays, `bss_end=0x022626C0`, 2 autoload entries ITCM/DTCM); ~6.79 MiB unused cart padding in 32 MiB ROM.
    - Scenarios: `/4` (*Kare to Watashi no Atsui Natsu*, 320 `.sbd`, 12,121 strings), `/5` (*Koi wa Good Job!*, 244 `.sbd`, 10,770 strings), `/6` (*Junpaku no Tenshi-tachi*, 206 `.sbd`, 10,507 strings). No prior English patch exists.
    - Font `/com/1212.bin`: 12×12 1bpp, 8,120 glyphs, direct Shift-JIS/ASCII formula at `0x02012608`; native 6×12 half-width ASCII works out of the box.
    - `.sbd` bytecode VM (`0x0201C998`): 5-byte header (`01 <u16 size> 05 00`), 5 top-level ops (`01` IF, `02` JMP, `03` CALL, `40` wait, `41` end); `arg.type==3` holds `u16_le` string offsets. 770/770 parsed (99.91% byte coverage, 33,398 strings, 0 SJIS errors, 0 `$` bytes). Watch `0x0202F2DC`: 256-byte stack buffer (`strcpy`), exact speaker-name `strcmp` against ARM9 table, quote stripping.
    - Graphics survey: all 117 unique UI BG/OBJ assets (`/com`, `/{4,5,6}/sys`) + 46 scenario BGs rendered and OCR-checked (`ocr_jp.py` corroborated).
  - Phase 2: debug tool in `tools/debug/` (`warp.lua`, `scenes.tsv`, `save.py`, `save_layout.md`) and `docs/re/state-machine.md`.
    - `scene_states.py regen tools/debug/scenes.tsv --rom build/dom2_en.nds --warp tools/debug/warp.lua --out work/states --jobs 4`: **36/36 ok** (snk_logo, title, launcher + all 3 scenarios: title, name, extra, album 100%, endings 100%, sound, dialogue, map, config, ending_play + /4 log, save, load). Proof sheets verified.
    - Save editor (`tools/debug/save.py`): 8 KiB EEPROM layout with standard CRC-32 (`zlib.crc32`) verified against game-written `work/saves/s4_base.dsv`; edited `work/saves/stress_unlocked.dsv` passed `--sav-cases` cold-boot load to `STATE=0x0E`.
    - String viewer (`warp.lua` `--var "VIEW_TEXT='...'"` / `SCENE='s4_strview'` with `--debugger`): hooks `0x0202F2DC` entry -> `0x0202F4E8` to display any text in the game's own pink dialogue box (verified in `work/qa/strview_proof/final.png`). Also supports `VIEW_SBD` override (`0x0202F20C`).
    - Corrected default MC names in `docs/re/rom-layout.md` (verified in-game + ARM9 init funcs): `/4`=`沙藤 麻琴`, `/5`=`井崎 俊平`, `/6`=`大崎 涼`.
    - Phase 5 notes discovered in-game: (1) 7+7 ASCII name (`TestFam TestGiv`, 15 half-width chars) collides with date `7/1` in Load slot header; (2) dialogue box fits ~38 half-width chars/line, char-by-char wrap with no English word-wrap.
  - Phase 3: byte-identical identity build via `tools/ndsrom.py` (copied from skill) and `build.py` (`iter_nitrofs_paths`, `unpack_rom`, `repack_rom`, `build_bytes`). Verified all 2,791 NitroFS files are uncompressed, have unique lowercase paths, 0 Nitro2D/SDAT/SBD header size mismatches, and `/com/1212.bin` matches `8 + 8120 * 24` B. `tests/test_identity.py` checks `ndsrom.save`, in-memory unpack/repack, and disk unpack/repack of `arm9.bin`, `arm7.bin`, and all 2,791 NitroFS files (**3/3 passed**). `build.py` outputs `build/dom2_en.nds` with exact original SHA-1 (`510160692872490ff5a5335feaac4d4657253b11`, 0.42s) and passes `emu.py --smoke`.
- **Next:** phase 4. Copy `tbl.py` into `tools/`, build `tbl/` table(s), extract all 770 `.sbd` scripts and ARM9 string tables to `script/`, and prove `encode(decode())` roundtrip and full range coverage as a test.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
