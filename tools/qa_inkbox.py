"""Phase-8 centring gate: text in centred buttons, measured with the skill's inkbox.py on the menu tour's shots.

    python -X utf8 tools/qa_inkbox.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

BLUE = ["--ink", "132,231,255", "--diff", "40"]  # letters of an unselected blue button
# (label, shot under work/qa/tour/menus, rects inside one button's border each, inkbox options)
CHECKS = [
    ("config: Save", "s4_config/m00.png", ["66,228,124,15"], ["--ink", "255,255,255", "--diff", "40"]),
    ("config: Load, Message Speed", "s4_config/m00.png", ["66,260,124,15", "66,292,124,13"], BLUE),
    ("overwrite: Yes, No", "s4_save/m02.png", ["66,300,45,13", "146,300,45,13"], BLUE),
    ("name entry: OK, Default, Delete", "s4_name/m01.png", ["10,366,52,13", "74,366,44,13", "122,366,44,13"],
     ["--ink", "255,255,255", "--diff", "40"]),
    ("extra menu: Album, Endings, Sound", "s4_extra/m00.png", ["122,203,116,34", "70,259,116,34", "18,315,116,34"],
     ["--ink", "189,239,255", "--diff", "30"]),
]


def main():
    bad = []
    for label, shot, rects, options in CHECKS:
        path = ROOT / "work/qa/tour/menus" / shot
        r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/inkbox.py", str(path), *rects, "--tol", "3",
                            *options], capture_output=True, text=True, encoding="utf-8")
        print("ok  " if r.returncode == 0 else "FAIL", label, "|", " | ".join((r.stdout + r.stderr[-200:]).split("\n")))
        if r.returncode:
            bad.append(label)
    print(f"qa_inkbox: {len(CHECKS) - len(bad)} of {len(CHECKS)} screens centred")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
