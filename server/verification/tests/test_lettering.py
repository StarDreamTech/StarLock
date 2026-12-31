"""Rendering invariants for the flattened, server-side text challenges."""
from base64 import b64decode
from io import BytesIO
from random import Random
from unittest import TestCase

from PIL import Image, ImageChops

from verification.generators import generate
from verification.lettering import INKS, SCALE, _relief, typeset
from verification.selections import generate_text_click


class LetteringTests(TestCase):
    def test_mixed_runs_stay_inside_the_image_and_do_not_overlap(self):
        for seed in range(12):
            for label in ("MMMMM", "69832", "1 - 8 = ?", "8 + 8 = ?"):
                scene = typeset(label, Random(seed))
                previous = 0
                for tile, (x, y) in scene.layers:
                    ink = tile.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                    left, top, right, bottom = ink.getbbox()
                    self.assertGreaterEqual(x + left, previous)
                    self.assertGreater(y + top, 0)
                    self.assertLess(y + bottom, 88 * SCALE)
                    previous = x + right
                self.assertLess(previous, 280 * SCALE)

    def test_finishes_preserve_the_same_silhouette_and_change_the_face(self):
        tiles = [_relief("8", Random(8), INKS[0], -1, False, finish)
                 for finish in ("solid", "facet", "inlay")]
        for tile in tiles[1:]:
            self.assertIsNone(ImageChops.difference(tiles[0].getchannel("A"), tile.getchannel("A")).getbbox())
            self.assertIsNotNone(ImageChops.difference(tiles[0].convert("RGB"), tile.convert("RGB")).getbbox())

    def test_flat_png_and_frame_palette(self):
        for kind in ("text", "arithmetic", "digits", "gif_letters"):
            payload = generate(kind).payload
            self.assertEqual(set(payload), {"image", "image_width", "image_height", "instruction", "input_mode"})
            data = b64decode(payload["image"].split(",")[1])
            self.assertLess(len(data), 100_000)
            with Image.open(BytesIO(data)) as image:
                if kind != "gif_letters":
                    self.assertEqual((image.format, image.mode), ("PNG", "RGB"))
                    continue
                # While one letter disappears the three visible instances of
                # every other letter must stay pixel-identical, including shadows.
                frames = []
                for i in range(4):
                    image.seek(i)
                    frames.append(image.convert("RGB"))
                for x in range(38, 280, 68):
                    crops = [frame.crop((x - 31, 0, x + 31, 88)).tobytes() for frame in frames]
                    self.assertEqual(sorted(crops.count(crop) for crop in crops), [1, 3, 3, 3])

    def test_click_centres_have_clearance(self):
        for _ in range(8):
            payload, solution = generate_text_click()
            targets = solution["targets"]
            for index, point in enumerate(targets):
                x, y = point["x"] * payload["image_width"], point["y"] * payload["image_height"]
                radius = solution["radius"]
                self.assertTrue(radius < x < payload["image_width"] - radius)
                self.assertTrue(radius < y < payload["image_height"] - radius)
                for other in targets[:index]:
                    dx, dy = x - other["x"] * payload["image_width"], y - other["y"] * payload["image_height"]
                    self.assertGreater(dx ** 2 + dy ** 2, (2 * radius) ** 2)
