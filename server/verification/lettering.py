"""Raster-only challenge lettering. The browser gets the flattened result, never the layers."""
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

# Work at twice the display resolution. Dimensions below are in display pixels.
SCALE = 2
FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
STYLES = ("hatch", "dots", "neon", "press", "tide", "relief")
HAN_FONTS = ("NotoSansSC", "Print", "Brush")
LATIN_FONTS = {
    "hatch": ("Block", "NotoSansSC"),
    "dots": ("Block", "NotoSansSC"),
    "neon": ("NotoSansSC", "Block"),
    "press": ("Serif",),
    "tide": ("Block", "NotoSansSC"),
    "relief": ("NotoSansSC", "Serif"),
}
NEON = ("#48ffef", "#ff85cb", "#ffe879", "#93b9ff", "#c79aff")
# Lit face, shaded face, extrusion, bottom edge.
INKS = (
    ("#7452f4", "#301884", "#a48dff", "#301467"),
    ("#2580e9", "#132d83", "#71c6ff", "#152661"),
    ("#14899e", "#064657", "#4ce1ce", "#133c55"),
    ("#d33f86", "#811a61", "#ff99ab", "#601744"),
    ("#9d42de", "#491470", "#ee97f1", "#441355"),
    ("#ec6425", "#9d3022", "#ffbc66", "#702233"),
)
PAPERS = (
    ("#f7faff", "#e2ddff", "#8372e6", "#277bce"),
    ("#f6fbff", "#caf0f5", "#169b9f", "#435dea"),
    ("#fff6f9", "#eaddff", "#c858aa", "#6552d3"),
)


@lru_cache(maxsize=8)
def _font(weight, family):
    font = ImageFont.truetype(str(FONTS / (family + ".ttf")), 100)
    if family == "NotoSansSC":
        font.set_variation_by_axes([weight])
    return font


@lru_cache(maxsize=512)
def _ink(char, weight, family):
    font = _font(weight, family)
    left, top, right, bottom = font.getbbox(char)
    mask = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(mask).text((-left, -top), char, font=font, fill=255)
    return mask.crop(mask.getbbox())


def _project(char, rng, chinese, family):
    # Transform each character on its own plane. Keep arithmetic signs horizontal
    # and preserve the counters (enclosed white areas) of complex ideographs.
    sign = char in "+-="
    weight = 0
    if family == "NotoSansSC":
        weight = rng.choice((600, 700) if chinese else (800, 900))
    raw = _ink(char, weight, family)
    height = rng.randint(36, 43)
    width = height * min(1.13, max(.56, raw.width / raw.height)) * rng.uniform(.92, 1.11)
    if sign:
        width = 25 if char == "-" else 30
        height = width * raw.height / raw.width
    limit = 14 if family == "Brush" else 22
    if sign:
        limit = 5
    angle = math.radians(rng.uniform(-limit, limit))
    # Inverse homography, with (0, 0) at the centre of the output tile.
    extent = 0 if sign else .085 if chinese else .16
    u, v = (rng.uniform(-extent, extent) / 44 for _ in range(2))
    slant = 0 if sign else rng.uniform(-.18, .18)
    cos, sin = math.cos(angle), math.sin(angle)
    half = 80
    k = 1 - half * (u + v)

    def row(x, y, length, target):
        a = length * (x / (target * SCALE) + u / 2)
        b = length * (y / (target * SCALE) + v / 2)
        return a / k, b / k, (length / 2 - half * (a + b)) / k

    coeff = (*row(cos, sin + slant, raw.width, width),
             *row(-sin, cos, raw.height, height), u / k, v / k)
    plane = raw.transform((half * 2,) * 2, Image.Transform.PERSPECTIVE, coeff, Image.Resampling.BICUBIC)
    mask = plane.crop(plane.getbbox())
    # Bound the entire face before adding depth, including wide or steeply tilted glyphs.
    box = (47, 47) if chinese else (41, 47)
    mask.thumbnail(tuple(side * SCALE for side in box), Image.Resampling.LANCZOS)
    return mask


def _gradient(size, top, bottom):
    ramp = Image.linear_gradient("L").resize((1, size[1])).resize(size)
    return ImageOps.colorize(ramp, top, bottom)


def _relief(char, rng, ink, direction, chinese, finish, family="NotoSansSC"):
    face = _project(char, rng, chinese, family)
    shallow = chinese or char in "+-="
    depth = rng.randint(4, 6) if shallow else rng.randint(9, 14)
    dx = direction * rng.randint(2, 4 if shallow else 10)
    pad = 9
    size = (face.width + abs(dx) + 2 * pad, face.height + depth + 2 * pad)
    front = Image.new("L", size)
    front.paste(face, (pad - min(dx, 0), pad))
    # The padding keeps all translated masks inside the tile, including the blur.
    solid = front
    for i in range(1, depth + 1):
        solid = ImageChops.lighter(solid, ImageChops.offset(front, round(i * dx / depth), i))
    light, dark, side, edge = ink
    shadow = ImageChops.offset(solid, 1, 4).filter(ImageFilter.GaussianBlur(3))
    tile = Image.new("RGBA", size, edge)
    tile.putalpha(shadow.point(lambda n: n // 4))
    tile.paste(edge, (0, 0, *size), solid.filter(ImageFilter.MaxFilter(3)))
    tile.paste(_gradient(size, side, edge), (0, 0), solid)
    # A fine bevel catches the light on the upper rim and inside each counter.
    tile.paste("#ffffff", (0, 0, *size), front)
    inset = ImageChops.darker(front, ImageChops.offset(front, 0, 1 if shallow else 2))
    paint = _gradient(size, light, dark)
    if finish == "inlay" and not shallow:
        # Keep a solid outer stroke even on the thinnest side of a turned digit.
        core = inset.filter(ImageFilter.MinFilter(7))
        paint.paste(_gradient(size, "#ffffff", side), (0, 0), core)
    elif finish == "facet":
        w, h = size
        split = rng.randint(h // 3, h * 2 // 3)
        rise = direction * h // 4
        cut = Image.new("L", size)
        ImageDraw.Draw(cut).polygon([(0, split + rise), (w, split - rise), (w, h), (0, h)], fill=255)
        paint.paste(_gradient(size, side, dark), (0, 0), cut)
    tile.paste(paint, (0, 0), inset)
    return tile


def _print_glyph(char, rng, ink, direction, chinese, style, family):
    """Keep the outline continuous even where a stroke is thinner than the fill."""
    face = _project(char, rng, chinese, family)
    mask = ImageOps.expand(face, 10)
    size = mask.size
    w, h = size
    bounds = (0, 0, w, h)
    light, dark, _, edge = ink
    fine = chinese or char in "+-="
    tile = Image.new("RGBA", size)
    if style == "press":
        # Two offset print plates. Keep thin strokes dark on top.
        dx = direction * (2 if fine else 4)
        tile.paste("#05bcbc", bounds, ImageChops.offset(mask, dx, -2))
        tile.paste("#ff5063", bounds, ImageChops.offset(mask, -dx, 2))
        tile.paste("#242045", bounds, mask)
        return tile

    if style == "neon":
        tint = rng.choice(NEON)
        tile = Image.new("RGBA", size, tint)
        tile.putalpha(mask.filter(ImageFilter.GaussianBlur(4)).point(lambda n: n // 2))
        tile.paste(tint, bounds, mask)
        core = mask.filter(ImageFilter.MinFilter(3 if fine else 5))
        tile.paste("#f2ffff", bounds, core)
        if not fine:
            tile.paste("#29204a", bounds, core.filter(ImageFilter.MinFilter(3)))
        return tile

    # A continuous keyline supports the alternating bands of ink and paper.
    tile.paste(edge, bounds, mask.filter(ImageFilter.MaxFilter(3)))
    paint = _gradient(size, light, dark)
    pen = ImageDraw.Draw(paint)
    if style == "tide":
        paint.paste("#134580", bounds)
        phase = rng.uniform(0, math.tau)
        for j, y in enumerate(range(-10, h + 10, 12)):
            points = [(x, y + round(5 * math.sin(x * .09 + phase))) for x in range(w)]
            pen.line(points, ("#01b8ae", "#ff9052", "#6c68ff")[j % 3], 6)
            if not fine:
                pen.line([(x, v + 3) for x, v in points], "#fff6c6", 2)
    elif style == "hatch":
        step = 7 if fine else rng.randint(8, 10)
        for x in range(-h, w + h, step):
            pen.line((x, 0, x + direction * h, h), "#fffcf1", 1 if fine else 3)
    elif style == "dots":
        step = 6 if fine else 8
        radius = 1 if fine else 2
        for y in range(0, h, step):
            for x in range(y // step % 2 * (step // 2), w, step):
                pen.ellipse((x - radius, y - radius, x + radius, y + radius), "#fffae8")
    tile.paste(paint, (0, 0), mask)
    return tile


def _wave(rng, width, y, amplitude):
    phase, period = rng.random() * math.tau, rng.uniform(20, 53)
    return [(x, round((y + amplitude * math.sin(x / (SCALE * period) + phase)) * SCALE))
            for x in range(0, width + 4, 4)]


def _underprint(draw, rng, w, h, accent, secondary, letters):
    """Non-selectable ornaments stay in the background, never additional complete words."""
    for _ in range(6):
        x, y = rng.randrange(w), rng.randrange(h)
        r = rng.randint(42, 94)
        color = rng.choice((accent, secondary))
        draw.ellipse((x - r, y - r, x + r, y + r), color + "23")
        for _ in range(3):
            a = rng.randrange(360)
            draw.arc((x - r, y - r, x + r, y + r), a, a + 210, color + "73", 2)
            r += 7
    # Enlarged, cropped fragments of real strokes, placed without regard to target order.
    for char, _, _ in letters:
        glyph = _ink(char, 0, "Print")
        x, y = rng.randrange(glyph.width // 2), rng.randrange(glyph.height // 2)
        fragment = glyph.crop((x, y, x + glyph.width // 2, y + glyph.height // 2))
        mask = fragment.resize((104, 104)).rotate(rng.randint(-30, 30), Image.Resampling.BILINEAR)
        draw.bitmap((rng.randint(-42, w - 64), rng.randint(-42, h - 64)),
                    mask.point(lambda p: p * .35), rng.choice((accent, secondary)))
    for _ in range(2):
        wave = _wave(rng, w, rng.randint(15, h // SCALE - 15), rng.randint(22, 52))
        for offset in range(0, 36, 6):
            draw.line([(x, y + offset) for x, y in wave], secondary + "4f", 2)


class Lettering:
    """One surface treatment per challenge, shared across GIF frames and decoys."""

    def __init__(self, rng, size, letters, *, chinese=False, animated=False, style=None):
        self.size = size
        self.style = style or rng.choice(STYLES)
        if self.style not in STYLES:
            raise ValueError("Unknown lettering style")
        w, h = (n * SCALE for n in size)
        top, bottom, accent, secondary = rng.choice(PAPERS)
        if self.style == "neon":
            top, bottom, accent, secondary = "#101933", "#28194a", "#607bea", "#a051bc"
        elif self.style == "press":
            top, bottom, accent, secondary = "#fff9e9", "#f7e8d3", "#eb7359", "#259899"
        elif self.style == "tide":
            top, bottom, accent, secondary = "#f6fff9", "#bfefec", "#139e9b", "#308bd3"
        elif self.style == "dots":
            top, bottom, accent, secondary = "#fffbcc", "#ffe8de", "#f0784b", "#8661cc"
        self.paper = _gradient((w, h), top, bottom)
        draw = ImageDraw.Draw(self.paper, "RGBA")
        if self.style == "neon":
            for x in range(0, w, 34):
                draw.line((x, 0, x, h), accent + "42")
            for y in range(0, h, 34):
                draw.line((0, y, w, y), accent + "42")
        elif self.style == "dots":
            # Screen print: offset rows with a fading dot radius.
            for y in range(0, h, 13):
                r = 1 + round(3 * (1 - y / h))
                for x in range(6 * (y // 13 % 2), w, 13):
                    draw.ellipse((x - r, y - r, x + r, y + r), accent + "55")
        elif self.style == "press":
            for x in range(-h, w, 21):
                draw.line((x, 0, x + h, h), secondary + "33", 2)
            for _ in range(4):
                x, y = rng.randrange(w), rng.randrange(h)
                draw.ellipse((x - 57, y - 57, x + 57, y + 57), outline=accent + "4d", width=5)
        else:
            for _ in range(3):
                wave = _wave(rng, w, rng.uniform(0, size[1]), rng.randint(9, 26))
                for j in range(7):
                    draw.line([(x, y + j * 6) for x, y in wave], accent + "46", 1)
        if chinese:
            _underprint(draw, rng, w, h, accent, secondary, letters)
        for _ in range(w * h // 1900):
            x, y = rng.randrange(w), rng.randrange(h)
            radius = rng.choice((2, 3, 5, 8))
            color = rng.choice((accent, secondary)) + "78"
            if radius < 5:
                draw.ellipse((x, y, x + radius, y + radius), color)
            else:
                draw.arc((x - radius, y - radius, x + radius, y + radius),
                         rng.randrange(90), rng.randrange(160, 355), color, 2)

        self.overlay = Image.new("RGBA", (w, h))
        pen = ImageDraw.Draw(self.overlay)
        for i, tint in enumerate((accent, secondary)):
            path = _wave(rng, w, size[1] * rng.uniform(.33, .67), rng.randint(9, 23))
            pen.line(path, tint + "82", 2 + i)
        if not chinese and not animated:
            a, b = rng.sample((12, 23, 42, 56, 74), 2)
            # A single ribbon passes behind some strokes and over others.
            phase = rng.random() * math.tau
            wave = [(x, round(SCALE * (a + (b - a) * x / w + 13 * math.sin(9 * x / w + phase))))
                    for x in range(0, w + 4, 3)]
            draw.line(wave, secondary + "c0", 5)
            pen.line(wave, secondary + "8a", 3)
        palette = rng.sample(INKS, rng.choice((1, 2, 3, 5)))
        finishes = ("solid", "facet") if chinese or animated else ("solid", "inlay", "facet")
        self.finish = rng.choice(finishes)
        self.direction = rng.choice((-1, 1))
        if chinese:
            families = (list(HAN_FONTS) * math.ceil(len(letters) / len(HAN_FONTS)))[:len(letters)]
            rng.shuffle(families)
        else:
            self.family = rng.choice(LATIN_FONTS[self.style])
            families = [self.family] * len(letters)
        self.layers = []
        for (char, x, y), family in zip(letters, families):
            tile = self.glyph(char, rng, rng.choice(palette), chinese, family)
            pos = (x * SCALE - tile.width // 2, y * SCALE - tile.height // 2)
            self.layers.append((tile, pos))

    def glyph(self, char, rng, ink, chinese, family):
        if self.style == "relief":
            return _relief(char, rng, ink, self.direction, chinese, self.finish, family)
        return _print_glyph(char, rng, ink, self.direction, chinese, self.style, family)

    def render(self, hidden=None, *, back=None, front=None):
        result = self.paper.copy()
        if back:
            result.paste(back[0], back[1], back[0])
        for i, (tile, pos) in enumerate(self.layers):
            if hidden != i:
                result.paste(tile, pos, tile)
        if front:
            result.paste(front[0], front[1], front[0])
        result.paste(self.overlay, (0, 0), self.overlay)
        return result.resize(self.size, Image.Resampling.LANCZOS)


def typeset(label, rng, *, animated=False, style=None):
    """Centre the run with a varying baseline and bounded horizontal jitter."""
    chars = label.replace(" ", "")
    step = 68 if animated else 52
    start = (280 - step * (len(chars) - 1)) // 2
    phase = rng.random() * math.tau
    letters = []
    for i, char in enumerate(chars):
        offset = round(8 * math.sin(i * 1.6 + phase)) + rng.randint(-3, 3)
        x = start + i * step + (0 if animated else rng.randint(-2, 2))
        letters.append((char, x, 44 + offset))
    return Lettering(rng, (280, 88), letters, animated=animated, style=style)


BLINK_STEPS = 10
FRAME_MS = 60


def _orbit(step, direction, rise):
    # Diametrically opposed points on an ellipse. At each crossing the
    # upper letter passes behind the answers, the lower one in front.
    angle = math.tau * step / (4 * BLINK_STEPS)
    x = 118 * direction * math.sin(angle)
    depth = math.cos(angle)
    return [(140 + sign * x, 44 + sign * rise * depth, sign * depth)
            for sign in (1, -1)]


def orbit_frames(answer, extras, rng):
    """Four 600 ms blinks while the two decoys complete one orbit."""
    scene = typeset(answer, rng, animated=True)
    order = rng.sample(range(4), 4)
    direction = rng.choice((-1, 1))
    rise = rng.randint(19, 21)
    tiles = [scene.glyph(char, rng, ink, False, scene.family)
             for char, ink in zip(extras, rng.sample(INKS, 2))]

    def passing(step):
        layers = []
        for tile, (x, y, depth) in zip(tiles, _orbit(step, direction, rise)):
            scale = .67 + .09 * depth
            size = tuple(round(length * scale) for length in tile.size)
            glyph = tile.resize(size, Image.Resampling.LANCZOS)
            pos = (round(x * SCALE - glyph.width / 2), round(y * SCALE - glyph.height / 2))
            layers.append((glyph, pos))
        if BLINK_STEPS <= step < 3 * BLINK_STEPS:
            layers.reverse()
        return dict(front=layers[0], back=layers[1])

    # Quantize against all six colours, even when an answer letter is hidden.
    palette = scene.render(**passing(0)).quantize(colors=80)
    for step in range(4 * BLINK_STEPS):
        frame = scene.render(order[step // BLINK_STEPS], **passing(step))
        yield frame.quantize(palette=palette, dither=Image.Dither.NONE)
