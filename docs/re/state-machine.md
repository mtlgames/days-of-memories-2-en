# Game state machine, globals, and save layout

All findings verified by ARM9 disassembly and live DeSmuME QA fork execution (2026-12-21).

## Top-level app loop (`NitroMain`, `0x02000BDC`)
```c
if (!init()) { error_screen(); return; }
while (1) {
    snk_logo();                 // 0x02020B0C
    title_touch();              // 0x02021670 ("Touch the screen" + attract demo)
    while (1) {
        int scen = launcher();  // 0x02020CE8 (returns 0/1/2, or -1 to loop back)
        if (scen == -1) break;
        if (run_scenario(scen) > 0) break;  // 0x0201A324
    }
}
```
- Launcher idle loop executes `0x02021300` every frame.
- Touch hitboxes on bottom screen (`256×192`):
  - Launcher Scenario 4 (top): `(128, 62)`
  - Launcher Scenario 5 (bottom-left): `(64, 140)`
  - Launcher Scenario 6 (bottom-right): `(192, 140)`
  - Scenario Title `New Game`: `(128, 50)`, `Load Game`: `(128, 121)` (tap once to select, twice to confirm)
  - Name Entry `決定` (Confirm): `(35, 180)`
  - Config overlay (`START`): `Save` `(128, 42)`, `Load` `(128, 72)`, `Speed` `(128, 114)`, `Return to Title` `(50, 182)`, Back `(246, 182)`
  - Backlog / Log overlay: `X` button

## Key globals
| Address | Type | Meaning |
|---|---|---|
| `0x0203F10C` | `g_save**` | Pointer to `0x48`-byte global save header (`0x0224A628` at runtime; magic `"DOM2"` = `32 4D 4F 44`) |
| `0x022494DC` | `scen_save**` | Pointer to active scenario's `0x14`-byte summary inside `g_save` (`+0x08 + scen*0x14`); `0` while outside scenarios |
| `0x022494E0` | `ctx` | Static scenario context struct (`r4` in `0x0201A8A0`) |

## Scenario context (`0x022494E0`)
| Offset | Type | Meaning |
|---|---|---|
| `+0x00` | `u32` | FSM state (`0x00..0x18`, table at `0x0201A8BC`) |
| `+0x04` | `u32` | Flags (bit 0 = return to Ending list on script end) |
| `+0x08` | `u32` | Scenario index (`0`, `1`, `2`) |
| `+0x18`, `+0x20` | `char[8]` | Active family / given name |
| `+0x28` | `u32` | Map enabled flag (`0` skips state `0x09` straight to `0x0F`) |
| `+0x4C` | `u32*` | Story bit flags (`ctx + 0x27C`, 8 × `u32` = 256 bits) |
| `+0x50` | `s16*` | Script variables (`ctx + 0x29C`, `0x90` entries; `0x0A`=sub, `0x0C`=day, `0x0E`=time_slot, `0x12`=loc) |
| `+0x54` | `subctx*` | Bottom-screen UI context (`+0x08` = submode: `1`=title, `2`=name, `3`=config, `5`=dlg_hud, `6`=map, `7`=dlg_wait, `9`=log, `10`=extra, `12`=album/end list, `13/14`=CG viewer) |
| `+0x60` | `u32` | Submode argument (Continue=1, New Game=0) |
| `+0x70` | `u32` | Script VM state (`0`=run, `1`=wait, `2`=yield, `3`=end) |
| `+0x74` | `u8*` | Heap pointer to loaded `.sbd` buffer |
| `+0x78` | `u32` | Script VM PC (offset inside `.sbd`) |
| `+0x25C` | `slot[10]` | Unpacked save slots (stride `0x160` B) |

## Scenario FSM states (`0x0201A8A0`)
| State | Meaning |
|---|---|
| `0x00` / `0x01` | Scenario Title init / idle |
| `0x02` / `0x03` / `0x04` | Fade out + load `win_01` (`0x0201C2DC`) / load `.sbd` (`0x0202F1C4`) |
| `0x05` / `0x06` | Name entry init / idle |
| `0x07` / `0x08` | "Start from beginning / Start from date" prompt |
| `0x09` / `0x0A` / `0x0B` / `0x0C` | Map init (requires `ctx+0x28 != 0`) / fade / idle / confirm |
| `0x0D` / `0x0E` | Script VM init / running (`0x0201C998`) |
| `0x0F` | Advance time slot (`0..4`) / day (`1..31`) |
| `0x10` / `0x11` | Extra menu init / idle |
| `0x12` / `0x13` | Album init / idle |
| `0x14` / `0x15` | Ending list init / idle |
| `0x16` / `0x17` | Sound test init / idle |
| `0x18` | Fade out and return `-1` to launcher |

## String viewer hook site (`0x0202F2DC` / `0x0202F4E8`)
- On entry to `0x0202F2DC(iface, dst_buf, src_str)`: capture `dst_buf = r1`.
- At `0x0202F4E8` (after both speaker-name stripping and `0x0202F4F4` expansion): overwrite `dst_buf` with any null-terminated string. (Run DeSmuME with `--debugger` so single-shot hooks always fire.)
- **Save format:** see [tools/debug/save_layout.md](../../tools/debug/save_layout.md) (8 KiB EEPROM, standard CRC-32 `zlib.crc32` per block).
