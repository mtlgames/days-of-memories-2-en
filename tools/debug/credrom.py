"""Throwaway QA ROM: the first two staff-roll scripts of each scenario start straight at the credits op. credrom.py IN OUT"""
import sys
sys.path.append('tools')
import ndspy.rom, ndsrom
from extract import iter_sbd_paths, parse_sbd
OP = {'4': 0x14, '5': 0x16, '6': 0x17}
orig = open(sys.argv[1], 'rb').read()
rom = ndspy.rom.NintendoDSRom(orig)
found = {}
for p in iter_sbd_paths(rom):
    d = bytearray(rom.getFileByName(p))
    st = parse_sbd(bytes(d))[1]
    pc, end = 5, min(st) if st else len(d)
    while pc < end:
        if d[pc] == 3:
            n = 3 + 3 * d[pc + 2]
            if d[pc + 1] == OP[p[0]]:
                found.setdefault(p[0], []).append((p, d[pc:pc + n].hex()))
                if len(found[p[0]]) <= 2:
                    ins = bytes(d[pc:pc + n]) + b'\x40\x41'
                    d[5:5 + len(ins)] = ins
                    rom.setFileByName(p, bytes(d))
                break
            pc += n
        else:
            pc += {1: 10, 2: 3}.get(d[pc], 1)
for k, v in found.items():
    print(k, len(v), v[:3], sorted({x[1] for x in v})[:6])
open(sys.argv[2], 'wb').write(ndsrom.save(rom, orig))
