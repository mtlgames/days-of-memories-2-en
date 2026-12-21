import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not any((ROOT / "rom").glob("*.nds")), reason="no dump (clone without ROM)")
def test_dump_matches_rom_sha1():
    r = subprocess.run([sys.executable, "tools/check_rom.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
