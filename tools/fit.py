"""Width gate: every English string, wrapped the way the engine does it, against the box it lands in (docs/boxes.tsv).

    python -X utf8 tools/fit.py            lint `en` in script/, write work/text.tsv, then run the skill's boxes.py
    python -X utf8 tools/fit.py --text "Some line"     show one dialogue line wrapped, with pixel widths

docs/boxes.tsv is boxes.py's format; the limits this lint reads are the "px=.. lines=.. bytes=.." words in its note.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import font_en  # noqa: E402
import insert  # noqa: E402

BOXES = ROOT / "docs" / "boxes.tsv"
TEXT = ROOT / "work" / "text.tsv"
NAME = "Wwwwwww"  # widest name the player can type (engine.NAME_LEN letters)
CODE = re.compile(r"\{[^}]*\}")
BREAK_AFTER = "\u2026\u2014"  # hook_char may also start a new line at a letter that follows one of these
SOUND_END = {"4": 0x0203D92C, "5": 0x020377BC, "6": 0x0203A9E0}  # sound titles come before the ending titles
BY_ID = {
    "arm9:0x02032C44": "name_noun", "arm9:0x02032C78": "name_noun", "arm9:0x02032C80": "name_noun",
    "arm9:0x02032C4C": "name_tail", "arm9:0x02032C64": "name_line2", "arm9:0x02032CD8": "map_prompt",
    "arm9:0x02032B94": "choice", "arm9:0x02032D20": "thanks", "arm9:0x02032D30": "thanks",
    "arm9:0x02032D44": "notice", "arm9:0x02032D60": "notice",
    "arm9:0x02035BE4": "reset_word", "arm9:0x0203F218": "reset_word", "arm9:0x02035BEC": "slot_broken",
    "arm9:0x02035C3C": "slot_story", "arm9:0x02035C60": "slot_label",
    "arm9:0x02035C64": "hint_verb", "arm9:0x02035C6C": "hint_verb", "arm9:0x02035C74": "hint_tail",
    "arm9:0x02035C94": "ending_row", "arm9:0x02035CD0": "sound_row",
    "arm9:0x02035CA8": "hint_bar", "arm9:0x02035CE4": "hint_bar",
}
SAME = {"dialogue", "choice", "speaker", "profile", "credit", "save_error", "mc_name"}
# Strings drawn one after the other: their widest members together must fit the px of the last group.
JOINED = [("name_noun", "name_tail"), ("hint_verb", "hint_tail")]


def group_of(e: dict) -> str:
    if e["id"] in BY_ID:
        return BY_ID[e["id"]]
    if e["box"] == "ending":
        return "sound_row" if int(e["addr"], 16) < SOUND_END[e["scen"]] else "ending_row"
    if e["box"] == "label":
        return "slot_label"
    if e["box"] == "ui":
        return "slot_time"
    if e["box"] in SAME:
        return e["box"]
    raise ValueError(f"{e['id']}: no box group for {e['box']}")


def limits(note: str) -> dict[str, int]:
    return {k: int(v) for k, v in re.findall(r"\b(px|lines|bytes)=(\d+)", note)}


def width(text: str, adv: dict[str, int]) -> int:
    """Pixels; anything outside the VWF font is a 12 px glyph."""
    return sum(adv.get(c, 12) for c in text)


def drawn(text: str) -> str:
    """As drawn: names at their widest, line breaks as newlines, other codes gone."""
    text = re.sub(r"\{(?:fam|giv)\}", NAME, text)
    return CODE.sub("", re.sub(r"\{[nr]\}", "\n", text))


def wrap(text: str, px: int, adv: dict[str, int]) -> list[str]:
    out = []
    for para in drawn(text).split("\n"):
        line = ""
        for word in re.findall(rf" ?(?:[^ {BREAK_AFTER}]*[{BREAK_AFTER}]+|[^ {BREAK_AFTER}]+)| ", para):
            if line and width(line + word, adv) > px and (word[0] == " " or word[0].isalpha()):
                out.append(line)
                line = word[1:] if word[0] == " " else word
            else:
                line += word
        out.append(line)
    return out


def check(e: dict, group: str, lim: dict[str, int], adv: dict[str, int]) -> list[str]:
    bad = []
    if group == "dialogue":
        for i, page in enumerate(e["en"].split("{page}"), 1):
            got = wrap(page, lim["px"], adv)
            if len(got) > lim["lines"]:
                bad.append(f"page {i} is {len(got)} lines, box holds {lim['lines']}")
            bad += [f"{width(l, adv)} px, box is {lim['px']}: {l}" for l in got if width(l, adv) > lim["px"]]
        return bad
    got = drawn(e["en"]).replace("#", "\n").split("\n") if group == "choice" else drawn(e["en"]).split("\n")
    if "lines" in lim and len(got) > lim["lines"]:
        bad.append(f"{len(got)} lines, box holds {lim['lines']}")
    if "bytes" in lim and len(e["en"]) > lim["bytes"]:
        bad.append(f"{len(e['en'])} letters, field holds {lim['bytes']}")
    return bad + [f"{width(l, adv)} px, box is {lim['px']}: {l}" for l in got if width(l, adv) > lim["px"]]


def entries():
    for path in [insert.SCRIPT / "arm9.json", *sorted(insert.SCRIPT.glob("[456]/*.json"))]:
        yield from (e for e in insert.load(path) if e["box"] != "name_entry_jp")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text")
    args = ap.parse_args()
    adv = {ch: a for ch, a, _ in font_en.load().values()}
    rows = [l.split("\t") for l in BOXES.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    lim = {r[0]: limits(r[4]) for r in rows}
    if args.text:
        for l in wrap(args.text, lim["dialogue"]["px"], adv):
            print(f"{width(l, adv):4} {l}")
        return 0
    errors, tsv, widest = [], [], {}
    for e in entries():
        g = group_of(e)
        tsv.append("\t".join([e["id"], g, *(drawn(e[k]).replace("\n", "\\n") for k in ("jp", "en"))]))
        if e["en"] and g in lim:
            errors += [f"{e['id']} [{g}] {m}" for m in check(e, g, lim[g], adv)]
            widest[g] = max(widest.get(g, 0), width(drawn(e["en"]), adv))
    for a, b in JOINED:
        if a in widest and b in widest and widest[a] + widest[b] > lim[b]["px"]:
            errors.append(f"{a} + {b}: {widest[a] + widest[b]} px together, box is {lim[b]['px']}")
    TEXT.parent.mkdir(exist_ok=True)
    TEXT.write_text("\n".join(tsv) + "\n", encoding="utf-8")
    print("\n".join(errors[:200]))
    print(f"fit: {len(tsv)} strings, {len(errors)} too wide")
    skill = subprocess.run([sys.executable, str(ROOT / "tools" / "skill.py")], capture_output=True, text=True, check=True)
    gate = [sys.executable, "-X", "utf8", f"{skill.stdout.strip()}/scripts/boxes.py", str(TEXT), str(BOXES), "--root", str(ROOT)]
    return 1 if subprocess.run(gate).returncode or errors else 0


if __name__ == "__main__":
    sys.exit(main())
