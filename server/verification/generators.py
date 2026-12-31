"""Extracted from StarDreamCaptcha: character rendering, arithmetic and visual noise.

No StarDream settings, registration, email delivery or answer-bearing public API.
"""
import base64
import secrets
from dataclasses import dataclass
from io import BytesIO
from random import SystemRandom

from .lettering import FRAME_MS, orbit_frames, typeset
from .sliders import SLIDER_TYPES, generate_slider
from .rotations import generate_rotation
from .selections import generate_text_click, generate_semantic_grid

TYPES = ("text", "digits", "arithmetic", *SLIDER_TYPES, "rotate", "text_click", "semantic_grid", "gif_letters")
ALPHABET = "ABDEFGHJLMNPQRT3456789"
GIF_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ"


@dataclass(frozen=True)
class GeneratedChallenge:
    answer: str
    payload: dict
    solution: dict | None = None


def _encode_gif(frames):
    buffer = BytesIO()
    # Two cycles finish in under five seconds; users can explicitly replay.
    first = next(frames)
    # Share one colour table and write frame deltas without clearing the canvas.
    first.save(buffer, format="GIF", save_all=True, append_images=frames, duration=FRAME_MS,
               loop=1, disposal=1, palette=first.getpalette(), optimize=True)
    return buffer.getvalue()


def generate_gif_letters():
    rng = SystemRandom()
    answer = "".join(secrets.choice(GIF_ALPHABET) for _ in range(4))
    extras = rng.sample([letter for letter in GIF_ALPHABET if letter not in answer], 2)
    frames = orbit_frames(answer, extras, rng)
    return GeneratedChallenge(answer, {
        "instruction": "忽略移动的字母，从左到右填 4 个固定字母",
        "image": "data:image/gif;base64," + base64.b64encode(_encode_gif(frames)).decode(),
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
    image = typeset(label, SystemRandom()).render()
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return GeneratedChallenge(answer, {
        "instruction": question,
        "image": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(),
        "image_width": 280,
        "image_height": 88,
        "input_mode": "numeric" if kind in ("digits", "arithmetic") else "text",
    })
