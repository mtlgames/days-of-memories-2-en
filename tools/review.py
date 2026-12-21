"""Per-batch translation review through the harness's review agent (review_agent.py), in parallel.

    python -X utf8 tools/review.py b001 b002 ... [--jobs 4] [--spec antigravity:gemini-helium-high]

For each batch: writes work/review/bNNN.txt (pairs), runs the reviewer with docs/reviewer-brief.md and the file
paths, saves its report to work/review/bNNN.report.md and prints the Assessment line. The controller fixes
Critical/Important and records docs/review.tsv.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SPEC = "antigravity:gemini-helium-high"


def review(batch, spec):
    pairs = ROOT / f"work/review/{batch}.txt"
    report = ROOT / f"work/review/{batch}.report.md"
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "check", batch], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode or not (ROOT / f"work/tl/{batch}.out.tsv").exists():
        return f"{batch}: skipped: no passing translator output yet"
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", batch, "--out", str(pairs)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        return f"{batch}: pairs failed: {r.stderr.strip()[-200:]}"
    brief = (ROOT / "docs/reviewer-brief.md").read_text(encoding="utf-8")
    prompt = (f"{brief}\n\n## Dispatch\nRepo root: {ROOT.as_posix()}. Batch {batch}.\n"
              f"- Pairs file: {pairs.as_posix()}\n- Glossary: {(ROOT / 'glossary.md').as_posix()}\n"
              f"- Style reference: {(ROOT / 'docs/style-reference.md').as_posix()}\n"
              f"- Synopsis (who is who): {(ROOT / 'docs/synopsis.md').as_posix()}\n"
              "Read every file yourself with your file-view and search tools only: never run a shell command or "
              "script (headless mode denies them and the review is lost). Do not edit anything. Your final message is the report in the format above.")
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", spec, "--out", str(report)],
                       cwd=ROOT, input=prompt.encode("utf-8"), capture_output=True)
    if r.returncode or not report.exists():
        return f"{batch}: review failed: {r.stderr.decode('utf-8', 'replace').strip()[-300:]}"
    text = report.read_text(encoding="utf-8")
    tail = text[text.rfind("Assessment"):] if "Assessment" in text else text[-200:]
    return f"{batch}: " + " ".join(tail.split())[:200]


def main(argv):
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 4
    spec = argv[argv.index("--spec") + 1] if "--spec" in argv else SPEC
    batches = [a for a in argv if a.startswith("b") and a[1:].isdigit()]
    with ThreadPoolExecutor(jobs) as ex:
        for line in ex.map(lambda b: review(b, spec), batches):
            print(line, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
