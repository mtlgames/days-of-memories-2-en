"""Phase 8 (QA in the emulator) gate: one command proving all Phase 8 done-when conditions.

    python -X utf8 tools/phase8_check.py

Checks:
  1. tools/check.py (unit tests + batches.py lint)
  2. Cold-boot smoke test on build/dom2_en.nds
  3. Visual QA gate: qa_gate.py check work/qa/manifest.tsv work/qa/verdicts
  4. Text coverage gate: textcover.py work/qa/tour build/strings.tsv --waive docs/text_unshown.tsv
  5. Centred UI box alignment gate: tools/qa_inkbox.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def main() -> int:
    checks = [
        ("tools/check.py", PY + ["tools/check.py"]),
        ("smoke", PY + [f"{SKILL}/scripts/emu.py", "build/dom2_en.nds", "--out", "work/qa/smoke",
                        "--route", "tools/routes/boot.txt", "--smoke"]),
        ("qa_gate", PY + [f"{SKILL}/scripts/qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"]),
        ("textcover", PY + [f"{SKILL}/scripts/textcover.py", "work/qa/tour", "build/strings.tsv",
                            "--waive", "docs/text_unshown.tsv"]),
        ("qa_inkbox", PY + ["tools/qa_inkbox.py"]),
    ]
    fails = []
    for name, cmd in checks:
        print(f"=== {name} ===", flush=True)
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode != 0:
            fails.append(f"{name} (exit {r.returncode})")
    print("\nFAIL: " + "; ".join(fails) if fails else "\nphase 8 OK")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
