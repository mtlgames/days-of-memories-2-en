"""Build build/dom2_en.nds from the checked dump.

build_english(): engine patches (tools/engine.py), font (tools/font_en.py), text (tools/insert.py, script/) and
art (tools/gfx.py, gfx/en/).
build_bytes(): the unedited unpack -> repack, kept as the identity test.
"""
import argparse
import hashlib
import sys
import time
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import engine  # noqa: E402
import font_en  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom" / "Days of Memories 2 (Japan).nds"
OUT = ROOT / "build" / "dom2_en.nds"


def iter_nitrofs_paths(rom: ndspy.rom.NintendoDSRom) -> list[str]:
    """Return all NitroFS file paths (no leading slash) in deterministic FNT order."""
    paths: list[str] = []

    def walk(folder, prefix: str = "") -> None:
        for name in folder.files:
            paths.append(f"{prefix}/{name}" if prefix else name)
        for name, sub in folder.folders:
            walk(sub, f"{prefix}/{name}" if prefix else name)

    walk(rom.filenames)
    return paths


def unpack_rom(rom: ndspy.rom.NintendoDSRom, out_dir: Path) -> list[str]:
    """Unpack arm9, arm7, and every NitroFS file into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "arm9.bin").write_bytes(bytes(rom.arm9))
    (out_dir / "arm7.bin").write_bytes(bytes(rom.arm7))
    fs_dir = out_dir / "fs"
    paths = iter_nitrofs_paths(rom)
    for rel in paths:
        dest = fs_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(bytes(rom.getFileByName(rel)))
    return paths


def repack_rom(rom: ndspy.rom.NintendoDSRom, in_dir: Path, paths: list[str]) -> None:
    """Read arm9, arm7, and all NitroFS files listed in paths back into rom."""
    rom.arm9 = bytearray((in_dir / "arm9.bin").read_bytes())
    rom.arm7 = bytearray((in_dir / "arm7.bin").read_bytes())
    fs_dir = in_dir / "fs"
    for rel in paths:
        rom.setFileByName(rel, (fs_dir / rel).read_bytes())


def build_bytes(orig: bytes, *, unpack_dir: Path | None = None, repack_all: bool = False) -> bytes:
    """Unpack and repack the ROM bytes unchanged (identity build)."""
    rom = ndspy.rom.NintendoDSRom(orig)
    if unpack_dir is not None:
        paths = unpack_rom(rom, unpack_dir)
        repack_rom(rom, unpack_dir, paths)
    elif repack_all:
        rom.arm9 = bytearray(bytes(rom.arm9))
        rom.arm7 = bytearray(bytes(rom.arm7))
        for rel in iter_nitrofs_paths(rom):
            rom.setFileByName(rel, bytes(rom.getFileByName(rel)))
    return ndsrom.save(rom, orig)


def build_english(orig: bytes, *, marker: bool = False, overrides: dict[str, str] | None = None) -> bytes:
    """Engine patches + VWF font + every `en` in script/ (or marker text in every string)."""
    rom = ndspy.rom.NintendoDSRom(orig)
    glyphs = font_en.load()
    table = insert.en_table(glyphs)
    arm9_entries = insert.load(insert.SCRIPT / "arm9.json")
    if marker:
        names = insert.marker_names(arm9_entries)
        insert.markers(arm9_entries, names)
    overrides = dict(overrides or {})
    for e in arm9_entries:
        e["en"] = overrides.pop(e["id"], e["en"])
    names = insert.speakers(arm9_entries)

    font_path = "com/1212.bin"
    rom.setFileByName(font_path, font_en.patch_font(bytes(rom.getFileByName(font_path)), glyphs))
    for path in sorted(insert.SCRIPT.glob("[456]/*.json")):
        entries = insert.load(path)
        if marker:
            insert.markers(entries, names)
        for e in entries:
            e["en"] = overrides.pop(e["id"], e["en"])
        text = insert.sbd_text(entries, names, table)
        if text:
            rel = f"{path.parent.name}/scr/{path.stem}.sbd"
            rom.setFileByName(rel, insert.rebuild_sbd(bytes(rom.getFileByName(rel)), text))
    if overrides:
        raise ValueError(f"--text ids not found: {sorted(overrides)}")
    if not marker:
        art = gfx.RomFiles(rom, iter_nitrofs_paths(rom))
        gfx.apply(art)
        art.save()

    arm9 = bytearray(rom.arm9)
    blob, syms = engine.hook_blob(font_en.widths(glyphs), insert.default_names(arm9_entries, table))
    engine.patch_code(arm9, syms)
    blob += insert.patch_arm9_text(arm9, arm9_entries, table, engine.BLOCK + len(blob))
    rom.arm9 = engine.add_block(arm9, blob)
    return ndsrom.save(rom, orig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=None, help="output .nds path")
    ap.add_argument("--marker", action="store_true", help="marker text in every string -> build/dom2_marker.nds")
    ap.add_argument("--text", action="append", default=[], metavar="ID=TEXT", help="override one string (QA builds)")
    args = ap.parse_args()
    args.out = args.out or (OUT.with_name("dom2_marker.nds") if args.marker else OUT)

    t0 = time.monotonic()
    check_rom.check()
    orig = ROM.read_bytes()
    built = build_english(orig, marker=args.marker, overrides=dict(t.split("=", 1) for t in args.text))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(built)
    if args.out == OUT:  # every string the tours must show; each run maps its own addresses, these only list the ids
        ids = [e["id"] for p in sorted((ROOT / "script").rglob("*.json")) for e in insert.load(p) if e["en"]]
        OUT.with_name("strings.tsv").write_text("".join(f"{k}\t{n:X}\n" for n, k in enumerate(ids, 1 << 32)),
                                                encoding="utf-8")
    sha1 = hashlib.sha1(built).hexdigest()
    dt = time.monotonic() - t0
    rel_out = args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out
    print(f"built {rel_out} ({len(built)} B, sha1={sha1}, {dt:.2f}s)")


if __name__ == "__main__":
    main()
