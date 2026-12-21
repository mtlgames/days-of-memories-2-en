"""Phase 4 extractor: build tbl/jp.tbl and extract all .sbd scripts + ARM9 text to script/.

Usage:
    python -X utf8 tools/extract.py [--force] [--tbl-only]

Without --force, existing script/*.json files are never overwritten (protects translations).
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import time
from collections import defaultdict
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
from tbl import Table  # noqa: E402

ROM_PATH = ROOT / "rom" / "Days of Memories 2 (Japan).nds"
TBL_PATH = ROOT / "tbl" / "jp.tbl"
SCRIPT_DIR = ROOT / "script"

ARM9_BASE = 0x02000000

# Verified scenario ARM9 layout (see docs/re/text-engine.md):
# /4 = Kare to Watashi no Atsui Natsu (MC 沙藤 麻琴)
# /5 = Koi wa Good Job! (MC 井崎 俊平)
# /6 = Junpaku no Tenshi-tachi (MC 大崎 涼)
SCEN_SPEAKER_TABLES = {
    "4": (0x0203D5A8, 95),  # checked in ROM scan; full table verified below
    "5": (0x02037310, 44),
    "6": (0x0203A2DC, 22),
}

SCEN_ARM9_RANGES = {
    "5": (0x02035BE4, 0x02038BE4),
    "6": (0x02038C9C, 0x0203B958),
    "4": (0x0203BBC0, 0x0203ED18),
}

ENDING_TABLES = [
    ("s5_end1", "5", 0x020375B8, 15),
    ("s5_end2", "5", 0x020377BC, 19),
    ("s6_end1", "6", 0x0203A7DC, 16),
    ("s6_end2", "6", 0x0203A9E0, 15),
    ("s4_end1", "4", 0x0203D728, 13),
    ("s4_end2", "4", 0x0203D92C, 12),
]

CHOICE_SUBOP = {"4": 1, "5": 1, "6": 2}

# Known ARM9 ASCII display strings that lack Japanese chars or $c tags
EXTRA_ASCII_UI_VAS = {
    0x02032D20,  # '& Thanks for'
    0x02032D30,  # '      playing you!'
    0x0203B9F8,  # '\n\n\nOriginal staff'
    0x0203BA0C,  # '\n\n\nNintendo DS staff'
}

# Known ARM9 name-entry kanji-by-reading pointer table range (pointer slots at 0x02033ACC..0x02033B8C)
NAME_ENTRY_PTR_LO = 0x02033ACC
NAME_ENTRY_PTR_HI = 0x02033B8C

# Known unreachable leftover debug menu byte ranges inside .sbd files
KNOWN_UNREACHABLE_SBD = {
    "4/scr/OP_0701_1.sbd": [(0x18, 0x36F), (0x697, 0x9B0)],
}

CTRL_LINES = [
    "# Control codes",
    "00={end}",
    "0A={n}",
    "0B={eol}",
    "0D={r}",
    "0F={fam}",
    "10={giv}",
    "12={t12}",
    "13={t13}",
    "14={t14}",
    "2463={color:1}",
]

# Fixed-length marker in ARM9 strings for text check
_JP_RE = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff9f]")


def iter_sbd_paths(rom: ndspy.rom.NintendoDSRom) -> list[str]:
    paths: list[str] = []

    def walk(folder, prefix: str = "") -> None:
        for name in folder.files:
            rel = f"{prefix}/{name}" if prefix else name
            if rel.lower().endswith(".sbd"):
                paths.append(rel)
        for name, sub in folder.folders:
            walk(sub, f"{prefix}/{name}" if prefix else name)

    walk(rom.filenames)
    return sorted(paths)


def parse_sbd(data: bytes) -> tuple[set[int], dict[int, list[tuple[int, int, int]]], list[str]]:
    """Parse .sbd bytecode from offset 5 via BFS.

    Returns (code_bytes, strings_by_off, issues) where strings_by_off maps
    string offset -> list of (pc, subop, arg_idx).
    """
    if len(data) < 5:
        return set(), {}, [f"file too short: {len(data)}"]
    magic, size, entry = struct.unpack_from("<BHH", data, 0)
    if magic != 1 or size != len(data) or entry != 5:
        return set(), {}, [f"bad header: magic={magic} size={size}/{len(data)} entry={entry}"]

    visited: set[int] = set()
    queue = [entry]
    code_bytes = set(range(5))
    strings: dict[int, list[tuple[int, int, int]]] = defaultdict(list)
    issues: list[str] = []

    while queue:
        pc = queue.pop()
        if pc in visited:
            continue
        if not (5 <= pc < size):
            issues.append(f"pc out of range: {pc:#x}")
            continue
        visited.add(pc)
        op = data[pc]
        if op == 0x01:
            if pc + 10 > size:
                issues.append(f"truncated op 01 at {pc:#x}")
                continue
            code_bytes.update(range(pc, pc + 10))
            for ai in range(2):
                at, av = struct.unpack_from("<BH", data, pc + 1 + ai * 3)
                if at == 3:
                    strings[av].append((pc, -1, ai))
            else_off = struct.unpack_from("<H", data, pc + 8)[0]
            queue.append(pc + 10)
            queue.append(else_off)
        elif op == 0x02:
            if pc + 3 > size:
                issues.append(f"truncated op 02 at {pc:#x}")
                continue
            code_bytes.update(range(pc, pc + 3))
            queue.append(struct.unpack_from("<H", data, pc + 1)[0])
        elif op == 0x03:
            if pc + 3 > size:
                issues.append(f"truncated op 03 at {pc:#x}")
                continue
            subop, argc = data[pc + 1], data[pc + 2]
            end = pc + 3 + 3 * argc
            if end > size:
                issues.append(f"truncated op 03 args at {pc:#x}")
                continue
            code_bytes.update(range(pc, end))
            for ai in range(argc):
                at, av = struct.unpack_from("<BH", data, pc + 3 + ai * 3)
                if at == 3:
                    strings[av].append((pc, subop, ai))
            queue.append(end)
        elif op == 0x40:
            code_bytes.add(pc)
            queue.append(pc + 1)
        elif op == 0x41:
            code_bytes.add(pc)
        else:
            issues.append(f"unknown op {op:#x} at {pc:#x}")

    return code_bytes, dict(strings), issues


def extract_sbd_speaker_raw(raw: bytes) -> bytes:
    """Extract speaker name bytes before 0x0D (\\r), stripping 0x0B/0x12/0x13/0x14."""
    if b"\x0d" not in raw:
        return b""
    head = raw.split(b"\x0d", 1)[0]
    return bytes(b for b in head if b not in (0x0B, 0x12, 0x13, 0x14))


def read_arm9_cstr(arm9: bytes, va: int) -> bytes:
    off = va - ARM9_BASE
    nul = arm9.find(b"\x00", off)
    if nul == -1:
        raise ValueError(f"unterminated ARM9 string at {va:#x}")
    return arm9[off:nul]


def collect_arm9_ptrs(arm9: bytes) -> dict[int, list[int]]:
    """Map target VA (0x02032000..0x0203F2C0) -> sorted list of 4-aligned pointer slot VAs."""
    ptrs: dict[int, list[int]] = defaultdict(list)
    for off in range(0, len(arm9) - 3, 4):
        v = struct.unpack_from("<I", arm9, off)[0]
        if 0x02032000 <= v < 0x0203F2C0:
            ptrs[v].append(ARM9_BASE + off)
    return dict(ptrs)


def find_speaker_vas(arm9: bytes, ptrs_to: dict[int, list[int]], sbd_speakers: dict[str, set[bytes]]) -> set[int]:
    """Identify ARM9 string VAs that serve as exact speaker-name matches for any scenario."""
    sp_vas: set[int] = set()
    for scen, (lo, hi) in SCEN_ARM9_RANGES.items():
        names = sbd_speakers.get(scen, set())
        for va in ptrs_to:
            if lo <= va < hi and read_arm9_cstr(arm9, va) in names:
                sp_vas.add(va)
    return sp_vas


def collect_arm9_records(arm9: bytes, sbd_speakers: dict[str, set[bytes]]) -> list[dict]:
    """Collect every displayable ARM9 string record (with raw bytes attached under '_raw')."""
    arm9_end = ARM9_BASE + len(arm9)
    ptrs_to = collect_arm9_ptrs(arm9)
    speaker_vas = find_speaker_vas(arm9, ptrs_to, sbd_speakers)
    default_mc_vas = {0x02038BD4, 0x02038BDC, 0x0203B94C, 0x0203B954, 0x0203ED08, 0x0203ED10}

    records: list[dict] = []
    seen_vas: set[int] = set()

    for va in sorted(ptrs_to):
        raw = read_arm9_cstr(arm9, va)
        if not raw:
            continue
        # Skip pointers to pointer tables / structs
        if len(raw) >= 4 and va % 4 == 0:
            w = struct.unpack_from("<I", arm9, va - ARM9_BASE)[0]
            if ARM9_BASE <= w < arm9_end:
                continue
        cleaned = re.sub(rb"\$c.", b"", raw)
        try:
            s = cleaned.decode("cp932")
        except UnicodeDecodeError:
            continue
        if any(ord(c) < 0x20 and ord(c) not in (0x0A, 0x0D) for c in s):
            continue
        is_jp = bool(_JP_RE.search(s))
        is_credit = b"$c" in raw or va in (0x0203B9F8, 0x0203BA0C)
        if not (is_jp or is_credit or va in EXTRA_ASCII_UI_VAS):
            continue

        slots = ptrs_to[va]
        is_name_entry_jp = any(NAME_ENTRY_PTR_LO <= p < NAME_ENTRY_PTR_HI for p in slots)
        scen = ""
        for sc, (lo, hi) in SCEN_ARM9_RANGES.items():
            if lo <= va < hi:
                scen = sc
                break

        if is_name_entry_jp:
            box = "name_entry_jp"
            status = "data"
        elif 0x0203F134 <= va < 0x0203F2B0:
            box = "save_error"
            status = "todo"
        elif 0x02032B94 <= va < 0x02032D80:
            box = "shared_ui"
            status = "todo"
        elif 0x02033AB8 <= va < 0x02033E78:
            box = "label"
            status = "todo"
        elif is_credit:
            box = "credit"
            status = "todo"
        elif "誕生日：" in s:
            box = "profile"
            status = "todo"
        elif va in default_mc_vas:
            box = "mc_name"
            status = "todo"
        elif va in speaker_vas:
            box = "speaker"
            status = "todo"
        else:
            box = "ui"
            status = "todo"

        rec = {
            "id": f"arm9:0x{va:08X}",
            "addr": f"0x{va:08X}",
            "ptrs": [f"0x{p:08X}" for p in slots],
            "box": box,
            "max": 0,
            "_raw": raw,
            "status": status,
        }
        if scen:
            rec["scen"] = scen
        records.append(rec)
        seen_vas.add(va)

    # Fixed-stride 0x20-byte ending title tables (no per-string pointers; u32 count precedes array)
    for tbl_name, scen, tbl_va, expected_count in ENDING_TABLES:
        off = tbl_va - ARM9_BASE
        count = struct.unpack_from("<I", arm9, off)[0]
        if count != expected_count:
            raise ValueError(f"{tbl_name} @ {tbl_va:#x}: count {count} != expected {expected_count}")
        for i in range(count):
            entry_off = off + 4 + i * 0x20
            entry_va = ARM9_BASE + entry_off
            if entry_va in seen_vas:
                raise ValueError(f"ending entry overlaps pointer target: {entry_va:#x}")
            chunk = arm9[entry_off:entry_off + 0x20]
            nul = chunk.find(b"\x00")
            if nul == -1:
                raise ValueError(f"unterminated ending title at {entry_va:#x}")
            raw = chunk[:nul]
            records.append({
                "id": f"arm9:0x{entry_va:08X}",
                "addr": f"0x{entry_va:08X}",
                "ptrs": [],
                "fixed_len": 32,
                "table": tbl_name,
                "index": i,
                "scen": scen,
                "box": "ending",
                "max": 31,
                "_raw": raw,
                "status": "todo",
            })

    records.sort(key=lambda r: int(r["addr"], 16))
    return records


def build_tbl_lines(raw_blobs: list[bytes]) -> list[str]:
    """Generate deterministic tbl/jp.tbl lines covering ASCII, half-width kana, and all used SJIS pairs."""
    sjis_pairs: set[bytes] = set()
    for raw in raw_blobs:
        i = 0
        while i < len(raw):
            b = raw[i]
            if b == 0x24 and i + 2 < len(raw) and raw[i + 1] == 0x63:
                i += 3
            elif b < 0x20 or 0x20 <= b <= 0x7E or 0xA1 <= b <= 0xDF:
                i += 1
            elif (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and i + 1 < len(raw):
                sjis_pairs.add(raw[i:i + 2])
                i += 2
            else:
                raise ValueError(f"unexpected byte {b:#x} in {raw!r}")

    lines = [
        "# Days of Memories 2 (NDS) - Shift-JIS (CP932) + control codes",
        "# Generated by tools/extract.py; edit with care and keep roundtrip green.",
        "",
        *CTRL_LINES,
        "",
        "# Printable ASCII (half-width 6x12)",
    ]
    for b in range(0x20, 0x7F):
        ch = r"\s" if b == 0x20 else chr(b)
        lines.append(f"{b:02X}={ch}")

    lines += ["", "# Half-width katakana (6x12)"]
    for b in range(0xA1, 0xE0):
        lines.append(f"{b:02X}={bytes([b]).decode('cp932')}")

    lines += ["", f"# Shift-JIS 2-byte characters used in script + ARM9 ({len(sjis_pairs)} pairs)"]
    seen_chars: dict[str, str] = {}
    for b in list(range(0x20, 0x7F)) + list(range(0xA1, 0xE0)):
        seen_chars[bytes([b]).decode("cp932")] = f"{b:02X}"
    for pair in sorted(sjis_pairs):
        ch = pair.decode("cp932")
        hx = pair.hex().upper()
        if ch in seen_chars:
            raise ValueError(f"duplicate CP932 char {ch!r}: {seen_chars[ch]} and {hx}")
        seen_chars[ch] = hx
        lines.append(f"{hx}={ch}")

    return lines


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def extract_all(rom_bytes: bytes, *, force: bool = False, tbl_only: bool = False) -> dict:
    """Build tbl/jp.tbl and extract script/{4,5,6}/*.json + script/arm9.json."""
    rom = ndspy.rom.NintendoDSRom(rom_bytes)
    arm9 = bytes(rom.arm9)
    sbd_paths = iter_sbd_paths(rom)

    # First pass: parse all .sbd files and collect raw string bytes + speaker sets
    sbd_parsed: list[tuple[str, bytes, dict[int, list[tuple[int, int, int]]]]] = []
    sbd_speakers: dict[str, set[bytes]] = defaultdict(set)
    all_raws: list[bytes] = []

    for rel in sbd_paths:
        scen = rel.split("/")[0]
        data = bytes(rom.getFileByName(rel))
        _, strings, issues = parse_sbd(data)
        if issues:
            raise ValueError(f"{rel}: {issues}")
        for off in sorted(strings):
            nul = data.find(b"\x00", off)
            if nul == -1:
                raise ValueError(f"{rel}: unterminated string at {off:#x}")
            raw = data[off:nul]
            all_raws.append(raw)
            if any(subop == 0 for _, subop, _ in strings[off]):
                sp = extract_sbd_speaker_raw(raw)
                if sp:
                    sbd_speakers[scen].add(sp)
        sbd_parsed.append((rel, data, strings))

    arm9_records = collect_arm9_records(arm9, sbd_speakers)
    all_raws.extend(r["_raw"] for r in arm9_records)

    # Build and write tbl/jp.tbl
    tbl_lines = build_tbl_lines(all_raws)
    TBL_PATH.parent.mkdir(parents=True, exist_ok=True)
    TBL_PATH.write_text("\n".join(tbl_lines) + "\n", encoding="utf-8", newline="\n")
    table = Table(tbl_lines)

    if tbl_only:
        return {"tbl_lines": len(tbl_lines), "sbd_files": len(sbd_parsed), "arm9_entries": len(arm9_records)}

    written = 0
    skipped = 0
    sbd_count = 0

    for rel, data, strings in sbd_parsed:
        scen = rel.split("/")[0]
        stem = Path(rel).stem
        out_path = SCRIPT_DIR / scen / f"{stem}.json"
        if out_path.exists() and not force:
            skipped += 1
            sbd_count += len(strings)
            continue

        entries = []
        choice_subop = CHOICE_SUBOP[scen]
        for off in sorted(strings):
            nul = data.find(b"\x00", off)
            raw = data[off:nul]
            jp, used = table.decode(raw, length=len(raw))
            if used != len(raw) or table.encode(jp) != raw:
                raise ValueError(f"roundtrip failed for {rel} @ {off:#x}")
            refs = strings[off]
            subops = {subop for _, subop, _ in refs}
            if choice_subop in subops:
                box = "choice"
            elif 0 in subops:
                box = "dialogue"
            else:
                box = "other"
            entry: dict = {
                "id": f"{scen}/{stem}:0x{off:04X}",
                "addr": f"0x{off:04X}",
                "ptrs": [f"0x{pc:04X}" for pc, _, _ in sorted(refs)],
                "box": box,
                "max": 255,
                "jp": jp,
                "en": "",
                "status": "todo",
            }
            if box == "dialogue":
                sp_raw = extract_sbd_speaker_raw(raw)
                if sp_raw:
                    sp_txt, _ = table.decode(sp_raw, length=len(sp_raw))
                    entry["speaker"] = sp_txt
            entries.append(entry)
            sbd_count += 1

        write_json(out_path, {"source": rel, "entries": entries})
        written += 1

    # Write script/arm9.json
    arm9_out = SCRIPT_DIR / "arm9.json"
    if arm9_out.exists() and not force:
        skipped += 1
    else:
        entries = []
        for rec in arm9_records:
            raw = rec.pop("_raw")
            jp, used = table.decode(raw, length=len(raw))
            if used != len(raw) or table.encode(jp) != raw:
                raise ValueError(f"roundtrip failed for {rec['id']}")
            rec["jp"] = jp
            rec["en"] = ""
            # Keep deterministic field order: id, addr, ptrs, ..., jp, en, status
            ordered = {
                k: rec[k]
                for k in ("id", "addr", "ptrs", "fixed_len", "table", "index", "scen", "box", "max", "jp", "en", "status")
                if k in rec
            }
            entries.append(ordered)
        write_json(arm9_out, {"source": "arm9.bin", "entries": entries})
        written += 1

    return {
        "tbl_lines": len(tbl_lines),
        "sbd_files": len(sbd_parsed),
        "sbd_entries": sbd_count,
        "arm9_entries": len(arm9_records),
        "files_written": written,
        "files_skipped": skipped,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="overwrite existing script/*.json files")
    ap.add_argument("--tbl-only", action="store_true", help="only regenerate tbl/jp.tbl")
    args = ap.parse_args()

    t0 = time.monotonic()
    check_rom.check()
    stats = extract_all(ROM_PATH.read_bytes(), force=args.force, tbl_only=args.tbl_only)
    dt = time.monotonic() - t0
    print(f"extract ok ({dt:.2f}s): {stats}")


if __name__ == "__main__":
    main()
