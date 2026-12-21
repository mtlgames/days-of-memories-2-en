"""English lettering for the text graphics: work/gfx/jp (tools/gfx.py render) -> gfx/en, which build.py imports.

    python -X utf8 tools/gfx_draw.py [GROUP ..]     groups: see GROUPS at the end; default all

Each group wipes the Japanese off the original picture and letters the English in the same colours. Letters are drawn
at 8x, scaled down, and every pixel is snapped to a colour the original picture already uses, so the palette holds.
Fonts are the OFL files in fonts/ (docs/fonts.md).
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import gfx

ROOT = gfx.ROOT
ROUND, HEAVY = "MPLUSRounded1c-ExtraBold.ttf", "MPLUSRounded1c-Black.ttf"
NARROW, POSTER = "SairaExtraCondensed-Bold.ttf", "LilitaOne-Regular.ttf"
UP = 8
PIXEL = "pixel"  # the hand-drawn letters below: scaled fonts smear at 4 px a letter (map place buttons)
PIXELS = {  # rows from the top, 8 rows of capital height; g j p y go 2 rows lower
    " ": ".", "'": "# #",
    "A": ".#. #.# #.# #.# ### #.# #.# #.#", "B": "##. #.# #.# ##. #.# #.# #.# ##.",
    "C": ".## #.. #.. #.. #.. #.. #.. .##", "D": "##. #.# #.# #.# #.# #.# #.# ##.",
    "E": "### #.. #.. ##. #.. #.. #.. ###", "F": "### #.. #.. ##. #.. #.. #.. #..",
    "G": ".## #.. #.. #.. #.# #.# #.# .##", "H": "#.# #.# #.# ### #.# #.# #.# #.#",
    "I": "### .#. .#. .#. .#. .#. .#. ###", "K": "#..# #..# #.#. ##.. ##.. #.#. #..# #..#",
    "L": "#.. #.. #.. #.. #.. #.. #.. ###", "M": "#...# ##.## #.#.# #.#.# #...# #...# #...# #...#",
    "N": "#..# ##.# ##.# #.## #.## #..# #..# #..#", "O": ".##. #..# #..# #..# #..# #..# #..# .##.",
    "P": "##. #.# #.# #.# ##. #.. #.. #..", "R": "##. #.# #.# #.# ##. #.# #.# #.#",
    "S": ".### #... #... .##. ...# ...# ...# ###.",
    "a": "... ... ##. ..# .## #.# #.# .##", "b": "#.. #.. ##. #.# #.# #.# #.# ##.",
    "c": "... ... .## #.. #.. #.. #.. .##", "d": "..# ..# .## #.# #.# #.# #.# .##",
    "e": "... ... .#. #.# ### #.. #.. .##", "f": ".# #. ## #. #. #. #. #.",
    "g": "... ... .## #.# #.# #.# #.# .## ..# ##.",
    "h": "#.. #.. ##. #.# #.# #.# #.# #.#", "i": "# . # # # # # #", "j": ".# .. .# .# .# .# .# .# .# #.",
    "k": "#.. #.. #.# #.# ##. #.# #.# #.#", "l": "# # # # # # # #",
    "m": "..... ..... ####. #.#.# #.#.# #.#.# #.#.# #.#.#", "n": "... ... ##. #.# #.# #.# #.# #.#",
    "o": "... ... .#. #.# #.# #.# #.# .#.", "p": "... ... ##. #.# #.# #.# #.# ##. #.. #..",
    "r": "... ... #.# ##. #.. #.. #.. #..", "s": "... ... .## #.. #.. .#. ..# ##.",
    "t": ".. #. ## #. #. #. #. .#", "u": "... ... #.# #.# #.# #.# #.# .##",
    "v": "... ... #.# #.# #.# #.# #.# .#.", "w": "..... ..... #.#.# #.#.# #.#.# #.#.# #.#.# .#.#.",
    "x": "... ... #.# #.# .#. .#. #.# #.#", "y": "... ... #.# #.# #.# #.# #.# .## ..# ##."}


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


def load(name):
    with Image.open(gfx.JP / f"{name}.png") as img:
        return img.convert("RGBA")


def save(img, name):
    gfx.EN.mkdir(parents=True, exist_ok=True)
    img.save(gfx.EN / f"{name}.png")


def pixel_text(text, width):
    """`text` in the PIXELS letters, 1 px apart. They have one size, so text wider than `width` is an error."""
    img, x = Image.new("L", (6 * len(text), 10)), 0
    for ch in text:
        rows = PIXELS[ch].split()
        for y, row in enumerate(rows):
            for dx, dot in enumerate(row):
                if dot == "#":
                    img.putpixel((x + dx, y), 255)
        x += len(rows[0]) + 1
    if width and x - 1 > width:
        raise ValueError(f"{text!r} is {x - 1} px wide, room for {width}")
    return img.crop((0, 0, x - 1, img.height))


def coverage(text, font, size, width=None, slant=0.0):
    """Letter coverage (0-255) at screen size, cropped to the ink. `size` is the font size in screen pixels; text wider
    than `width` is condensed to fit. The PIXEL font ignores size and slant."""
    if font == PIXEL:
        return pixel_text(text, width)
    face = ImageFont.truetype(str(ROOT / "fonts" / font), size * UP)
    x0, y0, x1, y1 = face.getbbox(text)
    ascent, descent = face.getmetrics()
    big = Image.new("L", (x1 - x0 + 2 * UP, ascent + descent))
    ImageDraw.Draw(big).text((UP - x0, 0), text, font=face, fill=255)
    if slant:
        extra = int(big.height * slant)
        wide = Image.new("L", (big.width + 2 * extra + 2 * UP, big.height))
        wide.paste(big, (extra + UP, 0))
        big = wide.transform(wide.size, Image.Transform.AFFINE, (1, slant, 0, 0, 1, 0), Image.Resampling.BICUBIC)
    left, _, right, _ = big.getbbox()
    big = big.crop((left, 0, right, big.height))
    w = max(1, round(big.width / UP))
    if width and w > width:
        if w > width * 1.5:
            raise ValueError(f"{text!r} is {w} px wide, room for {width}: too narrow to read")
        w = width
    return big.resize((w, round(big.height / UP)), Image.Resampling.LANCZOS)


def grow(mask, radius):
    """Mask of everything within `radius` pixels (round corners)."""
    r = int(radius + 0.5)
    base = Image.new("L", (mask.width + 2 * r, mask.height + 2 * r))  # room, because offset() wraps round
    base.paste(mask.point(lambda v: 255 if v > 70 else 0), (r, r))
    out = base
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            if dx * dx + dy * dy <= radius * radius + 0.3:
                out = ImageChops.lighter(out, ImageChops.offset(base, dx, dy))
    return out.crop((r, r, r + mask.width, r + mask.height))


def letter(img, text, box, *, font=ROUND, size=11, fill="f8f8f8", outline=None, radius=1.5, align="center", slant=0.0,
           gradient=None, colours=None, dy=0):
    """Draw text centred on box (x0, y0, x1, y1) by its cap height. outline: colour or [(colour, radius), ..] widest first.
    gradient: colours from top to bottom instead of fill. colours: RGB set to snap to (default: the picture's own)."""
    x0, y0, x1, y1 = box
    rings = [(outline, radius)] if isinstance(outline, str) else outline or []
    pad = int(max((r for _, r in rings), default=0) + 0.5)
    ink = coverage(text, font, size, x1 - x0 - 2 * pad, slant)
    caps = coverage("H", font, size).getbbox()
    x = {"center": x0 + (x1 - x0 - ink.width) // 2, "left": x0 + pad, "right": x1 - pad - ink.width}[align]
    y = y0 + round((y1 - y0 - (caps[3] - caps[1])) / 2) - caps[1] + dy
    layer = Image.new("L", img.size)
    layer.paste(ink, (x, y))
    snap = colours or {c[:3] for _, c in img.getcolors(1 << 16) if c[3]}
    near = {}

    def put(at, colour):
        if colour not in near:
            near[colour] = min(snap, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, colour)))
        img.putpixel(at, (*near[colour], 255))

    for colour, r in rings:
        ring = grow(layer, r)
        for at in pixels(ring):
            put(at, rgb(colour))
    stops = [rgb(c) for c in gradient or [fill]]
    top, height = y + caps[1], max(1, caps[3] - caps[1] - 1)
    for at in pixels(layer, 40):
        v = layer.getpixel(at) / 255
        k = min(max((at[1] - top) / height, 0), 1) * (len(stops) - 1)
        a, b = stops[int(k)], stops[min(int(k) + 1, len(stops) - 1)]
        tone = [p + (q - p) * (k - int(k)) for p, q in zip(a, b)]
        under = img.getpixel(at)[:3] if img.getpixel(at)[3] else tone
        put(at, tuple(round(u + (t - u) * v) for u, t in zip(under, tone)))
    return img


def pixels(mask, floor=127):
    box = mask.getbbox()
    if box:
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                if mask.getpixel((x, y)) > floor:
                    yield x, y


def wipe_rows(img, box, column):
    """Fill each row of box with that row's pixel at `column` (a button drawn in horizontal bands)."""
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        c = img.getpixel((column, y))
        for x in range(x0, x1):
            img.putpixel((x, y), c)
    return img


def clear(img, box=None):
    img.paste((0, 0, 0, 0), box or (0, 0, *img.size))
    return img


def relabel(name, text, area, column, base=None, top=0, **style):
    """Wipe area (x0, x1) of a button, from row `top` down, from its clean `column` (or take a blank picture as base),
    then letter the text where the Japanese was, in the Japanese's own ink and outline colours."""
    jp = load(name)
    img = base.copy() if base else wipe_rows(jp.copy(), (area[0], top, area[1], jp.height), column)
    old = [(x, y) for y in range(jp.height) for x in range(*area) if jp.getpixel((x, y)) != img.getpixel((x, y))]
    seen = {}
    for at in old:
        seen[jp.getpixel(at)[:3]] = seen.get(jp.getpixel(at)[:3], 0) + 1
    ring = max(seen, key=seen.get)
    ink = max((c for c in seen if seen[c] >= len(old) * 0.03), key=lambda c: sum((a - b) ** 2 for a, b in zip(c, ring)))
    ys = [y for _, y in old]
    code = "{:02x}{:02x}{:02x}".format
    style = {"font": ROUND, "size": 12, "fill": code(*ink), "outline": code(*ring), "radius": 1.5, **style}
    letter(img, text, (area[0], min(ys), area[1], max(ys) + 1), colours={c[:3] for _, c in jp.getcolors(1 << 16) if c[3]},
           **style)
    save(img, name)


# ---- groups ----

def nameentry():
    for i, text in ((2, "Uppercase"), (4, "Lowercase")):
        for n in (i, i + 1):
            relabel(f"com__nameobj_02.c{n:02d}", text, (12, 84), 8, size=11)
    for i, text in ((6, "OK"), (8, "Default"), (10, "Delete")):
        for n in (i, i + 1):
            wide = load(f"com__nameobj_02.c{n:02d}").getbbox()
            relabel(f"com__nameobj_02.c{n:02d}", text, (wide[0] + 3, wide[2] - 3), wide[0] + 2, size=12)


def extra():
    for i, text in ((0, "Album"), (2, "Endings"), (4, "Sound")):
        for n in (i, i + 1):
            blank = load(f"com__obj_06.c{n % 2:02d}")
            wipe_rows(blank, (12, 0, 100, blank.height), 10)
            relabel(f"com__obj_06.c{n:02d}", text, (10, 118), 0, base=blank, size=20, radius=2.5, slant=0.12)


def album():
    names = {"02": ["Kyo Kusanagi", "Iori Yagami", "K'", "Ash Crimson", "Terry Bogard", "Ryo Sakazaki", "Rock Howard",
                    "Alba Meira"],
             "03": ["Karen Okain", "Athena Asamiya", "Kasumi Todoh", "Kisarah Westfield", "Ai", "King", "Mai Shiranui",
                    "Shizuku Misawa"],
             "04": ["Ayame Ichizuka", "Tsugumi Ichizuka", "Elisabeth Blanctorche", "Luise Meyrink", "Alice Garnet Nakata",
                    "Momoko", "Malin", "Ninon Beart"]}
    for sheet, people in names.items():
        for i, name in enumerate(people):
            jp = load(f"com__a_obj_{sheet}.c{i:02d}")
            colours = {c[:3] for _, c in jp.getcolors(1 << 16) if c[3]}
            letter(clear(jp), name, (0, 0, *jp.size), font=NARROW, size=15, outline="000000", colours=colours)
            save(jp, f"com__a_obj_{sheet}.c{i:02d}")
            tab = f"com__a_obj_{int(sheet) + 4:02d}"
            first = name.split()[0]
            for n in (2 * i, 2 * i + 1):
                relabel(f"{tab}.c{n:02d}", first, (31, 70), 30, top=14, font=NARROW, size=13)
        for n in (16, 17):
            relabel(f"com__a_obj_{int(sheet) + 4:02d}.c{n:02d}", "Others", (31, 70), 30, top=14, font=NARROW, size=13)


def hud():
    for i, day in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]):
        name = f"4__sys__obj_01.c{12 + i}"
        jp = load(name)
        colours = {c[:3] for _, c in jp.getcolors(1 << 16) if c[3]}
        # 20 px: the hour's tens digit starts right after
        letter(clear(jp), day, (0, 0, 20, jp.height), font=NARROW, size=12, radius=1.2, colours=colours,
               gradient=["f8c0d0", "f890a8"] if i == 0 else ["70e8f8", "38a8e0"], outline="700020" if i == 0 else "000850")
        save(jp, name)
    # one 56 px text sprite over two bars: same place in the sprite, 120 px apart
    relabel("4__sys__obj_01.c24", "And then...", (48, 104), 25, size=11, gradient=["70e8f8", "38a8e0"], dy=-1)
    save(same_letters("4__sys__obj_01.c24", load("4__sys__obj_01.c25"), (48, 104), 25, 120, 0), "4__sys__obj_01.c25")
    for n in (0, 1):
        relabel(f"4__sys__obj_02.c{n:02d}", "Log", (18, 61), 17, size=11)
        relabel(f"4__sys__obj_02.c{n + 2:02d}", "Config", (21, 61), 61, size=11)


def config():
    top, value = (4, 124), (37, 120)
    for i, text in ((10, "Save"), (12, "Load")):
        for n in (i, i + 1):
            relabel(f"4__sys__subobj_01.c{n}", text, (6, 122), 5, size=15, radius=2)
    for n in (20, 21, 22, 23, 24, 25):
        relabel(f"4__sys__subobj_01.c{n}", ["Normal", "Fast", "Page"][(n - 20) // 2], value, 36, size=12, radius=1.5)
    for n in (14, 15, 16, 17, 18, 19):
        two_rows(f"4__sys__subobj_01.c{n}", "Message Speed", f"4__sys__subobj_01.c{20 + (n - 14) // 2 * 2}", top, value)
    for n in range(28, 34):
        relabel(f"4__sys__subobj_01.c{n}", f"Page {(n - 26) // 2}", (4, 60), 3, size=11)
    relabel("4__sys__subobj_01.c40", "Return to Title", (24, 112), 23, size=11)
    for n, text in ((41, "Yes"), (42, "Yes"), (43, "No"), (44, "No")):
        relabel(f"4__sys__subobj_01.c{n}", text, (4, 44), 3, size=12)
    dialog()


def same_letters(source, jp, area, column, dx, dy):
    """jp with the letters already drawn on `source`: one letter sprite the game shows over two bars, (dx, dy) apart."""
    src, en = load(source), load_en(source)
    bar = wipe_rows(src.copy(), (area[0], 0, area[1], src.height), column)
    img = wipe_rows(jp.copy(), (area[0] + dx, dy, area[1] + dx, min(jp.height, dy + src.height)), column + dx)
    for y in range(min(src.height, jp.height - dy)):
        for x in range(*area):
            at, c = (x + dx, y + dy), en.getpixel((x, y))
            if c == src.getpixel((x, y)):
                img.putpixel(at, jp.getpixel(at))
            elif c != bar.getpixel((x, y)):
                img.putpixel(at, c)
    return img


def two_rows(name, upper, lower, top, value):
    """A setting (upper half) over its value (lower half), whose letters are those of the value's own button `lower`."""
    split = 22
    jp = same_letters(lower, load(name), value, 36, 0, split)
    jp.crop((0, 0, jp.width, split)).save(gfx.JP / "_half_top.png")
    relabel("_half_top", upper, top, 3, size=13, radius=2)
    jp.paste(load_en("_half_top"), (0, 0))
    (gfx.EN / "_half_top.png").unlink()
    (gfx.JP / "_half_top.png").unlink()
    save(jp, name)


def load_en(name):
    with Image.open(gfx.EN / f"{name}.png") as img:
        return img.convert("RGBA")


def dialog():
    """The save dialog. The game draws "load" / "erase" (reset_word in script/arm9.json) at x=96 to 132 over "replace",
    in the game's own letters, so the sentence breaks right after that word."""
    import font_en
    glyphs = {ch: (adv, rows) for ch, adv, rows in font_en.load().values()}
    img = load("4__sys__subbg_03")
    x0, y0 = 48, 70
    img.paste(rgb("f8f8f8") + (255,), (42, 66, 214, 100))
    for x, y, text in ((56, y0, "This will"), (96, y0, "replace"), (56, y0 + 16, "the data. Are you sure?")):
        for ch in text:
            adv, rows = glyphs[ch]
            for dy, row in enumerate(rows):
                for dx, dot in enumerate(row):
                    if dot == "#":
                        img.putpixel((x + dx, y + dy), (0, 0, 0, 255))
            x += adv
    save(img, "4__sys__subbg_03")


def headers():
    """Screen headers with their white glow, and the two small captions."""
    for name, text in [("com__a_bg_01", "Album"), ("com__namebg_01", "Enter Your Name")] + \
                      [(f"com__e_bg_{n:02d}", "Endings") for n in (1, 2, 3)] + \
                      [(f"com__s_bg_{n:02d}", "Sound") for n in (1, 2, 3)]:
        img = load(name)
        colours = {c[:3] for _, c in img.getcolors(1 << 16)}
        for x in range(4, 150):  # above the band the plaid runs straight down; inside it every row is one colour
            for y in range(1, 8):
                img.putpixel((x, y), img.getpixel((x, 0)))
        wipe_rows(img, (4, 8, 150, 24), 180)
        letter(img, text, (6, 3, 200, 20), size=17, fill="e80088", outline="f8f8f8", radius=2.2, align="left", slant=0.15,
               colours=colours)
        if name.startswith(("com__a", "com__e")):
            wipe_rows(img, (152, 147, 236, 158), 240)
            letter(img, "Event CGs Seen" if "a_bg" in name else "Endings Seen", (152, 148, 236, 158), size=10,
                   fill="f84888", align="left", colours=colours)
        if name == "com__namebg_01":
            for y, label in ((56, "Family"), (88, "Given")):
                wipe_rows(img, (44, y, 72, y + 11), 43)
                letter(img, label, (42, y + 1, 76, y + 10), size=10, align="left", colours=colours)
        save(img, name)


def tags():
    """Map: the place buttons (three states) and the place names under the cursor."""
    places = {
        "4": ["Raimon Academy", "Illusion", "NeoGeo Land", "Kyokugen Dojo", "OROCHi", "Downtown", "Park", "Home",
              "Riverbank", "Hall", "Factory"],
        "5": ["Studio", "Residential Area", "Shrine", "Sports Gym", "Police Station", "Illusion", "Business District",
              "Pet Salon", "Seaside", "NeoGeo Land", "Downtown", "Mai's Room", "My Room", "Pool"],
        "6": ["Hospital Room", "Lounge", "Exam Room", "Rooftop", "Planetarium", "Chapel", "Biosphere", "Basement",
              "Operating Room"]}
    for s, names in places.items():
        for i, name in enumerate(names):
            img = load(f"{s}__sys__obj_03.c{i:02d}")
            colours = {c[:3] for _, c in img.getcolors(1 << 16) if c[3]}
            clear(img)
            # the game puts the picture's corner on the date bar: same left edge and rows as the Japanese
            letter(img, name, (min(5, max(0, img.width - 60)), 1, img.width, 20), font=NARROW, size=16, fill="f8f8f8",
                   outline="b80030", radius=2, colours=colours, align="left")
            save(img, f"{s}__sys__obj_03.c{i:02d}")
        for i in range(24 if s != "6" else 21):
            img = load(f"6__sys__obj_04.c{22 + i % 3}")
            jp = load(f"{s}__sys__obj_04.c{i + 1:02d}")
            colours = {c[:3] for _, c in jp.getcolors(1 << 16) if c[3]}
            ink, ring = [("f8f8f8", "000850"), ("f8f8f8", "a80028"), ("406878", "000020")][i % 3]
            _, y0, _, y1 = img.getbbox()
            letter(img, names[i // 3], (2, y0, 62, y1), font=PIXEL, fill=ink, outline=ring, radius=1.0, colours=colours)
            save(img, f"{s}__sys__obj_04.c{i + 1:02d}")


GROUPS = {f.__name__: f for f in (tags, nameentry, extra, album, hud, config, headers)}


def main(argv):
    if not (gfx.JP / "com__bg_05.png").exists():
        gfx.main(["render"])
    for name in argv or GROUPS:
        GROUPS[name]()
    print(f"{len(list(gfx.EN.glob('*.png')))} images in {gfx.EN}")


if __name__ == "__main__":
    main(sys.argv[1:])
