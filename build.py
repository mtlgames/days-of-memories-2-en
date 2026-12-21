"""Build build/dom2_en.nds from the checked dump.

Phase 3: byte-identical unpack -> repack identity build via ndspy and tools/ndsrom.py.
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT, help="output .nds path")
    ap.add_argument("--unpack-dir", type=Path, default=None, help="unpack/repack through this directory")
    args = ap.parse_args()

    t0 = time.monotonic()
    check_rom.check()
    orig = ROM.read_bytes()
    built = build_bytes(orig, unpack_dir=args.unpack_dir, repack_all=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(built)
    sha1 = hashlib.sha1(built).hexdigest()
    dt = time.monotonic() - t0
    rel_out = args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out
    print(f"built {rel_out} ({len(built)} B, sha1={sha1}, {dt:.2f}s)")


if __name__ == "__main__":
    main()
