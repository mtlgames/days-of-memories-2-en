"""Phase 3 identity build test: unpack -> repack all ROM binaries and NitroFS files -> byte-identical."""
import hashlib
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))

import build  # noqa: E402
import ndsrom  # noqa: E402

ROM_PATH = ROOT / "rom" / "Days of Memories 2 (Japan).nds"
needs_rom = pytest.mark.skipif(not ROM_PATH.is_file(), reason="no dump (clone without ROM)")


@needs_rom
def test_ndsrom_save_identity():
    orig = ROM_PATH.read_bytes()
    assert ndsrom.save(ndspy.rom.NintendoDSRom(orig), orig) == orig


@needs_rom
def test_identity_build_in_memory(tmp_path):
    orig = ROM_PATH.read_bytes()
    built = build.build_bytes(orig, repack_all=True)
    out_path = tmp_path / "identity.nds"
    out_path.write_bytes(built)

    assert len(built) == len(orig)
    assert hashlib.sha1(built).hexdigest() == hashlib.sha1(orig).hexdigest()
    assert built == orig


@needs_rom
def test_identity_unpack_repack_disk(tmp_path):
    orig = ROM_PATH.read_bytes()
    unpack_dir = tmp_path / "unpacked"
    built = build.build_bytes(orig, unpack_dir=unpack_dir)

    assert (unpack_dir / "arm9.bin").is_file()
    assert (unpack_dir / "arm7.bin").is_file()
    assert len(build.iter_nitrofs_paths(ndspy.rom.NintendoDSRom(orig))) == 2791
    assert len(built) == len(orig)
    assert built == orig
