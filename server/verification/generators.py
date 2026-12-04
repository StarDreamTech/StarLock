"""Extracted from StarDreamCaptcha: character rendering, arithmetic and visual noise.

No StarDream settings, registration, email delivery or answer-bearing public API.
"""
import base64
import math
import secrets
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from random import SystemRandom

from PIL import Image, ImageDraw, ImageFont
from .sliders import SLIDER_TYPES, generate_slider
from .rotations import generate_rotation
from .selections import ASSETS, generate_text_click, generate_semantic_grid

# Noto Sans SC is already vendored under SIL OFL 1.1. Weights stay in the file's wght axis.
INK = ((36, 22, 64), (24, 42, 86), (62, 28, 72), (32, 58, 62))
SCRATCH = ((176, 160, 204), (156, 176, 210), (204, 170, 186), (164, 150, 190))

TYPES = ("text", "digits", "arithmetic", *SLIDER_TYPES, "rotate", "text_click", "semantic_grid", "gif_letters")
ALPHABET = "ABDEFGHJLMNPQRT3456789"
GIF_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ"


@dataclass(frozen=True)
class GeneratedChallenge:
    answer: str
    payload: dict
    solution: dict | None = None


@lru_cache(maxsize=24)
def captcha_font(size, weight):
    path = ASSETS / "fonts" / "NotoSansSC.ttf"
    if not path.is_file():
        raise FileNotFoundError("NotoSansSC.ttf is required to draw captcha text")
    font = ImageFont.truetype(str(path), size)
    font.set_variation_by_axes([weight])
    return font


def paint_distraction(draw, rng, width, height):
    for _ in range(8):
        draw.line([(rng.randrange(width), rng.randrange(height)) for _ in range(2)],
                  fill=rng.choice(SCRATCH), width=rng.choice((1, 2)))
    for _ in range(4):
        x, y = rng.randrange(max(1, width - 30)), rng.randrange(max(1, height - 20))
        draw.arc((x, y, x + rng.randint(48, 130), y + rng.randint(22, 54)),
                 rng.randrange(300), rng.randrange(300), fill=rng.choice(SCRATCH), width=1)
    for _ in range(22):
        x, y, radius = rng.randrange(width), rng.randrange(height), rng.choice((1, 2))
        draw.ellipse((x, y, x + radius, y + radius), fill=rng.choice(SCRATCH))
    origin = rng.randint(16, max(17, height - 16))
    amplitude = rng.randint(4, 9)
    phase = rng.random() * math.tau
    points = [(x, origin + int(amplitude * math.sin(x / 13 + phase))) for x in range(0, width, 7)]
    draw.line(points, fill=rng.choice(SCRATCH), width=1)


def scratch_overlay(rng, width, height):
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for _ in range(5):
        color = rng.choice(SCRATCH) + (110,)
        draw.line([(rng.randrange(width), rng.randrange(height)) for _ in range(2)], fill=color, width=1)
    return layer


def stamp_glyph(image, character, center, font, fill, angle):
    tile = Image.new("RGBA", (84, 84), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((42, 42), character, font=font, fill=fill + (255,), anchor="mm")
    if angle:
        tile = tile.rotate(angle, resample=Image.Resampling.BICUBIC, center=(42, 42))
    image.paste(tile, (int(center[0]) - 42, int(center[1]) - 42), tile)


def styled_characters(label, rng, y_range):
    placed = []
    widths = []
    for character in label:
        if character == " ":
            widths.append(12)
            placed.append(None)
            continue
        font = captcha_font(rng.randint(30, 37), rng.choice((520, 680, 800)))
        bounds = font.getbbox(character)
        widths.append(max(16, bounds[2] - bounds[0] + rng.randint(2, 7)))
        placed.append(font)
    cursor = max(8, (280 - sum(widths)) / 2)
    styles = []
    for character, font, width in zip(label, placed, widths):
        if font is not None:
            styles.append((character, font, (cursor + width / 2, rng.randint(*y_range)),
                           rng.choice(INK), rng.randint(-14, 14)))
        cursor += width
    return styles


def generate_gif_letters():
    rng = SystemRandom()
    answer = "".join(secrets.choice(GIF_ALPHABET) for _ in range(4))
    styles = []
    for index, letter in enumerate(answer):
        styles.append((letter, captcha_font(rng.choice((32, 34, 36)), rng.choice((560, 720, 840))),
                       (38 + 68 * index, 44), rng.choice(INK), rng.randint(-11, 11)))
    base = Image.new("RGB", (280, 88), (245, 240, 250))
    draw = ImageDraw.Draw(base)
    paint_distraction(draw, rng, 280, 88)
    for x in range(38, 280, 68):
        draw.arc((x - 20, 18, x + 20, 70), 18, 162, fill=(214, 200, 226), width=1)
    overlay = scratch_overlay(rng, 280, 88)
    frames = []
    for hidden in rng.sample(range(4), 4):
        frame = base.copy()
        for index, (letter, font, center, fill, angle) in enumerate(styles):
            if index != hidden:
                stamp_glyph(frame, letter, center, font, fill, angle)
        frame.paste(overlay, (0, 0), overlay)
        frames.append(frame)
    buffer = BytesIO()
    # Two cycles finish in under five seconds; users can explicitly replay.
    frames[0].save(buffer, format="GIF", save_all=True, append_images=frames[1:], duration=600, loop=1, disposal=2)
    return GeneratedChallenge(answer, {
        "instruction": "观察动画，按从左到右的顺序输入 4 个字母",
        "image": "data:image/gif;base64," + base64.b64encode(buffer.getvalue()).decode(),
        "image_width": 280,
        "image_height": 88,
        "input_mode": "text",
    })


def generate(kind, rotation_source="preset", image=None):
    if kind not in TYPES:
        raise ValueError("Unsupported challenge type")
    if kind == "gif_letters":
        return generate_gif_letters()
    if kind in ("text_click", "semantic_grid"):
        payload, solution = generate_text_click() if kind == "text_click" else generate_semantic_grid()
        return GeneratedChallenge("", payload, solution)
    if kind in SLIDER_TYPES:
        payload, solution = generate_slider(kind, image=image)
        return GeneratedChallenge("", payload, solution)
    if kind == "rotate":
        payload, solution = generate_rotation(rotation_source, image=image)
        return GeneratedChallenge("", payload, solution)
    question = "请输入图片中的字符"
    if kind == "arithmetic":
        left, right = secrets.randbelow(8) + 1, secrets.randbelow(8) + 1
        operator = secrets.choice(("+", "-"))
        if operator == "-" and right > left:
            left, right = right, left
        label = f"{left} {operator} {right} = ?"
        answer = str(left + right if operator == "+" else left - right)
        question = "请输入图片中算式的结果"
    else:
        label = "".join(secrets.choice("23456789" if kind == "digits" else ALPHABET) for _ in range(5))
        answer = label
        if kind == "digits":
            question = "请输入图片中的数字"
    rng = SystemRandom()
    image = Image.new("RGB", (280, 88), (244, 246, 252))
    draw = ImageDraw.Draw(image)
    paint_distraction(draw, rng, 280, 88)
    for character, font, center, fill, angle in styled_characters(label, rng, (40, 50)):
        stamp_glyph(image, character, center, font, fill, angle)
    overlay = scratch_overlay(rng, 280, 88)
    image.paste(overlay, (0, 0), overlay)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return GeneratedChallenge(answer, {
        "instruction": question,
        "image": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(),
        "image_width": 280,
        "image_height": 88,
        "input_mode": "numeric" if kind in ("digits", "arithmetic") else "text",
    })
