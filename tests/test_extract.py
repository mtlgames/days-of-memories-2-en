"""Phase 4 extraction tests: roundtrip encode(decode()) == raw bytes and full ROM text coverage."""
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import extract  # noqa: E402
from tbl import Table  # noqa: E402

ROM_PATH = ROOT / "rom" / "Days of Memories 2 (Japan).nds"
TBL_PATH = ROOT / "tbl" / "jp.tbl"
SCRIPT_DIR = ROOT / "script"

needs_rom = pytest.mark.skipif(not ROM_PATH.is_file(), reason="no dump (clone without ROM)")


@pytest.fixture(scope="module")
def rom_obj():
    return ndspy.rom.NintendoDSRom(ROM_PATH.read_bytes())


@pytest.fixture(scope="module")
def table():
    return Table.load(TBL_PATH)


def test_tbl_codec_selftest():
    t = Table(["10=あ", "11=い", "8001=漢", "20=\\s", "24=$", "35=5", "2463={color:1}", "0A={n}", "00={end}"])
    sample = b"\x10\x20\x80\x01\x24\x63\x0e\x24\x35\x0a\x00"
    dec, used = t.decode(sample, length=len(sample))
    assert dec == "あ 漢{color:0E}$5{n}{end}"
    assert used == len(sample)
    assert t.encode(dec) == sample


def test_tbl_has_no_duplicate_unicode_mappings():
    seen = {}
    for line in TBL_PATH.read_text(encoding="utf-8-sig").splitlines():
        line = line.rstrip("\r\n")
        if not line or line.startswith("#"):
            continue
        k, sep, v = line.partition("=")
        assert sep, f"bad line: {line!r}"
        if v.startswith("{") and v.endswith("}"):
            continue
        v = " " if v == r"\s" else v
        assert v not in seen, f"duplicate glyph {v!r}: {seen[v]} and {k}"
        seen[v] = k


@needs_rom
def test_sbd_roundtrip_and_full_coverage(rom_obj, table):
    sbd_paths = extract.iter_sbd_paths(rom_obj)
    assert len(sbd_paths) == 770

    all_ids = set()
    total_strings = 0
    total_bytes = 0
    total_covered = 0

    for rel in sbd_paths:
        scen = rel.split("/")[0]
        stem = Path(rel).stem
        data = bytes(rom_obj.getFileByName(rel))
        code_bytes, strings, issues = extract.parse_sbd(data)
        assert not issues, f"{rel}: {issues}"

        json_path = SCRIPT_DIR / scen / f"{stem}.json"
        assert json_path.is_file(), f"missing extracted file: {json_path}"
        doc = json.loads(json_path.read_text(encoding="utf-8"))
        assert doc["source"] == rel

        entries = doc["entries"]
        assert len(entries) == len(strings), f"{rel}: count mismatch {len(entries)} != {len(strings)}"

        str_bytes = set()
        seen_offs = set()
        for e in entries:
            eid = e["id"]
            assert eid not in all_ids, f"duplicate id {eid}"
            all_ids.add(eid)

            off = int(e["addr"], 16)
            assert off in strings and off not in seen_offs
            seen_offs.add(off)

            # Verify every recorded ptr slot actually points to `off` in the original bytecode
            want_pcs = sorted(pc for pc, _, _ in strings[off])
            got_pcs = [int(p, 16) for p in e["ptrs"]]
            assert got_pcs == want_pcs, f"{eid}: ptrs mismatch"

            nul = data.find(b"\x00", off)
            assert nul != -1, f"{eid}: unterminated"
            raw = data[off:nul]
            assert len(raw) < 256, f"{eid}: exceeds 256B stack buffer ({len(raw)}B)"
            assert not any(i in str_bytes for i in range(off, nul + 1)), f"{eid}: overlapping string"
            str_bytes.update(range(off, nul + 1))

            # Roundtrip test: encode(jp) == raw bytes, decode(raw) == jp
            dec, used = table.decode(raw, length=len(raw))
            assert used == len(raw)
            assert dec == e["jp"], f"{eid}: decoded text differs from script JSON"
            assert table.encode(e["jp"]) == raw, f"{eid}: roundtrip bytes mismatch"
            assert "[0" not in e["jp"] and not re.search(r"\[[0-9A-F]{2}\]", e["jp"]), f"{eid}: unexpected escape in {e['jp']!r}"
            total_strings += 1

        assert not (code_bytes & str_bytes), f"{rel}: code/string byte overlap"
        covered = code_bytes | str_bytes
        total_bytes += len(data)
        total_covered += len(covered)

        # Verify every uncovered range is accounted for (known leftover debug menu, dead 3B jmp, or trailing 0x41)
        known_ranges = extract.KNOWN_UNREACHABLE_SBD.get(rel, [])
        i = 0
        while i < len(data):
            if i in covered:
                i += 1
                continue
            j = i
            while j < len(data) and j not in covered:
                j += 1
            chunk = data[i:j]
            in_known = any(lo <= i and j <= hi for lo, hi in known_ranges)
            is_dead_jmp = len(chunk) == 3 and chunk[0] == 0x02
            is_trailing_end = len(chunk) == 1 and chunk == b"\x41"
            assert in_known or is_dead_jmp or is_trailing_end, (
                f"{rel}: unexplained uncovered gap {i:#x}..{j:#x} ({len(chunk)}B): {chunk[:16].hex()}"
            )
            i = j

    assert total_strings == 33398
    assert total_covered / total_bytes > 0.999


@needs_rom
def test_arm9_roundtrip_and_pointer_slots(rom_obj, table):
    arm9 = bytes(rom_obj.arm9)
    doc = json.loads((SCRIPT_DIR / "arm9.json").read_text(encoding="utf-8"))
    assert doc["source"] == "arm9.bin"
    entries = doc["entries"]
    assert len(entries) == 414

    all_ids = set()
    covered_vas = set()

    for e in entries:
        eid = e["id"]
        assert eid not in all_ids, f"duplicate id {eid}"
        all_ids.add(eid)
        va = int(e["addr"], 16)
        off = va - extract.ARM9_BASE
        covered_vas.add(va)

        if "fixed_len" in e:
            flen = e["fixed_len"]
            chunk = arm9[off:off + flen]
            nul = chunk.find(b"\x00")
            assert nul != -1
            raw = chunk[:nul]
            assert all(b == 0 for b in chunk[nul + 1:]), f"{eid}: non-zero tail in fixed slot"
            assert len(raw) <= e["max"]
        else:
            nul = arm9.find(b"\x00", off)
            assert nul != -1
            raw = arm9[off:nul]
            assert e["ptrs"], f"{eid}: expected pointer slots"
            for p_hex in e["ptrs"]:
                p_off = int(p_hex, 16) - extract.ARM9_BASE
                assert struct.unpack_from("<I", arm9, p_off)[0] == va, (
                    f"{eid}: slot {p_hex} does not point to {e['addr']}"
                )

        dec, used = table.decode(raw, length=len(raw))
        assert used == len(raw)
        assert dec == e["jp"], f"{eid}: decoded text differs from script/arm9.json"
        assert table.encode(e["jp"]) == raw, f"{eid}: roundtrip bytes mismatch"
        assert not re.search(r"\[[0-9A-F]{2}\]", e["jp"]), f"{eid}: unexpected escape in {e['jp']!r}"

    # Verify zero unpointed/unextracted multi-byte JP strings in ARM9 data region 0x02032000..0x0203F2C0
    jp_re = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff9f]")
    off = 0x32000
    while off < 0x3F2C0:
        if arm9[off] == 0:
            off += 1
            continue
        nul = arm9.find(b"\x00", off, 0x3F2C0)
        if nul == -1:
            nul = 0x3F2C0
        va = extract.ARM9_BASE + off
        if va in covered_vas:
            off = nul + 1
            continue
        # Skip 4-aligned pointer runs
        if va % 4 == 0 and nul - off >= 4:
            w = struct.unpack_from("<I", arm9, off)[0]
            if extract.ARM9_BASE <= w < extract.ARM9_BASE + len(arm9):
                off += 4
                continue
        raw = arm9[off:nul]
        # Skip single-byte non-JP data table values (e.g. 0xD0 bytes at 0x02032450..0x02032508)
        if len(raw) == 1:
            off = nul + 1
            continue
        cleaned = re.sub(rb"\$c.", b"", raw)
        try:
            s = cleaned.decode("cp932")
        except UnicodeDecodeError:
            off = nul + 1
            continue
        # Skip 4-byte non-string integer immediately preceding a covered string (e.g. 0x7FFFFFFF before 0x2033CF8)
        if nul - off > 4 and any(off < cva - extract.ARM9_BASE < nul for cva in covered_vas):
            off = min(cva - extract.ARM9_BASE for cva in covered_vas if off < cva - extract.ARM9_BASE < nul)
            continue
        if all(ord(c) >= 0x20 or ord(c) in (0x0A, 0x0D) for c in s):
            assert not jp_re.search(s), f"unextracted ARM9 JP string at {va:#x}: {s!r}"
        off = nul + 1


@needs_rom
def test_extract_does_not_clobber_existing_files(rom_obj):
    sample = SCRIPT_DIR / "arm9.json"
    before = sample.read_text(encoding="utf-8")
    stats = extract.extract_all(ROM_PATH.read_bytes(), force=False)
    assert stats["files_written"] == 0
    assert stats["files_skipped"] == 771
    assert sample.read_text(encoding="utf-8") == before
