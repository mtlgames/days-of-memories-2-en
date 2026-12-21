"""One-command check: every test under tests/, plus batches.py check once the script exists. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

steps = [[sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests"]]
if (ROOT / "tools" / "batches.py").is_file() and (ROOT / "script").is_dir():
    steps.append([sys.executable, "-X", "utf8", "tools/batches.py", "check"])

for cmd in steps:
    if subprocess.run(cmd, cwd=ROOT).returncode:
        sys.exit(f"FAILED: {' '.join(cmd[3:])}")
print("check ok")
