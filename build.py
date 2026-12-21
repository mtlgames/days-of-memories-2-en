"""Build build/dom2_en.nds from the checked dump.

shortcut: copies the dump unchanged until the identity build (phase 3) adds unpack/repack and insertion.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402

ROM = ROOT / "rom" / "Days of Memories 2 (Japan).nds"
OUT = ROOT / "build" / "dom2_en.nds"

if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROM, OUT)
    print(f"built {OUT.relative_to(ROOT)}")
