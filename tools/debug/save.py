"""Save editor for Days of Memories 2 (NDS, YVOJ).

Edits a game-written raw 8 KiB save (.sav) or DeSmuME save (.dsv), updates all CRC-32 checksums,
and preserves any DeSmuME .dsv footer. See tools/debug/save_layout.md.

Usage:
  python -X utf8 tools/debug/save.py info work/saves/s4_base.dsv
  python -X utf8 tools/debug/save.py edit work/saves/s4_base.dsv -o work/saves/s4_unlocked.dsv --unlock-all
  python -X utf8 tools/debug/save.py edit work/saves/s4_base.dsv -o work/saves/s4_longname.dsv --scen 0 --slot 1 --family "Watanabe" --given "Akira"
"""
import argparse
import struct
import sys
import zlib
from pathlib import Path

RAW_SIZE = 8192
HDR_OFF = 0x0000
HDR_SIZE = 0x0048
SCENS = {
    0: (0x0048, 0x0164),  # /4 Kare to Watashi no Atsui Natsu
    1: (0x0E30, 0x00F0),  # /5 Koi wa Good Job!
    2: (0x1790, 0x00B8),  # /6 Junpaku no Tenshi-tachi
}


def crc32(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def split_save(path: Path) -> tuple[bytearray, bytes]:
    raw = path.read_bytes()
    if len(raw) < RAW_SIZE:
        sys.exit(f"{path}: too small ({len(raw)} bytes, expected >= {RAW_SIZE})")
    return bytearray(raw[:RAW_SIZE]), raw[RAW_SIZE:]


def fix_block_crc(buf: bytearray, off: int, size: int) -> None:
    c = crc32(bytes(buf[off:off + size - 4]))
    struct.pack_into("<I", buf, off + size - 4, c)


def check_block_crc(buf: bytearray, off: int, size: int) -> bool:
    stored = struct.unpack_from("<I", buf, off + size - 4)[0]
    return stored == crc32(bytes(buf[off:off + size - 4]))


def slot_offset(scen: int, slot: int) -> tuple[int, int]:
    base, stride = SCENS[scen]
    if not (0 <= slot < 10):
        sys.exit(f"slot must be 0..9, got {slot}")
    return base + slot * stride, stride


def unpack_hdr(w0: int) -> dict:
    return {
        "flags": w0 & 3,
        "year": 2000 + ((w0 >> 2) & 0x7F),
        "month": (w0 >> 9) & 0x0F,
        "day": (w0 >> 13) & 0x1F,
        "hour": (w0 >> 18) & 0x1F,
        "minute": (w0 >> 23) & 0x3F,
    }


def pack_hdr(flags: int, year: int, month: int, day: int, hour: int, minute: int) -> int:
    return (
        (flags & 3)
        | (((year - 2000) & 0x7F) << 2)
        | ((month & 0x0F) << 9)
        | ((day & 0x1F) << 13)
        | ((hour & 0x1F) << 18)
        | ((minute & 0x3F) << 23)
    )


def decode_sjis(b: bytes) -> str:
    return b.split(b"\x00", 1)[0].decode("shift_jis", errors="replace")


def encode_fixed(text: str, width: int = 8) -> bytes:
    enc = text.encode("shift_jis")
    if len(enc) >= width:
        sys.exit(f"name {text!r} encodes to {len(enc)} bytes (max {width - 1} + NUL)")
    return enc + b"\x00" * (width - len(enc))


def cmd_info(args) -> None:
    buf, footer = split_save(Path(args.input))
    print(f"File: {args.input} (raw={len(buf)}, footer={len(footer)})")
    print(f"Header CRC ok={check_block_crc(buf, HDR_OFF, HDR_SIZE)}")
    for s in range(3):
        sb = HDR_OFF + 8 + s * 0x14
        u0, flags, bgm, cg0, cg1 = struct.unpack_from("<5I", buf, sb)
        print(f"  Scen {s} (/{s+4}): u0=0x{u0:08X} flags/end=0x{flags:08X} bgm=0x{bgm:08X} cg=0x{cg1:08X}_{cg0:08X}")
        for slot in range(10):
            off, stride = slot_offset(s, slot)
            w0 = struct.unpack_from("<I", buf, off)[0]
            if w0 & 3:
                h = unpack_hdr(w0)
                fam = decode_sjis(bytes(buf[off + 4:off + 12]))
                giv = decode_sjis(bytes(buf[off + 12:off + 20]))
                pc = struct.unpack_from("<h", buf, off + 0x1A)[0]
                loc = struct.unpack_from("<I", buf, off + 0x1C)[0]
                ok = check_block_crc(buf, off, stride)
                print(
                    f"    Slot {slot}: ok={ok} {h['year']}/{h['month']:02d}/{h['day']:02d} "
                    f"{h['hour']:02d}:{h['minute']:02d} name={fam!r} {giv!r} pc={pc} loc=0x{loc:08X}"
                )


def cmd_edit(args) -> None:
    buf, footer = split_save(Path(args.input))
    if args.unlock_all:
        for s in range(3):
            sb = HDR_OFF + 8 + s * 0x14
            struct.pack_into("<4I", buf, sb + 4, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF)
    elif args.unlock is not None:
        for s in args.unlock:
            sb = HDR_OFF + 8 + s * 0x14
            struct.pack_into("<4I", buf, sb + 4, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF)

    if args.slot is not None:
        off, stride = slot_offset(args.scen, args.slot)
        if args.copy_slot_from is not None:
            src_off, src_stride = slot_offset(args.scen, args.copy_slot_from)
            assert src_stride == stride
            buf[off:off + stride] = buf[src_off:src_off + stride]
        w0 = struct.unpack_from("<I", buf, off)[0]
        if args.occupy:
            w0 = (w0 & ~3) | 1
            struct.pack_into("<I", buf, off, w0)
        if args.family is not None:
            buf[off + 4:off + 12] = encode_fixed(args.family, 8)
        if args.given is not None:
            buf[off + 12:off + 20] = encode_fixed(args.given, 8)
        if args.day is not None:
            loc = struct.unpack_from("<I", buf, off + 0x1C)[0]
            loc = (loc & 0x00FFFFFF) | ((args.day & 0x7F) << 24)
            struct.pack_into("<I", buf, off + 0x1C, loc)
        if args.fix_date:
            w0 = pack_hdr(w0 & 3, 2026, 12, 21, 12, 0)
            struct.pack_into("<I", buf, off, w0)
        fix_block_crc(buf, off, stride)

    # Recompute header CRC and any modified scenario slot CRCs
    fix_block_crc(buf, HDR_OFF, HDR_SIZE)
    for s, (base, stride) in SCENS.items():
        for slot in range(10):
            off = base + slot * stride
            if any(buf[off:off + stride]):
                fix_block_crc(buf, off, stride)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(buf) + footer)
    print(f"wrote {out} ({len(buf) + len(footer)} bytes)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Print save header and occupied slots")
    p_info.add_argument("input")
    p_info.set_defaults(func=cmd_info)

    p_edit = sub.add_parser("edit", help="Modify a save file and fix CRC-32 checksums")
    p_edit.add_argument("input")
    p_edit.add_argument("-o", "--output", required=True)
    p_edit.add_argument("--unlock-all", action="store_true", help="Unlock all endings, BGM, and CGs in all 3 scenarios")
    p_edit.add_argument("--unlock", type=int, action="append", choices=[0, 1, 2], help="Unlock one scenario (repeatable)")
    p_edit.add_argument("--scen", type=int, default=0, choices=[0, 1, 2])
    p_edit.add_argument("--slot", type=int, choices=range(10))
    p_edit.add_argument("--copy-slot-from", type=int, choices=range(10))
    p_edit.add_argument("--occupy", action="store_true")
    p_edit.add_argument("--family", help="Family name (<=7 Shift-JIS bytes)")
    p_edit.add_argument("--given", help="Given name (<=7 Shift-JIS bytes)")
    p_edit.add_argument("--day", type=int, help="In-game day (1..31)")
    p_edit.add_argument("--fix-date", action="store_true")
    p_edit.set_defaults(func=cmd_edit)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
