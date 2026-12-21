# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [rom-layout.md](rom-layout.md) | Header, NitroFS layout, scenario folder mapping, ARM9 moduleParams/autoload, free space | verified |
| [font.md](font.md) | `/com/1212.bin` 12×12 1bpp format, Shift-JIS/ASCII mapping, ARM9 render/wrap/VWF hook sites | verified (ARM9 disassembly) |
| [text-engine.md](text-engine.md) | `.sbd` script bytecode, string pool, control codes, 256B stack buffer, ARM9 string tables | verified (disassembly + 770-file parse) |
| [state-machine.md](state-machine.md) | Top-level loop, scenario FSM (`0x0201A8A0`), submodes, globals, touch coordinates, string-viewer hook | verified (disassembly + 36-scene `scene_states.py regen`) |
| [engine-patches.md](engine-patches.md) | VWF/wrap/log/name-entry patches, rules for writing `en`, box limits, reaching the staff roll and choice box | verified (marker build shots) |
| [graphics.md](graphics.md) | Complete UI BG/OBJ and scenario BG graphics-text survey, duplicates across `/4`, `/5`, `/6` | verified (all 117 UI + 46 BG renders) |
