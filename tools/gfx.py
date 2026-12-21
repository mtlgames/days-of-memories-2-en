"""Graphics text: Nitro BG screens and OBJ cells <-> PNG. build.py imports every PNG under gfx/en/.

    python -X utf8 tools/gfx.py render [GLOB ..]   original art -> work/gfx/jp/ (default: every asset docs/re/graphics.md lists)
    python -X utf8 tools/gfx.py check              import every gfx/en PNG into the original ROM's files, no write

File names: com__bg_05.png is the screen of com/bg_05; 4__sys__obj_03.c07.png is cell 7 of 4/sys/obj_03, cropped to its
box, transparent where the sprite is. Edit in colours of that palette only (render's PNG shows them; `palette()` lists
them); an edited pixel gets the palette index of its colour, an untouched one keeps its own.
BG tiles used by several cells of the screen are split when their edits differ. OBJ tiles shared by several cells must
get the same edit in each: `check` names the cells that disagree.
/4, /5 and /6 hold byte-identical copies of some sys files (SAME): draw the /4 one, the import writes all three.
"""
import functools
import re
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EN, JP = ROOT / "gfx" / "en", ROOT / "work" / "gfx" / "jp"
SAME = ("sys/subbg_03", "sys/subobj_01", "sys/obj_01", "sys/obj_02")
# Assets with Japanese in them (docs/re/graphics.md)
TEXT = """com/bg_02 com/bg_03 com/bg_04 com/bg_05 com/e_bg_01 com/e_bg_02 com/e_bg_03 com/s_bg_01 com/s_bg_02 com/s_bg_03
com/a_bg_01 com/namebg_01 com/nameobj_02 com/obj_02 com/obj_06 com/a_obj_02 com/a_obj_03 com/a_obj_04 com/a_obj_06
com/a_obj_07 com/a_obj_08 4/sys/LOGO 4/sys/subbg_01 4/sys/subbg_02 5/sys/LOGO 5/sys/subbg_01 5/sys/subbg_02 6/sys/LOGO
6/sys/subbg_01 6/sys/subbg_02 4/sys/subbg_03 4/sys/obj_01 4/sys/obj_02 4/sys/subobj_01 4/sys/obj_03 4/sys/obj_04
5/sys/obj_03 5/sys/obj_04 6/sys/obj_03 6/sys/obj_04""".split()
SIZES = {0: [(8, 8), (16, 16), (32, 32), (64, 64)], 1: [(16, 8), (32, 8), (32, 16), (64, 32)],
         2: [(8, 16), (8, 32), (16, 32), (32, 64)]}


def palette_path(asset, files):
    if asset + ".NCLR" in files:
        return asset + ".NCLR"
    if "/sys/" in asset:
        return asset.rsplit("/", 1)[0] + "/objcol_01.NCLR"
    return "com/a_obj_05.NCLR"  # the album's name plates


def palette(files, asset):
    """RGB per colour index, all banks in one list."""
    data = files[palette_path(asset, files)]
    size, = struct.unpack_from("<I", data, 0x20)
    raw = data[0x28:0x28 + size]
    return [((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3) for v, in struct.iter_unpack("<H", raw)]


class Tiles:
    """An NCGR's tiles as lists of 64 colour indices."""

    def __init__(self, data):
        self.head = bytearray(data[:0x30])
        self.bpp = 4 if data[0x1C] == 3 else 8
        size, = struct.unpack_from("<I", data, 0x28)
        raw, self.rest = data[0x30:0x30 + size], data[0x30 + size:]
        px = [n for b in raw for n in (b & 15, b >> 4)] if self.bpp == 4 else list(raw)
        self.tiles = [px[i:i + 64] for i in range(0, len(px), 64)]
        self.count = len(self.tiles)

    def bytes(self):
        while len(self.tiles) != self.count and len(self.tiles) % 32:
            self.tiles.append([0] * 64)  # whole rows, as the original files
        px = [p for t in self.tiles for p in t]
        raw = bytes(a | b << 4 for a, b in zip(px[::2], px[1::2])) if self.bpp == 4 else bytes(px)
        if len(self.tiles) != self.count:
            grown = len(raw) - self.count * (32 if self.bpp == 4 else 64)
            for at in (0x08, 0x14, 0x28):  # file, block and data size
                struct.pack_into("<I", self.head, at, struct.unpack_from("<I", self.head, at)[0] + grown)
            struct.pack_into("<H", self.head, 0x18, len(self.tiles) // 32)
        return bytes(self.head) + raw + self.rest


def screen_cells(data):
    w, h = struct.unpack_from("<HH", data, 0x18)
    ents = struct.unpack_from(f"<{w * h // 64}H", data, 0x24)
    return w, h, [(i % (w // 8) * 8, i // (w // 8) * 8, e) for i, e in enumerate(ents)]


def oams(data):
    """[[(x, y, w, h, first tile (in 32-byte units), hflip, vflip, bank)]] per cell, drawn back to front."""
    count, extended, offset, mapping = struct.unpack_from("<HHII", data, 0x18)
    step, first = (16 if extended else 8), 0x18 + offset
    out = []
    for i in range(count):
        n, _, ptr = struct.unpack_from("<HHI", data, first + i * step)
        cell = []
        for k in range(n):
            a0, a1, a2 = struct.unpack_from("<3H", data, first + count * step + ptr + k * 6)
            w, h = SIZES[a0 >> 14][a1 >> 14]
            x, y = (a1 & 0x1FF) - (512 if a1 & 0x100 else 0), (a0 & 0xFF) - (256 if a0 & 0x80 else 0)
            flips = not a0 & 0x100
            cell.append((x, y, w, h, (a2 & 0x3FF) << mapping, flips and a1 >> 12 & 1, flips and a1 >> 13 & 1, a2 >> 12))
        out.append(cell[::-1])
    return out


def cell_pixels(cell, tiles):
    """{(x, y): [(tile, pixel in tile, bank)]} of every sprite there, topmost first."""
    found = {}
    unit = 1 if tiles.bpp == 4 else 2
    for x, y, w, h, first, hf, vf, bank in cell:
        for py in range(h):
            for px in range(w):
                sx, sy = (w - 1 - px if hf else px), (h - 1 - py if vf else py)
                t = first // unit + sy // 8 * (w // 8) + sx // 8
                if t >= len(tiles.tiles):
                    continue
                at = sy % 8 * 8 + sx % 8
                found.setdefault((x + px, y + py), []).insert(0, (t, at, bank if tiles.bpp == 4 else 0))
    return found


def shown(stack, tiles, pal):
    """RGB of a pixel seen through its sprites, None where all are transparent."""
    for t, at, bank in stack:
        if c := tiles.tiles[t][at]:
            return pal[bank * 16 + c]
    return None


def box(cell):
    return (min(o[0] for o in cell), min(o[1] for o in cell),
            max(o[0] + o[2] for o in cell), max(o[1] + o[3] for o in cell))


def render(files, asset):
    """{png name: image} of the original."""
    tiles, pal, name = Tiles(files[asset + ".NCGR"]), palette(files, asset), asset.replace("/", "__")
    if asset + ".NSCR" in files:
        w, h, cells = screen_cells(files[asset + ".NSCR"])
        img = Image.new("RGB", (w, h))
        for x, y, e in cells:
            for i in range(64):
                img.putpixel((x + i % 8, y + i // 8), pal[index_at(tiles, e, i)])
        return {f"{name}.png": img}
    out = {}
    for n, cell in enumerate(oams(files[asset + ".NCER"])):
        if not cell:
            continue
        x0, y0, x1, y1 = box(cell)
        img = Image.new("RGBA", (x1 - x0, y1 - y0))
        for (x, y), stack in cell_pixels(cell, tiles).items():
            if c := shown(stack, tiles, pal):
                img.putpixel((x - x0, y - y0), (*c, 255))
        out[f"{name}.c{n:02d}.png"] = img
    return out


def flipped(entry, i):
    """Pixel number in the tile for pixel i of a screen cell."""
    return i ^ (7 if entry & 0x400 else 0) ^ (56 if entry & 0x800 else 0)


def index_at(tiles, entry, i):
    t = entry & 0x3FF
    c = tiles.tiles[t][flipped(entry, i)] if t < len(tiles.tiles) else 0
    return c + (entry >> 12) * 16 if tiles.bpp == 4 else c


def nearest(pal, rgb, lo, hi, where):
    """Index of this exact colour in pal[lo:hi]; index 0 of a sprite is transparent, so callers start at 1."""
    for i in range(lo, min(hi, len(pal))):
        if pal[i] == rgb:
            return i
    raise ValueError(f"{where}: colour {rgb} is not in the palette")


def put_screen(files, asset, img):
    tiles, pal = Tiles(files[asset + ".NCGR"]), palette(files, asset)
    screen = bytearray(files[asset + ".NSCR"])
    w, h, cells = screen_cells(screen)
    if img.size != (w, h):
        raise ValueError(f"{asset}: image is {img.size}, screen {w}x{h}")
    img = img.convert("RGB")
    find = functools.cache(lambda rgb, lo, hi: nearest(pal, rgb, lo, hi, asset))
    want = {}  # tile -> {edited tile: [cell numbers]}
    for n, (x, y, e) in enumerate(cells):
        t, lo = e & 0x3FF, (e >> 12) * 16 if tiles.bpp == 4 else 0
        new = [0] * 64
        for i in range(64):
            old, rgb = index_at(tiles, e, i), img.getpixel((x + i % 8, y + i // 8))
            new[flipped(e, i)] = (old if pal[old] == rgb else find(rgb, lo, lo + (16 if tiles.bpp == 4 else 256))) - lo
        want.setdefault(t, {}).setdefault(tuple(new), []).append(n)
    free = []
    pool = {}
    changed = []
    for t, versions in want.items():
        if t >= len(tiles.tiles):
            continue
        keep = tuple(tiles.tiles[t])
        if keep not in versions:  # nobody shows the old tile any more: its slot is free
            free.append(t)
        else:
            pool[keep] = t
        changed += [(new, ns) for new, ns in versions.items() if new != keep]
    for new, ns in changed:
        if new not in pool:
            if free:
                pool[new] = free.pop(0)
                tiles.tiles[pool[new]] = list(new)
            else:
                pool[new] = len(tiles.tiles)
                tiles.tiles.append(list(new))
        for n in ns:
            e = cells[n][2] & 0xF000 if tiles.bpp == 4 else 0
            # `new` is the unflipped tile; the entry keeps its flips
            struct.pack_into("<H", screen, 0x24 + n * 2, pool[new] | cells[n][2] & 0xC00 | e)
    if len(tiles.tiles) > 1024:
        raise ValueError(f"{asset}: {len(tiles.tiles)} tiles, a screen can use 1024")
    files[asset + ".NCGR"], files[asset + ".NSCR"] = tiles.bytes(), bytes(screen)


def plan(stack, want, tiles, pal, where, through=()):
    """[(sprite pixel, colour index)] that make a pixel show `want`: lettering often is a sprite of its own over a bar,
    so what already shows from below stays and only the sprites above it change. Tiles in `through` stay clear where
    they are clear."""
    out = []
    for i, (t, at, bank) in enumerate(stack):
        old = tiles.tiles[t][at]
        if t in through and not old and i < len(stack) - 1:
            out.append(((t, at, bank), 0))
            continue
        if shown(stack[i:], tiles, pal) == want:
            return out + [(p, tiles.tiles[p[0]][p[1]]) for p in stack[i:]]
        if want and shown(stack[i + 1:], tiles, pal) != want:
            lo = bank * 16
            try:
                new = nearest(pal, want, lo + 1, lo + (16 if tiles.bpp == 4 else 256), where) - lo
                return out + [((t, at, bank), new)] + [(p, tiles.tiles[p[0]][p[1]]) for p in stack[i + 1:]]
            except ValueError:
                if i == len(stack) - 1:
                    raise
        out.append(((t, at, bank), 0))
    return out


def put_cells(files, asset, images, through=frozenset()):
    """images: {cell number: RGBA image}. Two cells that need different letters in a shared clear tile (a label sprite
    that reaches over the row below) get them in the sprite under it: redone with that tile in `through`."""
    tiles, pal, cells = Tiles(files[asset + ".NCGR"]), palette(files, asset), oams(files[asset + ".NCER"])
    writes = {}
    wants = [(n, stack, shown(stack, tiles, pal)) for n, cell in enumerate(cells) if cell and n not in images
             for stack in cell_pixels(cell, tiles).values()]  # cells with no image must not change
    for n, img in images.items():
        x0, y0, x1, y1 = box(cells[n])
        if img.size != (x1 - x0, y1 - y0):
            raise ValueError(f"{asset} cell {n}: image is {img.size}, cell {x1 - x0}x{y1 - y0}")
        img = img.convert("RGBA")
        for (x, y), stack in cell_pixels(cells[n], tiles).items():
            *rgb, alpha = img.getpixel((x - x0, y - y0))
            want = tuple(rgb) if alpha else None
            wants.append((n, stack, want))
            for (t, at, _), new in plan(stack, want, tiles, pal, f"{asset} cell {n}", through):
                # 0 may only mean "the bar below already shows it", so another cell's colour wins; checked below
                writes[t, at] = writes.get((t, at)) or new
    for (t, at), new in writes.items():
        tiles.tiles[t][at] = new
    wrong = [(n, stack, want) for n, stack, want in wants if shown(stack, tiles, pal) != want]
    below = {pixel[:2] for _, stack, _ in wrong for pixel in stack}
    if tops := {s[0][0] for _, s, _ in wants if len(s) > 1 and any(p[:2] in below for p in s)} - through:
        return put_cells(files, asset, images, through | tops)
    if wrong:
        for n, stack, want in wrong:
            raise ValueError(f"{asset} cell {n}: tile {stack[0][0]} pixel {stack[0][1]} should show {want}, but a cell "
                             f"that shares it makes it {shown(stack, tiles, pal)}")
    files[asset + ".NCGR"] = tiles.bytes()


def apply(files, folder=EN):
    """Import every PNG of folder into files ({NitroFS path: bytes}, changed in place)."""
    cells, seen, before = {}, set(), dict(files)
    for path in sorted(folder.glob("*.png")):
        m = re.fullmatch(r"(.+?)(?:\.c(\d+))?\.png", path.name)
        asset = m[1].replace("__", "/")
        if asset + ".NCGR" not in files:
            raise ValueError(f"{path.name}: no asset {asset}")
        seen.add(asset)
        with Image.open(path) as img:
            if m[2]:
                cells.setdefault(asset, {})[int(m[2])] = img.copy()
            else:
                put_screen(files, asset, img)
    for asset, images in cells.items():
        put_cells(files, asset, images)
    for asset in [a for a in seen if a[2:] in SAME]:
        for copy in (f"{s}/{asset[2:]}" for s in "56"):
            for ext in (".NCGR", ".NSCR", ".NCER"):
                if before.get(copy + ext) != before.get(asset + ext):
                    raise ValueError(f"{copy}{ext} is not a copy of {asset}{ext}")
                if asset + ext in files:
                    files[copy + ext] = files[asset + ext]
            seen.add(copy)
    return seen


class RomFiles(dict):
    """The files gfx needs from a ROM, and back."""

    def __init__(self, rom, paths):
        super().__init__((p, bytes(rom.getFileByName(p))) for p in paths
                         if p.endswith((".NCGR", ".NCLR", ".NSCR", ".NCER")))
        self.rom, self.first = rom, dict(self)

    def save(self):
        for path, data in self.items():
            if data != self.first[path]:
                self.rom.setFileByName(path, data)


def original():
    sys.path.append(str(ROOT))
    import build
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom(build.ROM.read_bytes())
    return RomFiles(rom, build.iter_nitrofs_paths(rom))


def main(argv):
    if not argv or argv[0] not in ("render", "check"):
        print(__doc__)
        return 2
    files = original()
    if argv[0] == "check":
        seen = apply(files)
        print(f"gfx: {len(list(EN.glob('*.png')))} images import cleanly into {len(seen)} assets")
        return 0
    assets = [a for a in sorted({p.rsplit(".", 1)[0] for p in files if p.endswith(".NCGR")})
              if any(Path(a).match(g) for g in argv[1:])] if argv[1:] else TEXT
    JP.mkdir(parents=True, exist_ok=True)
    for a in assets:
        if a + ".NSCR" in files or a + ".NCER" in files:
            for name, img in render(files, a).items():
                img.save(JP / name)
    print(f"{len(assets)} assets to {JP}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
