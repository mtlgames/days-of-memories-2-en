"""One-command check: every test file under tests/, batches.py check and gfx.py check, side by side. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

steps = [["-m", "pytest", "-q", str(p.relative_to(ROOT))] for p in sorted((ROOT / "tests").glob("test_*.py"))]
steps += [["tools/batches.py", "check"], ["tools/gfx.py", "check"]]
runs = [(cmd, subprocess.Popen([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT)) for cmd in steps]
failed = []
for cmd, run in runs:
    print(run.communicate()[0].decode("utf-8", "replace").strip())
    if run.returncode:
        failed.append(" ".join(cmd))
if failed:
    sys.exit(f"FAILED: {', '.join(failed)}")
print("check ok")
