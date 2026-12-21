"""Put English text back: .sbd string pools, ARM9 strings (moved to the resident block) and the marker build.

English `en` fields:
  dialogue  body only. The speaker tag before the first {r} and the trailing {eol}{n} come from the Japanese; the
            speaker name comes from its `speaker` entry in script/arm9.json, so the plate lookup always matches.
            {page} splits a line into two messages (same speaker), {n} is a hard line break.
  others    the whole string, control codes included.
"""
import json
import re
import struct
from pathlib import Path

import font_en
from extract import parse_sbd
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
BASE = 0x02000000
TAG = r"(?:\{t1[234]\})*"
HEAD = re.compile(rf"({TAG})((?:(?!\{{(?:r|t1[234]|eol|n)\}}).)+)({TAG}\{{r\}}{TAG})")
TAIL = re.compile(r"(?:\{eol\}|\{n\}|\{r\})*$")
MAX_MSG = 255  # strcpy into a 256-byte stack buffer in 0x0202F2DC; the log ring holds 256 too


def en_table(glyphs) -> Table:
    """jp.tbl plus the VWF glyphs: a VWF glyph wins over the full-width code of the same character."""
    lines = (ROOT / "tbl" / "jp.tbl").read_text(encoding="utf-8").splitlines()
    cmap = font_en.char_map(glyphs)
    taken = {f"{b:02X}" for b in cmap.values()}
    keep = [l for l in lines if l.startswith("#") or not l
            or not (l.split("=", 1)[0] in taken or l.split("=", 1)[1] in cmap)]
    return Table(keep + [f"{b:02X}=" + (r"\s" if ch == " " else ch) for ch, b in cmap.items()])


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["entries"]


def split_jp(jp: str, names) -> tuple[str, str, str, str, str]:
    """-> (tags, speaker, tags + {r}, body, tail); speaker is '' unless the game's plate lookup finds it."""
    tail = TAIL.search(jp)[0]
    core = jp[:len(jp) - len(tail)]
    m = HEAD.match(core)
    if m and (m[2] in names or m[2] in ("{giv}", "{fam}")):
        return m[1], m[2], m[3], core[m.end():], tail
    return "", "", "", core, tail


def compose(jp: str, en: str, names: dict[str, str]) -> list[str]:
    """Full English string(s) for one dialogue entry (one per {page})."""
    pre, who, post, _, tail = split_jp(jp, names)
    head = pre + names.get(who, who) + post if who else ""
    pages = en.split("{page}")
    return [head + p + (tail if i == len(pages) - 1 else "{eol}{n}") for i, p in enumerate(pages)]


def rebuild_sbd(data: bytes, text: dict[int, list[bytes]]) -> bytes:
    """Rewrite the string pool. `text` maps an old string offset to its new string(s); missing ones stay as they are.

    A string with several pages turns each message call into a jump to a stub after the pool that shows the pages one
    by one and jumps back, so every other script offset (saves store them) stays the same.
    """
    _, strings, issues = parse_sbd(data)
    if issues:
        raise ValueError(issues)
    out = bytearray(data[:min(strings)] if strings else data)
    new_off: dict[int, list[int]] = {}
    for off in sorted(strings):
        new_off[off] = []
        for s in text.get(off) or [data[off:data.index(0, off)]]:
            new_off[off].append(len(out))
            out += s + b"\0"
    for off, refs in strings.items():
        for pc, subop, ai in refs:
            if len(new_off[off]) == 1:
                struct.pack_into("<H", out, pc + (3 if subop >= 0 else 1) + ai * 3 + 1, new_off[off][0])
                continue
            if subop != 0:
                raise ValueError("{page} outside a message")
            stub = len(out)
            for o in new_off[off]:
                out += struct.pack("<BBBBH", 3, 0, 1, 3, o)
            out += struct.pack("<BH", 2, pc + 6)
            struct.pack_into("<BH", out, pc, 2, stub)
    if len(out) > 0x7FFF:  # the game reads string offsets as signed 16-bit
        raise ValueError(f"script is {len(out)} bytes, limit 32767")
    struct.pack_into("<H", out, 1, len(out))
    return bytes(out)


def speakers(arm9_entries: list[dict]) -> dict[str, str]:
    """Japanese speaker name -> English (or itself while untranslated)."""
    names: dict[str, str] = {}
    for e in arm9_entries:
        if e["box"] == "speaker":
            en = e["en"] or e["jp"]
            if names.setdefault(e["jp"], en) != en:
                raise ValueError(f"{e['id']}: {e['jp']} is {en!r} here and {names[e['jp']]!r} elsewhere")
    return names


def default_names(arm9_entries: list[dict], table: Table) -> dict[str, tuple[bytes, bytes]]:
    """{scenario: (family, given)}; the family name comes first in each pair of `mc_name` entries."""
    out: dict[str, list[bytes]] = {}
    for e in arm9_entries:
        if e["box"] == "mc_name":
            out.setdefault(e["scen"], []).append(table.encode(e["en"] or e["jp"]))
    return {s: (n[0], n[1]) for s, n in out.items()}


def check_len(eid: str, raw: bytes, room: int) -> None:
    if len(raw) > room:
        raise ValueError(f"{eid}: {len(raw)} bytes, limit {room}")


def sbd_text(entries: list[dict], names: dict[str, str], table: Table) -> dict[int, list[bytes]]:
    out = {}
    for e in entries:
        if not e["en"]:
            # An untranslated line still needs the English speaker name once the ARM9 table has it.
            who = split_jp(e["jp"], names)[1] if e["box"] == "dialogue" else ""
            if names.get(who, who) == who:
                continue
            parts = compose(e["jp"], split_jp(e["jp"], names)[3], names)
        else:
            parts = compose(e["jp"], e["en"], names) if e["box"] == "dialogue" else [e["en"]]
        raws = [table.encode(p) for p in parts]
        for r in raws:
            # {fam}/{giv} are 1 byte here and up to 7 once expanded into the 256-byte log slot.
            check_len(e["id"], r + b"\0" * 6 * (r.count(0x0F) + r.count(0x10)), MAX_MSG)
        out[int(e["addr"], 16)] = raws
    return out


def patch_arm9_text(arm9: bytearray, entries: list[dict], table: Table, at: int) -> bytes:
    """Write fixed-size fields in place, move every other translated string to address `at` on. Returns the pool."""
    pool, seen = bytearray(), {}
    for e in entries:
        if not e["en"]:
            continue
        raw = table.encode(e["en"])
        if e.get("fixed_len"):
            check_len(e["id"], raw, e["fixed_len"] - 1)
            pos = int(e["addr"], 16) - BASE
            arm9[pos:pos + e["fixed_len"]] = raw.ljust(e["fixed_len"], b"\0")
            continue
        if e["box"] == "mc_name":
            continue  # engine.hook_blob copies these
        if raw not in seen:
            seen[raw] = at + len(pool)
            pool += raw + b"\0"
        for p in e["ptrs"]:
            pos = int(p, 16) - BASE
            if struct.unpack_from("<I", arm9, pos)[0] != int(e["addr"], 16):
                raise ValueError(f"{e['id']}: slot {p} does not point at it")
            struct.pack_into("<I", arm9, pos, seen[raw])
    return bytes(pool)


FOX = "The quick brown fox jumps over the lazy dog. "
MARKER_MC = {"4": ("Wwwwwww", "Mmmmmmm"), "5": ("Oosaki", "Shunpei"), "6": ("Li", "Q")}  # widest, typical, shortest


def markers(entries: list[dict], names: dict[str, str]) -> None:
    """Fill every `en` with `<id> The quick brown fox...`, sized by the string's box ([12] would be a hex escape)."""
    default_mc = {s: list(n) for s, n in MARKER_MC.items()}
    for e in entries:
        box, jp = e["box"], e["jp"]
        if box == "name_entry_jp":
            continue
        tag = "<" + e["id"].split("/")[-1].replace(":0x", ":").replace("arm9:0203", "") + ">"
        if box == "dialogue":
            e["en"] = f"{tag} {{giv}} {FOX * 4}"[:135].rstrip()
        elif box == "choice":
            e["en"] = "#".join(f"{tag if n == 0 else ''}{n} {FOX}"[:34].rstrip() for n in range(jp.count("#") + 1))
        elif box == "speaker":
            e["en"] = names[jp]
        elif box == "ending":
            e["en"] = f"{tag} {FOX}"[:31].rstrip()
        elif box == "mc_name":
            e["en"] = default_mc[e["scen"]].pop(0)
        elif "%" in jp or "{color" in jp or "{n}" in jp or "#" in jp:
            # keep formats, colours and line structure: only the Japanese runs change
            e["en"] = re.sub(r"[^\x00-\x7f]+", lambda m: f"{tag}{FOX}"[:max(2, 2 * len(m[0]))], jp)
        else:
            e["en"] = f"{tag} {FOX}"[:max(8, 2 * len(jp))].rstrip()
        if box != "dialogue":
            e["en"] = e["en"].replace("$", "")


def marker_names(arm9_entries: list[dict]) -> dict[str, str]:
    jps = sorted({e["jp"] for e in arm9_entries if e["box"] == "speaker"})
    return {jp: f"<{i}> Mysterious Man"[:20] for i, jp in enumerate(jps)}
