"""Phase-8 text tour: every message and choice of every script, drawn by the game in its own boxes.

    python -X utf8 tools/tour.py [--jp] [--jobs 6] [--only 4_00 ..]

The first script of each story is replaced (in a copy of build/dom2_en.nds) by one that only holds message and choice
calls, taken from the real scripts; warp.lua starts it and tour.lua shoots each page. --jp: the same lines from the
original ROM. Out: work/qa/tour[_jp]/runs/<story>_<nn>/ and sheets/<story>_<nn>_<mm>.png (text-box crops, GROUP a sheet),
runs/<name>/strings.tsv (`entry id<TAB>pc`) for textcover.py. A run whose script bytes did not change is kept.
"""
import argparse
import functools
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ndspy.rom
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import extract  # noqa: E402
import font_en  # noqa: E402
import insert  # noqa: E402
from skill import SKILL  # noqa: E402

FIRST = {"4": "OP_0701_1", "5": "opening", "6": "OP_01"}  # the script New Game runs
CALLS, BYTES = 280, 30000  # per run; the game reads string offsets as signed 16-bit, past 0x7FFF text is garbage
GROUP, COLS = 40, 2
BOX = (0, 121, 256, 192)  # name plate and text box
CHOICE = (0, 192, 256, 384)
PLACES = {"4": (12, 12), "5": (14, 15), "6": (15, 10)}  # story: the set-variable subop, place numbers (0 = none)
PLACE_BOX = (0, 180, 256, 224)


def calls(rom, story, jp):
    """[(entry id, subop, call bytes without the string, string argument, string bytes)] in script order."""
    table = insert.en_table(font_en.load())
    names = insert.speakers(insert.load(insert.SCRIPT / "arm9.json"))
    out = []
    for path in sorted((insert.SCRIPT / story).glob("*.json")):
        data = bytes(rom.getFileByName(f"{story}/scr/{path.stem}.sbd"))
        entries = insert.load(path)
        ids = {int(e["id"].split(":")[1], 16): e["id"] for e in entries}
        _, strings, _ = extract.parse_sbd(data)
        text = {} if jp else insert.sbd_text(entries, names, table)
        rows = []
        for off, refs in strings.items():
            pc, subop, arg = min(refs)
            if subop < 0 or off not in ids:
                continue
            call = data[pc:pc + 3 + 3 * data[pc + 2]]
            for page in text.get(off) or [data[off:data.index(0, off)]]:
                rows.append((pc, ids[off], subop, call, arg, page))
        out += [r[1:] for r in sorted(rows, key=lambda r: r[0])]
    return out


@functools.cache
def speaker_ids(story):
    """{dialogue entry id: the ARM9 id of its speaker's name}"""
    arm9 = insert.load(insert.SCRIPT / "arm9.json")
    names = insert.speakers(arm9)
    plate = {e["jp"]: e["id"] for e in arm9 if e["box"] == "speaker" and e["scen"] == story}
    out = {}
    for path in (insert.SCRIPT / story).glob("*.json"):
        for e in insert.load(path):
            if e["box"] == "dialogue" and (who := insert.split_jp(e["jp"], names)[1]) in plate:
                out[e["id"]] = plate[who]
    return out


def prologue(rom, story):
    """The first script's ops before its first message: they fade the screen in."""
    data, pc = bytes(rom.getFileByName(f"{story}/scr/{FIRST[story]}.sbd")), 5
    out = b""
    while not (data[pc] == 3 and data[pc + 1] == 0):
        if data[pc] == 2:
            pc = struct.unpack_from("<H", data, pc + 1)[0]
            continue
        size = 1 if data[pc] == 0x40 else 3 + 3 * data[pc + 2]
        op = data[pc:pc + size]
        if data[pc] not in (3, 0x40) or 3 in op[3::3]:
            raise ValueError(f"{FIRST[story]}: op {op.hex()} at {pc:X} before the first message")
        out, pc = out + op, pc + size
    return out


def places(rows, story):
    """One line per place name: set the place variable (script variable 10), then the story's first message."""
    subop, count = PLACES[story]
    _, _, msg, arg, text = next(r for r in rows if r[1] == 0)
    sets = [struct.pack("<BBBBHBH", 3, subop, 2, 1, 10, 0, n) for n in range(count)]
    return [(f"place {n}", 0, op + msg, arg + len(op) // 3, text) for n, op in enumerate(sets)]


def scripts(rows, first):
    """Split the calls into .sbd files: [(bytes, [(pc after the call, entry id, subop)])]."""
    out, part, size = [], [], 0
    for r in rows:
        if part and (len(part) == CALLS or size + len(r[2]) + len(r[4]) + 1 > BYTES):
            out.append(part)
            part, size = [], 0
        part.append(r)
        size += len(r[2]) + len(r[4]) + 1
    out.append(part)
    return [sbd(p, first) for p in out]


def sbd(part, first):
    code, pool, index = bytearray(first), bytearray(), []
    base = 5 + len(first) + sum(len(r[2]) for r in part) + 1
    for key, subop, call, arg, text in part:
        call = bytearray(call)
        struct.pack_into("<H", call, 3 + arg * 3 + 1, base + len(pool))
        code += call
        index.append((5 + len(code), key, subop))
        pool += text + b"\0"
    body = bytes(code) + b"\x41" + bytes(pool)
    return struct.pack("<BHH", 1, 5 + len(body), 5) + body, index


def run(name, data, index, source, out, jp, press=5):
    """Play one script; a list of problems."""
    folder = out / "runs" / name
    mark = hashlib.sha1(data + source + b"".join((ROOT / f"tools/debug/{n}.lua").read_bytes() for n in ("warp", "tour")))
    done = folder / "done.txt"
    if done.exists() and done.read_text() == mark.hexdigest():
        for sheet in (out / "sheets").glob(f"{name}_*.png"):
            sheet.touch()  # same script, code and font: what the current build would draw (qa_gate reads the date)
        return []
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    story = name[0]
    rom = ndspy.rom.NintendoDSRom(source_rom(jp).read_bytes())
    rom.setFileByName(f"{story}/scr/{FIRST[story]}.sbd", data)
    nds = folder / "tour.nds"
    nds.write_bytes(rom.save())
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(nds), "--out", str(folder / "shots"),
                        "--script", "tools/debug/warp.lua", "--script", "tools/debug/tour.lua",
                        "--var", f"SCENE='s{story}_dialogue'", "--var", "NO_KEYS=1",
                        "--var", f"PRESS={press}", "--frames", str(3000 + 120 * len(index)), "--stall", "300"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    nds.unlink()
    shots = {int(p.stem[1:], 16): p for p in (folder / "shots").glob("p*.png")}
    _, sbd_strings, _ = extract.parse_sbd(data)
    inline = set()  # dialogue calls without {eol}: the game appends the next call without waiting
    for off, refs in sbd_strings.items():
        if not jp and b"\x0b" not in data[off:data.index(0, off)]:
            for pc, subop, _ in refs:
                if subop == 0:
                    inline.add(pc + 3 + 3 * data[pc + 2])
    shown = {}
    for i, (pc, key, subop) in enumerate(index):
        target = pc if pc in shots else (index[i + 1][0] if pc in inline and i + 1 < len(index) else pc)
        if target in shots:
            shown[pc] = target
    missing = [f"{key} (pc {pc:X})" for pc, key, _ in index if pc not in shown]
    if missing and press < 30:
        return run(name, data, index, source, out, jp, press + 7)
    if missing:
        return [f"{name}: {len(missing)} of {len(index)} lines have no shot, first {missing[0]}; {r.stdout[-300:]}"]
    plates = speaker_ids(story)
    rows = {key: shown[pc] for pc, key, _ in index}
    rows |= {plates[key]: shown[pc] for pc, key, _ in index if key in plates}  # the page shows its speaker's name plate too
    (folder / "strings.tsv").write_text("".join(f"{key}\t{pc:X}\n" for key, pc in rows.items()), encoding="utf-8")
    sheets(name, index, {pc: shots[t] for pc, t in shown.items()}, out / "sheets")
    for p in shots.values():
        p.unlink()
    done.write_text(mark.hexdigest())
    return []


def sheets(name, index, shots, out):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob(f"{name}_*.png"):
        old.unlink()
    kinds = [("", PLACE_BOX if name.endswith("places") else BOX, GROUP, COLS, [i for i in index if i[2] == 0]),
             ("choice", CHOICE, 12, 2, [i for i in index if i[2] != 0])]
    for tag, box, group, cols, rows in kinds:
        w, h = box[2] - box[0], box[3] - box[1] + 10
        for k in range(0, len(rows), group):
            part = rows[k:k + group]
            page = Image.new("RGB", (w * cols, h * -(-len(part) // cols)), "white")
            draw = ImageDraw.Draw(page)
            for i, (pc, key, _) in enumerate(part):
                x, y = i % cols * w, i // cols * h
                draw.text((x + 2, y - 1), key, fill="black")
                with Image.open(shots[pc]) as shot:
                    page.paste(shot.convert("RGB").crop(box), (x, y + 10))
            page.resize((page.width * 2, page.height * 2), 0).save(out / f"{name}_{tag}{k // group:02d}.png")


def source_rom(jp):
    return build.ROM if jp else build.OUT


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    out = ROOT / ("work/qa/tour_jp" if args.jp else "work/qa/tour")
    original = ndspy.rom.NintendoDSRom(build.ROM.read_bytes())
    # what else a page depends on: the engine and font, both in the ROM's code and font file
    source = ndspy.rom.NintendoDSRom(source_rom(args.jp).read_bytes())
    engine = bytes(source.arm9) + bytes(source.getFileByName("com/1212.bin"))
    engine = hashlib.sha1(engine).digest()
    art = b"".join(bytes(source.getFileByName(f"{s}/sys/obj_{n}.NCGR")) for s in FIRST for n in ("01", "03"))
    jobs = []
    for s in FIRST:
        rows, first = calls(original, s, args.jp), prologue(original, s)
        jobs += [(f"{s}_{n:02d}", *script) for n, script in enumerate(scripts(rows, first))]
        jobs.append((f"{s}_places", *sbd(places(rows, s), first)))
    print(f"{len(jobs)} runs, {sum(len(j[2]) for j in jobs)} pages", flush=True)
    if args.only:
        jobs = [j for j in jobs if j[0] in args.only]
    bad = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for problems in pool.map(lambda j: run(*j, engine + (art if "places" in j[0] else b""), out, args.jp), jobs):
            for p in problems:
                print(p, flush=True)
                bad.append(p)
    print(f"tour: {len(jobs) - len(bad)} of {len(jobs)} runs complete")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
