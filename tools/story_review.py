"""Story pass through the review agent: one reviewer per chapter, verdicts recorded with qa_gate.

    python -X utf8 tools/story_review.py [CHAPTER ...] [--jobs 4] [--spec antigravity:gemini-helium-high]

Regenerates work/qa/story/chapters (batches.py chapters) and the manifest (qa_gate init), then for each chapter
with no current verdict (or the ones named): runs the reviewer with docs/story-reviewer-brief.md, saves
work/qa/story/reports/<chapter>.md and records it with `qa_gate.py verdict` (Minors to docs/polish.md).
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

STORY = ROOT / "work/qa/story"
GATE = f"{SKILL}/scripts/qa_gate.py"


def py(*cmd, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True, **kw)


def review(chapter, spec):
    path = STORY / "chapters" / f"{chapter}.txt"
    report = STORY / "reports" / f"{chapter}.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    brief = (ROOT / "docs/story-reviewer-brief.md").read_text(encoding="utf-8")
    prompt = (f"{brief}\n\n## Dispatch\nRepo root: {ROOT.as_posix()}. Chapter {chapter}.\n"
              f"- Chapter file: {path.as_posix()}\n- Synopsis: {(ROOT / 'docs/synopsis.md').as_posix()}\n"
              f"- Style reference: {(ROOT / 'docs/style-reference.md').as_posix()}\n"
              f"- Glossary: {(ROOT / 'glossary.md').as_posix()}\n"
              "Read every file yourself with your file-view and search tools only: never run a shell command or "
              "script (headless mode denies them and the review is lost). Do not edit anything. Your final message "
              "is the report in the format above, ending with the Assessment line (`ok` or `issue`).")
    r = py(f"{SKILL}/scripts/review_agent.py", spec, "--out", str(report), input=prompt.encode("utf-8"))
    if r.returncode or not report.exists():
        return f"{chapter}: review failed: {r.stderr.decode('utf-8', 'replace').strip()[-300:]}"
    return record(chapter)


def record(chapter):
    """The report's verdict. A remark after "None." is no finding, but qa_gate would count it as one: drop it."""
    report = STORY / "reports" / f"{chapter}.md"
    text = report.read_text(encoding="utf-8")
    report.write_text(re.sub(r"(?m)^(?:[-*] )?None\..*$", "None.", text), encoding="utf-8", newline="\n")
    r = py(GATE, "verdict", str(report), str(STORY / "verdicts" / f"{chapter}.tsv"), "--polish", "docs/polish.md",
           text=True, encoding="utf-8")
    return f"{chapter}: " + " ".join((r.stdout + r.stderr).split())[-200:]


def main(argv):
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 4
    spec = argv[argv.index("--spec") + 1] if "--spec" in argv else "antigravity:gemini-helium-high"
    named = [a for a in argv if not a.startswith("--") and a not in (str(jobs), spec)]
    for cmd in (["tools/batches.py", "chapters"],
                [GATE, "init", str(STORY / "manifest.tsv"), str(STORY / "chapters"), "--glob", "*.txt"]):
        r = py(*cmd, text=True, encoding="utf-8")
        if r.returncode:
            sys.exit(f"{cmd[0]} failed: {(r.stdout + r.stderr)[-400:]}")
    if not named:
        r = py(GATE, "todo", str(STORY / "manifest.tsv"), str(STORY / "verdicts"), "--size", "1", text=True,
               encoding="utf-8")
        named = [ln.split("\t")[0].strip() for ln in r.stdout.splitlines() if ln.strip() and "\t" in ln]
    print(f"{len(named)} chapters to review", flush=True)
    with ThreadPoolExecutor(jobs) as ex:
        for line in ex.map(lambda c: review(c, spec), named):
            print(line, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
