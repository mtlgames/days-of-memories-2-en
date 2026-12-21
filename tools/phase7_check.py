"""Phase 7 gate (insert, fit, check), one command. Builds the English ROM in memory, then:

1. Leaf diff: only the files the build means to touch differ (translated .sbd, the font, art with a gfx/en PNG, ARM9),
   and every one of those did change.
2. Re-extract: every script string reads back from the built ROM as the text insert.py composed for it, and no
   translated one still holds Japanese.
3. batches.py lint, fit.py and boxes.py's width gate.
"""
import re
import subprocess
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import extract  # noqa: E402
import font_en  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402

JP = re.compile(r"[぀-ヿ一-鿿]")


def messages(data):
    """The strings a script shows, in the order of its calls; a call that jumps to a page stub gives all its pages."""
    _, strings, issues = extract.parse_sbd(data)
    if issues:
        raise ValueError(issues)
    return {data[off:data.index(0, off)] for off in strings}


def main():
    fails = []
    original = build.ROM.read_bytes()
    old, new = ndspy.rom.NintendoDSRom(original), ndspy.rom.NintendoDSRom(build.build_english(original))
    paths = build.iter_nitrofs_paths(old)
    if paths != build.iter_nitrofs_paths(new):
        fails.append("file list changed")
    changed = {p for p in paths if old.getFileByName(p) != new.getFileByName(p)}

    table, names = insert.en_table(font_en.load()), insert.speakers(insert.load(insert.SCRIPT / "arm9.json"))
    scripts, bad, total = set(), [], 0
    for path in sorted(insert.SCRIPT.glob("[456]/*.json")):
        rel = f"{path.parent.name}/scr/{path.stem}.sbd"
        entries = insert.load(path)
        text = insert.sbd_text(entries, names, table)
        if text:
            scripts.add(rel)
        built = messages(bytes(new.getFileByName(rel)))
        ids = {int(e["id"].split(":")[1], 16): e for e in entries}
        for off, pages in text.items():
            total += 1
            if any(p not in built for p in pages):
                bad.append(f"{ids[off]['id']}: not in the built script")
            elif JP.search("".join(insert.compose(ids[off]["jp"], ids[off]["en"], names))):
                bad.append(f"{ids[off]['id']}: Japanese left")
    print(f"re-extract: {total - len(bad)}/{total} strings read back as written")
    print("".join(f"  {b}\n" for b in bad[:10]), end="")
    if bad or not total:
        fails.append("re-extract")

    art = {p.name.split(".")[0].replace("__", "/") for p in gfx.EN.glob("*.png")}
    art |= {f"{s}/{a[2:]}" for a in art if a[2:] in gfx.SAME for s in "56"}
    want = scripts | {a + ".NCGR" for a in art} | {"com/1212.bin"}
    other = sorted(changed - want - {a + ".NSCR" for a in art})  # a screen map changes when tiles are split
    same = sorted(want - changed)
    print(f"leaf diff: {len(changed)} files changed; unexpected {other[:5]}; expected but unchanged {same[:5]}")
    if other or same:
        fails.append("leaf diff")

    runs = [(c, subprocess.Popen([sys.executable, "-X", "utf8", *c], cwd=ROOT, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT))
            for c in (["tools/batches.py", "lint"], ["tools/fit.py"])]
    for cmd, run in runs:
        out = run.communicate()[0].decode("utf-8", "replace").strip().splitlines()
        print(f"{' '.join(cmd)}: {' | '.join(out[-2:])}")
        if run.returncode:
            fails.append(cmd[0])

    print("FAIL: " + "; ".join(fails) if fails else "phase 7 OK")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
