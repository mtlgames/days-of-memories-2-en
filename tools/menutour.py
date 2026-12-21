"""Phase-8 menu tour: every menu, list page, tab, map label and prompt, reached with warp.lua and shot whole.

    python -X utf8 tools/menutour.py [--jp] [--jobs 6] [--only s4_album ..]

Out: work/qa/tour[_jp]/menus/<case>/ and one sheet per case in work/qa/tour[_jp]/sheets/menu_<case>.png.
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import font_en  # noqa: E402
import insert  # noqa: E402
from skill import SKILL  # noqa: E402

# case: (warp scene, first frame for the steps, steps)
CASES = {"launcher": ("launcher", 450, "128,62")}
for s in "456":
    CASES |= {
        f"s{s}_title": (f"s{s}_title", 500, "-"),
        f"s{s}_name": (f"s{s}_name", 450, "180,32 24,60 48,60 36,180 36,180 36,180"),
        f"s{s}_extra": (f"s{s}_extra", 450, "180,28 128,84 76,140"),
        f"s{s}_album": (f"s{s}_album", 700, " ".join(f"{x},{y}" for y in (25, 75, 122) for x in (44, 128, 212)
                                                      if (x, y) != (44, 25))),  # a tap on the selected folder opens it
        f"s{s}_endings": (f"s{s}_endings", 450, "- 31,16 79,16 79,16 127,16 127,16"
                          + (" 175,16 175,16 223,16 223,16" if s == "5" else " 175,16 175,16" if s == "6" else "")),
        f"s{s}_sound": (f"s{s}_sound", 450, "- 35,16 91,16 91,16 147,16 147,16"
                        + (" 203,16 203,16" if s == "6" else "")),
        f"s{s}_map": (f"s{s}_map", 850, " ".join(f"35,{y}" for y in range(40, 181, 20))),
        f"s{s}_config": (f"s{s}_config", 1000, "128,114 128,83 50,182 -"),
        f"s{s}_credits": (f"s{s}_dialogue", 700, " ".join("-" * 30)),
    }
CREDITS = {"4": "Alba_X05", "5": "ai_X04", "6": "ES_0731_Alice"}  # the scripts credrom.py starts at the staff roll
CASES |= {
    "s4_log": ("s4_log", 1050, "-"),
    "s4_save": ("s4_save", 1080, "128,50 128,50 128,50 128,50 160,10 224,10"),
    **{f"s{s}_stress_load": (f"s{s}_load", 700, "160,10 224,10 96,10") for s in "456"},
    "s4_load": ("s4_load", 700, "160,10 224,10 96,10 128,50 128,50 -"),
}


def scenes():
    out = {}
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line and line[0] != "#":
            name, flag = line.split("\t")[:2]
            out[name] = flag.split("=")
    return out


def cover(folder):
    """strings.tsv and TEXT lines for textcover.py: the ARM9 strings whose text this run drew."""
    log = folder / "log.txt"
    drawn = [bytes.fromhex(s) for s in re.findall(r"STR (\w+)", log.read_text(encoding="utf-8", errors="replace"))]
    table, rows = insert.en_table(font_en.load()), []
    for e in insert.load(insert.SCRIPT / "arm9.json"):
        parts = [table.encode(p) for p in re.split(r"%\w+|#|\{n\}", e["en"] or e["jp"]) if p.strip()]
        if parts and all(any(p in d if len(p) > 3 else p == d for d in drawn) for p in parts):
            rows.append((e["id"], int(e["addr"], 16)))
    (folder / "strings.tsv").write_text("".join(f"{i}\t{a:X}\n" for i, a in rows), encoding="utf-8")
    with log.open("a", encoding="utf-8") as f:
        f.writelines(f"TEXT {a:X}\n" for _, a in rows)


def run(case, out, rom):
    scene, start, steps = CASES[case]
    gap, extra = 60, []
    if case.endswith("credits"):  # a throwaway copy whose endings start at the staff roll
        roll = out / f"{case}.nds"
        subprocess.run([sys.executable, "-X", "utf8", "tools/debug/credrom.py", str(rom), str(roll)], cwd=ROOT, check=True,
                       capture_output=True)
        rom, gap = roll, 150
        extra = ["--var", f"VIEW_SBD='{CREDITS[case[1]]}'", "--var", "NO_KEYS=1", "--var", f"GAP={gap}"]
    addr, value = scenes()[scene]
    folder = out / "menus" / case
    shutil.rmtree(folder, ignore_errors=True)
    n = len(steps.split())
    if "stress" in case:
        extra = ["--var", "STRESS=1"]
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(folder),
                        "--script", "tools/debug/warp.lua", "--script", "tools/debug/menutour.lua",
                        "--var", f"SCENE='{scene}'", "--var", f"SCENE_FLAG={addr}", "--var", f"SCENE_VAL={value}",
                        "--var", f"START={start}", "--var", f"STEPS='{steps}'",
                        "--frames", str(start + 900 + gap * n), "--debugger", *extra],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    cover(folder)
    shots = sorted(folder.glob("m*.png"))
    if len(shots) != n + 1:
        return f"{case}: {len(shots)} of {n + 1} shots; {r.stdout[-200:]}"
    keep, last = [], None
    for p in shots:
        with Image.open(p) as im:
            im = im.convert("RGB")
        if last is None or im.tobytes() != last:
            keep.append((p.stem, im))
        last = im.tobytes()
    cols = min(2, len(keep))
    page = Image.new("RGB", (260 * cols, 396 * -(-len(keep) // cols)), "white")
    draw = ImageDraw.Draw(page)
    for i, (name, im) in enumerate(keep):
        x, y = i % cols * 260, i // cols * 396
        draw.text((x + 2, y), f"{case} {name}", fill="black")
        page.paste(im, (x, y + 11))
    (out / "sheets").mkdir(parents=True, exist_ok=True)
    page.save(out / "sheets" / f"menu_{case}.png")
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--rom", type=Path)
    args = ap.parse_args()
    out = ROOT / ("work/qa/tour_jp" if args.jp else "work/qa/tour")
    rom = args.rom or (build.ROM if args.jp else build.OUT)
    names = args.only or list(CASES)
    with ThreadPoolExecutor(args.jobs) as pool:
        bad = [p for p in pool.map(lambda c: run(c, out, rom), names) if p]
    print("\n".join(bad + [f"menu tour: {len(names) - len(bad)} of {len(names)} cases complete"]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
