# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0 Setup passed 2026-12-21). `build.py` only copies the dump until phase 3.
- **Done:**
  - Phase 0: hooks (`tools/hooks/pre-commit`, CHECK=`tools/check.py`), `rom.sha1`, DeSmuME QA fork qa-5 in `tools/desmume/`, `emu.py --selfcheck` ok (boot, input, Lua), `tools/routes/boot.txt` (cold boot to the scenario select menu), in-session guard canary blocked, `docs/decisions.md` D1-D7.
- **Next:** phase 1. First look at the ROM (header name `DOM2`, code `YVOJ`, 32 MiB; compared with DoM 1 through ndspy):
  - 2,791 files, no ARM9 overlays, ARM9 260,344 bytes at `0x02000000`. No file name in common with DoM 1, so expect a different engine; whether any ARM9 code is shared is unchecked.
  - Three scenarios on the select menu. Folders `/4`, `/5`, `/6` each hold `ev`, `scr`, `chr`, `sys`; `/com` has 266 files. That each number is one scenario is a guess.
  - `/4/scr` 320, `/5/scr` 244 and `/6/scr` 206 files add up to the 770 `.sbd` files: probably the scripts (guess, format unread).
  - Graphics are standard Nitro files: 529 NCGR, 511 NCLR, 428 NCER, 428 NANR, 123 NSCR. No file name contains "font"; the font is still to be found.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
