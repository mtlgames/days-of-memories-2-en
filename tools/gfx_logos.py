"""English scenario logos (needs `gfx_draw.py` first: the Endings and Sound screens start from its gfx/en pictures).

    python -X utf8 tools/gfx_logos.py [GROUP ..]     groups: see GROUPS at the end; default all

One lettering layer per logo, drawn in the coordinates of the `sys/LOGO` picture and composited on every copy of that logo
(the plain logo, the pink and yellow embossed ones, the launcher and the Endings and Sound screens) with that copy's own
colours, sampled from where the Japanese was, at the copy's own offset. The Japanese is wiped first from a model of each
copy's background (flat, row bands, a 64 px plaid or a faded 40 px plaid).
"""
import sys
from collections import Counter
from functools import cache

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from scipy import ndimage as ndi

import gfx
import gfx_draw as d

SIZE = (256, 192)
WHITE = (248, 248, 248)
# kind: how the picture's background repeats; dy: where the copy puts the logo relative to sys/LOGO
COPIES = {
    "4": [("4__sys__LOGO", "flat", 0), ("4__sys__subbg_01", "bands", 0), ("4__sys__subbg_02", "bands", 0),
          ("com__bg_02", "plaid", -12), ("com__e_bg_01", "fade", -4), ("com__s_bg_01", "fade", 0)],
    "5": [("5__sys__LOGO", "flat", 0), ("5__sys__subbg_01", "bands", 0), ("5__sys__subbg_02", "bands", 0),
          ("com__bg_03", "plaid", -12), ("com__e_bg_02", "fade", -4), ("com__s_bg_02", "fade", 0)],
    "6": [("6__sys__LOGO", "flat", 0), ("6__sys__subbg_01", "bands", 0), ("6__sys__subbg_02", "bands", 0),
          ("com__bg_04", "plaid", -12), ("com__e_bg_03", "fade", -4), ("com__s_bg_03", "fade", 0)],
}


def array(img):
    return np.array(img.convert("RGB")).astype(float)


def background(img, kind, badge=False):
    """The picture as it would be without the logo: an array, valid where the logo is not and under the logo too."""
    a = array(img)
    h, w, _ = a.shape
    if kind == "flat":
        return np.full(a.shape, WHITE, float)
    if kind == "bands":  # one colour per row
        return np.repeat(a[:, 3:4], w, axis=1)
    if kind == "plaid":  # 64 px tile in both directions: take it from the rows above and below the logo
        out = np.zeros_like(a)
        rows = [y for y in range(h) if y < 30 or y >= 158]
        for ym in range(64):
            for xm in range(64):
                cells = [a[y, x] for y in rows if y % 64 == ym for x in range(xm, w, 64)]
                out[ym::64, xm::64] = np.median(cells, axis=0)
        return out
    # fade: 40 px rows repeat down the picture, and each column fades to white by its own factor
    out = np.zeros_like(a)
    for y in range(h):
        out[y] = a[152 + (y - 152) % 40]
    for x in range(128 if badge else w, w):  # the Endings badge hides the reference rows: fade the column 40 px left
        top, left = a[26:41, x] - WHITE, a[26:41, x - 40] - WHITE
        r = float(np.clip((top * left).sum() / max((left * left).sum(), 1.0), 0, 1.2))
        out[:, x] = WHITE + r * (out[:, x - 40] - WHITE)
    return out


def masks(text, box, font, size, radii, slant=0.0, dy=0):
    """(fill, [one grown mask per radius]) in screen coordinates, the text centred on box by its cap height."""
    x0, y0, x1, y1 = box
    pad = int(max(radii, default=0) + 0.5)
    ink = d.coverage(text, font, size, x1 - x0 - 2 * pad, slant)
    caps = d.coverage("H", font, size).getbbox()
    fill = Image.new("L", SIZE)
    fill.paste(ink, (x0 + (x1 - x0 - ink.width) // 2, y0 + round((y1 - y0 - (caps[3] - caps[1])) / 2) - caps[1] + dy))
    return fill, [d.grow(fill, r) for r in radii]


def move(a, dy):
    """Array of the sys/LOGO picture as the copy that puts the logo `dy` rows higher or lower holds it."""
    out = np.zeros_like(a)
    if dy < 0:
        out[:dy] = a[-dy:]
    else:
        out[dy:] = a[:a.shape[0] - dy]
    return out


def shifted(mask, dy):
    out = Image.new("L", SIZE)
    out.paste(mask, (0, dy))
    return out


class Copy:
    """One picture carrying the logo: wipe, then paint layers in the colours of its own old lettering."""

    def __init__(self, name, kind, dy, area, keep, keep_y, skip=None):
        self.name, self.dy, self.keep_y = name, dy, keep_y
        self.jp = d.load(name)
        self.img = d.load_en(name) if name.startswith(("com__e_bg", "com__s_bg")) else self.jp.copy()
        self.bg = background(self.img, kind, name.startswith("com__e_bg"))
        self.snap = {c[:3] for _, c in self.jp.getcolors(1 << 16)}
        self.skip = skip or (lambda x, y: False)
        self.area, self.keep = area, keep
        self.lut = lambda c: c
        self.nearest = cache(self.nearest)

    def foot(self, logo):
        """Pixels of the Japanese (and its glow) in this picture: the area of the sys/LOGO picture minus art to keep."""
        x0, y0, x1, y1 = self.area
        return [(x, y + self.dy) for y in range(y0, y1) for x in range(x0, x1)
                if (logo.getpixel((x, y))[:3] not in self.keep or y >= self.keep_y) and not self.skip(x, y + self.dy)]

    def wipe(self, pixels):
        for x, y in pixels:
            self.img.putpixel((x, y), (*self.nearest(tuple(int(v + 0.5) for v in self.bg[y, x])), 255))

    def rebuild(self, hole, art):
        """Replace the `hole` (boolean array, sys/LOGO coordinates): the art behind the old lettering by inpainting this
        picture, everywhere else its background model."""
        hole, art = move(hole, self.dy), move(art, self.dy)
        for y, x in zip(*np.nonzero(hole)):
            if self.skip(x, y):
                hole[y, x] = False
        sky = cv2.inpaint(np.array(self.img.convert("RGB")), hole.astype("uint8") * 255, 4, cv2.INPAINT_TELEA)
        for y, x in zip(*np.nonzero(hole)):
            c = sky[y, x] if art[y, x] else self.bg[y, x]
            self.img.putpixel((x, y), (*self.nearest(tuple(int(v) for v in c)), 255))

    def set_lut(self, old, logo):
        """Map sys/LOGO colours of the old lettering to what this picture shows in their place (its halo for white)."""
        lg, jp = array(logo), array(self.jp)
        seen, ring = {}, Counter()
        band = np.array(d.grow(Image.fromarray(old.astype("uint8") * 255), 3.5)) > 0
        for y, x in zip(*np.nonzero(band)):
            c = tuple(int(v) for v in jp[y + self.dy, x])
            if old[y, x] and tuple(lg[y, x]) != WHITE:
                seen.setdefault(tuple(int(v) for v in lg[y, x]), Counter())[c] += 1
            elif not old[y, x]:
                ring[c] += sum(c)  # weigh by brightness: the glow is the bright part of the ring
        table = {k: v.most_common(1)[0][0] for k, v in seen.items()}
        table[WHITE] = ring.most_common(1)[0][0]
        self.lut = cache(lambda c: table[min(table, key=lambda k: sum((a - b) ** 2 for a, b in zip(k, c)))])

    def sample(self, logo, colours, differs=False):
        """Most common colour of this picture where sys/LOGO shows one of `colours` in its lettering area."""
        x0, y0, x1, y1 = self.area
        seen = Counter()
        for y in range(y0, y1):
            for x in range(x0, x1):
                if logo.getpixel((x, y))[:3] in colours:
                    c = self.jp.getpixel((x, y + self.dy))[:3]
                    if not differs or sum(abs(a - b) for a, b in zip(c, self.bg[y + self.dy, x])) > 12:
                        seen[c] += 1
        return seen.most_common(1)[0][0] if seen else None

    def paint(self, mask, colour, alpha=1.0, floor=40):
        """colour: RGB, or a function of the sys/LOGO position (x, y) -> RGB; self.lut turns it into this copy's colour."""
        mask = shifted(mask, self.dy)
        for at in d.pixels(mask, floor):
            if self.skip(*at):
                continue
            v = mask.getpixel(at) / 255 * alpha
            under = self.img.getpixel(at)[:3]
            c = self.lut(colour(at[0], at[1] - self.dy) if callable(colour) else colour)
            self.img.putpixel(at, (*self.nearest(tuple(round(u + (k - u) * v) for u, k in zip(under, c))), 255))

    def nearest(self, colour):
        return min(self.snap, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, colour)))

    def save(self):
        d.save(self.img, self.name)


def hexes(*codes):
    return {d.rgb(c) for c in codes}


def subtitle(scen, layers, area, keep, styles, keep_y=999):
    """Wipe `area` of every copy of the logo (art colours `keep` stay above row keep_y) and paint `layers`:
    [(mask, role, alpha)], roles named in `styles`."""
    for name, kind, dy in COPIES[scen]:
        logo = d.load(f"{scen}__sys__LOGO")
        cp = Copy(name, kind, dy, area, keep, keep_y,
                  skip=(lambda x, y: x >= 128 and y >= 144) if "e_bg" in name else None)
        cp.wipe(cp.foot(logo))
        for mask, role, alpha in layers:
            cp.paint(mask, styles[role](cp, logo), alpha)
        cp.save()


# ---- scenario 4: "A Hot Summer with Him" ----

def hot_summer():
    fill, (outline, halo) = masks("A  Hot  Summer  with  Him", (76, 135, 182, 148), d.NARROW, 13, [1.0, 1.8])
    leaf = hexes("c8f0e0", "b8c8a8", "88c898", "a8e8d0", "58c0a0", "88d8c0")
    blues = hexes("4890e8", "5898f0", "60a0e8")
    glow = hexes("d8e0f0", "c0d0f0", "d8d8f8", "b8c0f0")
    styles = {"halo": lambda cp, lg: cp.sample(lg, glow) or WHITE,
              "outline": lambda cp, lg: cp.sample(lg, blues),
              "fill": lambda cp, lg: cp.sample(lg, hexes("f8f8f8"), True) or WHITE}
    subtitle("4", [(halo, "halo", 0.7), (outline, "outline", 1), (fill, "fill", 1)], (72, 134, 186, 152), leaf, styles,
             keep_y=147)


# ---- scenario 6: "Angels in Pure White" ----

def angels():
    fill, (halo,) = masks("Angels in Pure White", (118, 109, 216, 119), d.NARROW, 14, [1.6])
    styles = {"halo": lambda cp, lg: cp.sample(lg, hexes("d0f0f8", "d0e8e8", "e0f0f0", "e8f0f0", "d8e8e8")) or WHITE,
              "fill": lambda cp, lg: cp.sample(lg, hexes("5098c8", "60a8c8", "70b0d0"))}
    subtitle("6", [(halo, "halo", 0.8), (fill, "fill", 1)], (118, 108, 216, 122), set(), styles)


# ---- scenario 5: "Love Is a Good Job!" ----

def old_lettering(logo):
    """Boolean array: the old main lettering with its outline (the biggest dark-blue-outlined shape)."""
    a = array(logo)
    shape = ndi.binary_fill_holes(ndi.binary_closing((a[..., 0] < 0x50) & (a[..., 2] > 0x90)))
    lab, _ = ndi.label(shape)
    return lab == np.bincount(lab.ravel())[1:].argmax() + 1


def line_mask(text, cap, x0, x1, base, dys, rots, S=4):
    """Poster lettering, glyph by glyph (a little bounce and tilt each), with cap height `cap` and its ink from x0 to x1."""
    face = ImageFont.truetype(str(gfx.ROOT / "fonts" / d.POSTER), round(cap / 0.71 * S))
    advs = [face.getlength(ch) / S for ch in text]
    track = ((x1 - x0) - sum(advs)) / (len(text) - 1)
    big, x = Image.new("L", (SIZE[0] * S, SIZE[1] * S)), x0
    for ch, adv, dy, rot in zip(text, advs, dys, rots):
        if ch != " ":
            g = Image.new("L", big.size)
            ImageDraw.Draw(g).text((x * S, (base + dy) * S), ch, font=face, fill=255, anchor="ls")
            big = ImageChops.lighter(big, g.rotate(rot, center=((x + adv / 2) * S, (base + dy - cap / 2) * S),
                                                   resample=Image.Resampling.BICUBIC))
        x += adv + track
    return big.resize(SIZE, Image.Resampling.LANCZOS)


def shape_mask(draw, S=8):
    big = Image.new("L", (SIZE[0] * S, SIZE[1] * S))
    draw(ImageDraw.Draw(big), S)
    return big.resize(SIZE, Image.Resampling.LANCZOS)


def ramp(stops, top, base):
    """Colour by height: stops [(0..1, hex)] between rows top and base."""
    pts = [(t, d.rgb(c)) for t, c in stops]

    def at(x, y):
        t = min(max((y - top) / (base - top), 0), 1)
        (t0, a), (t1, b) = next(((p, q) for p, q in zip(pts, pts[1:]) if q[0] >= t), (pts[-2], pts[-1]))
        k = (t - t0) / (t1 - t0) if t1 > t0 else 0
        return tuple(round(p + (q - p) * min(max(k, 0), 1)) for p, q in zip(a, b))
    return at


def bubble(union, fills):
    """Layers of the logo's lettering around `union`: white halo, navy shadow, blue outline, pale line, then `fills`."""
    lift = shifted(union, 2)
    return [(d.grow(union, 4.4), d.rgb("f8f8f8"), 0.9), (d.grow(lift, 3.2), d.rgb("0040a0"), 1),
            (d.grow(union, 3.0), d.rgb("0878c0"), 1), (d.grow(union, 1.2), d.rgb("d0e4f4"), 1)] + fills


def poster():
    logo = d.load("5__sys__LOGO")
    old = old_lettering(logo)
    hole = np.array(d.grow(Image.fromarray(old.astype("uint8") * 255), 2.0)) > 0
    wide = np.array(d.grow(Image.fromarray(old.astype("uint8") * 255), 5.5)) > 0
    pink = [(0, "f81868"), (0.3, "f83868"), (0.55, "f86068"), (0.68, "f89070"), (0.7, "f8a070"), (0.85, "f8b078"), (1, "f8c078")]
    line1 = line_mask("Love Is a", 24, 38, 172, 98, [0, -2, 1, -1, 0, 1, -2, 1, -1], [-4, 3, -3, 4, 0, -3, 3, -2, 4])
    line2 = line_mask("Good Job", 29, 32, 196, 130, [1, -2, 1, -1, 0, -2, 1, -1], [-3, 3, -2, 3, 0, -3, 2, -3])
    stem = shape_mask(lambda g, S: g.polygon([(x * S, y * S) for x, y in [(214, 81), (230, 88), (214, 117), (201, 114)]],
                                             fill=255))
    dot = shape_mask(lambda g, S: g.ellipse([(193 * S, 119 * S), (208 * S, 135 * S)], fill=255))
    text = ImageChops.lighter(line1, line2)
    bang = ImageChops.lighter(stem, dot)
    layers = bubble(text, [(line1, ramp(pink, 74, 98), 1), (line2, ramp(pink, 101, 130), 1)])
    layers += bubble(bang, [(stem, ramp([(0, "00a8d8"), (0.4, "00d8f0"), (0.6, "00f8f8"), (1, "38e8d0")], 81, 117), 1),
                            (dot, ramp([(0, "60f8d8"), (1, "38e0c0")], 119, 135), 1)])
    art = hole & (cv2.inpaint(array(logo).astype("uint8"), hole.astype("uint8") * 255, 4, cv2.INPAINT_TELEA).min(2) < 240)
    for name, kind, dy in COPIES["5"]:
        cp = Copy(name, kind, dy, (0, 0, 0, 0), set(), 999,
                  skip=(lambda x, y: x >= 128 and y >= 144) if "e_bg" in name else None)
        cp.rebuild(hole if kind == "flat" else wide, art)  # the faded copies' glow reaches further
        cp.set_lut(old, logo)
        for mask, colour, alpha in layers:
            cp.paint(mask, colour, alpha)
        cp.save()
    for cell, (scale, ox, oy) in {"c02": (0.40, 13, -6), "c03": (0.40, 13, 2)}.items():
        mini_poster(f"com__obj_02.{cell}", old, hole, layers, scale, ox, oy)


def mini_poster(name, old, hole, layers, scale, ox, oy):
    """The scenario 5 button: the old lettering wiped (inpainted), the new one shrunk onto it."""
    img = d.load(name)
    snap = {c[:3] for _, c in img.getcolors(1 << 16) if c[3]}
    size = (round(SIZE[0] * scale), round(SIZE[1] * scale))
    cut = cv2.resize(hole.astype("float32"), size, interpolation=cv2.INTER_AREA) > 0.3
    rgb = np.array(img.convert("RGB"))
    big = np.zeros(rgb.shape[:2], bool)
    h, w = min(size[1], rgb.shape[0] - oy), min(size[0], rgb.shape[1] - ox)
    big[max(oy, 0):oy + h, ox:ox + w] = cut[max(-oy, 0):h, :w]
    rgb = cv2.inpaint(rgb, big.astype("uint8") * 255, 2, cv2.INPAINT_TELEA)
    prem, alpha = np.zeros((*SIZE[::-1], 3), "float32"), np.zeros(SIZE[::-1], "float32")
    for mask, colour, a in layers:
        m = np.array(mask).astype("float32") / 255 * a
        col = np.zeros_like(prem)
        for y, x in zip(*np.nonzero(m)):
            col[y, x] = colour(x, y) if callable(colour) else colour
        prem = prem * (1 - m[..., None]) + col * m[..., None]
        alpha = alpha * (1 - m) + m
    prem, alpha = (cv2.resize(v, size, interpolation=cv2.INTER_AREA) for v in (prem, alpha))
    for y in range(size[1]):
        for x in range(size[0]):
            at = (ox + x, oy + y)
            if alpha[y, x] > 0.15 and 0 <= at[0] < img.width and 0 <= at[1] < img.height and img.getpixel(at)[3]:
                rgb[at[1], at[0]] = rgb[at[1], at[0]] * (1 - alpha[y, x]) + prem[y, x]
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[3]:
                out.putpixel((x, y), (*min(snap, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, rgb[y, x]))), 255))
    d.save(out, name)


# ---- launcher and small buttons ----

def launcher():
    """com/bg_05: the little 'Days of Memories 2' strip under the big logo."""
    cp = Copy("com__bg_05", "plaid", 0, (121, 141, 223, 158), set(), 999)
    # everything in the strip that is not the plain plaid: the old letters and their white glow
    cp.wipe([(x, y) for y in range(140, 162) for x in range(110, 232)
             if sum(abs(a - b) for a, b in zip(cp.jp.getpixel((x, y))[:3], cp.bg[y, x])) > 10
             and (x >= 125 or cp.jp.getpixel((x, y))[0] > 0xa0)])  # left of the text a blue feather stays
    fill, (white, blue, glow) = masks("Days of Memories 2", (121, 141, 223, 153), d.NARROW, 13, [1.0, 2.0, 3.2], slant=0.2)
    for mask, colour, alpha in [(glow, d.rgb("f8f8f8"), 0.85), (blue, d.rgb("70c8f8"), 1), (white, d.rgb("f8f8f8"), 1),
                                (fill, d.rgb("e84890"), 1)]:
        cp.paint(mask, colour, alpha)
    cp.save()


def blank_subtitles():
    """com/obj_02 c00 c01 c04 c05: the logo buttons' 4 px subtitle is unreadable: wipe it, keep the rest."""
    for cell, rows, cols in (("c00", (49, 56), (36, 104)), ("c01", (57, 64), (36, 104)), ("c04", (39, 45), (56, 105)),
                             ("c05", (47, 53), (56, 105))):
        name = f"com__obj_02.{cell}"
        img = d.load(name)
        d.wipe_rows(img, (cols[0], rows[0], cols[1], rows[1]), 12)  # x=12: left of the logo, whose swoosh starts at 17
        d.save(img, name)


GROUPS = {f.__name__: f for f in (hot_summer, angels, poster, launcher, blank_subtitles)}


def main(argv):
    if not (gfx.JP / "com__bg_05.png").exists():
        gfx.main(["render"])
    for name in argv or GROUPS:
        GROUPS[name]()
    print("logos done")


if __name__ == "__main__":
    main(sys.argv[1:])
