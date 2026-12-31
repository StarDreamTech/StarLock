"""Raster-only challenge lettering. The browser gets the flattened result, never the layers."""
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

# Work at twice the display resolution. Dimensions below are in display pixels.
SCALE = 2
FONT = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "NotoSansSC.ttf"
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


@lru_cache(maxsize=4)
def _font(weight):
    font = ImageFont.truetype(str(FONT), 100)
    font.set_variation_by_axes([weight])
    return font


@lru_cache(maxsize=256)
def _ink(char, weight):
    font = _font(weight)
    left, top, right, bottom = font.getbbox(char)
    mask = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(mask).text((-left, -top), char, font=font, fill=255)
    return mask.crop(mask.getbbox())


def _project(char, rng, chinese):
    # Transform each character on its own plane. Keep arithmetic signs horizontal
    # and preserve the counters (enclosed white areas) of complex ideographs.
    sign = char in "+-="
    weight = rng.choice((600, 700) if chinese else (800, 900))
    raw = _ink(char, weight)
    height = rng.randint(36, 43)
    width = height * min(1.13, max(.56, raw.width / raw.height)) * rng.uniform(.92, 1.11)
    if sign:
        width = 25 if char == "-" else 30
        height = width * raw.height / raw.width
    limit = 5 if sign else 17 if chinese else 23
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


def _relief(char, rng, ink, direction, chinese, finish):
    face = _project(char, rng, chinese)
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


def _wave(rng, width, y, amplitude):
    phase, period = rng.random() * math.tau, rng.uniform(20, 53)
    return [(x, round((y + amplitude * math.sin(x / (SCALE * period) + phase)) * SCALE))
            for x in range(0, width + 4, 4)]


class Lettering:
    """One palette and light direction per challenge, shared across GIF frames."""

    def __init__(self, rng, size, letters, *, chinese=False, animated=False):
        self.size = size
        w, h = (n * SCALE for n in size)
        top, bottom, accent, secondary = rng.choice(PAPERS)
        self.paper = _gradient((w, h), top, bottom)
        draw = ImageDraw.Draw(self.paper, "RGBA")
        for _ in range(3):
            wave = _wave(rng, w, rng.uniform(0, size[1]), rng.randint(9, 26))
            for j in range(7):
                draw.line([(x, y + j * 6) for x, y in wave], accent + "34", 1)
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
        finish = rng.choice(finishes)
        direction = rng.choice((-1, 1))
        self.layers = []
        for char, x, y in letters:
            tile = _relief(char, rng, rng.choice(palette), direction, chinese, finish)
            pos = (x * SCALE - tile.width // 2, y * SCALE - tile.height // 2)
            self.layers.append((tile, pos))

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


def typeset(label, rng, *, animated=False):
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
    return Lettering(rng, (280, 88), letters, animated=animated)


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
    tiles = [_relief(char, rng, ink, direction, False, "solid")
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
