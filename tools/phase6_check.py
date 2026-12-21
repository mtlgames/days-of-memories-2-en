"""Phase 6 (Translate) done-when, one command (docs/status.json):

1. `batches.py lint`: every Japanese line has checked English (or a script/keep_jp.txt reason).
2. Every batch work/tl/bNNN.tsv has a reviewer verdict `ok` or `fixed` in docs/review.tsv.
3. Story pass: every chapter `ok` or `fixed` (qa_gate.py on work/qa/story).
4. Graphics: `gfx.py check` imports every PNG, and every surveyed asset (gfx.TEXT) has one.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
from skill import SKILL  # noqa: E402


def run(name, *cmd):
    r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    print(f"{name}: " + " | ".join((r.stdout + r.stderr).strip().splitlines()[-2:]))
    return [name] if r.returncode else []


def main():
    fails = run("lint", "tools/batches.py", "lint")
    fails += run("gfx", "tools/gfx.py", "check")
    fails += run("story", f"{SKILL}/scripts/qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts")

    batches = [p.stem for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")]
    review = ROOT / "docs/review.tsv"
    rows = dict(line.split("\t")[:2] for line in review.read_text(encoding="utf-8").splitlines()) if review.exists() else {}
    left = sorted(b for b in batches if rows.get(b) not in ("ok", "fixed"))
    print(f"review: {len(batches) - len(left)}/{len(batches)} batches ok or fixed")
    if left or not batches:
        fails.append(f"review {left[:10]}")

    left = [a for a in gfx.TEXT if not list(gfx.EN.glob(a.replace("/", "__") + ".*"))]
    print(f"graphics: {len(gfx.TEXT) - len(left)}/{len(gfx.TEXT)} surveyed assets redrawn")
    if left:
        fails.append(f"graphics {left}")

    print("FAIL: " + "; ".join(fails) if fails else "phase 6 OK")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
