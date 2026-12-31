"""Rendering invariants for the flattened, server-side text challenges."""
from base64 import b64decode
from io import BytesIO
from random import Random
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageChops

from verification.generators import _encode_gif, generate
from verification.lettering import (HAN_FONTS, INKS, LATIN_FONTS, SCALE, STYLES, Lettering,
                                    _ink, _orbit, _relief, orbit_frames, typeset)
from verification.selections import CLICK_CHARACTERS, _click_centres, generate_text_click


class LetteringTests(TestCase):
    def test_fonts_cover_their_alphabets_without_missing_glyph_boxes(self):
        self.assertEqual(len(set(CLICK_CHARACTERS)), len(CLICK_CHARACTERS))
        for families, alphabet in ((HAN_FONTS, CLICK_CHARACTERS),
                                   (set().union(*LATIN_FONTS.values()), "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-=?")):
            for family in families:
                with self.subTest(family=family, alphabet=alphabet):
                    glyphs = [_ink(c, 700 if family == "NotoSansSC" else 0, family) for c in alphabet]
                    self.assertTrue(all(g.getbbox() for g in glyphs))
                    self.assertEqual(len({(g.size, g.tobytes()) for g in glyphs}), len(alphabet))

    def test_every_style_is_distinct_and_the_gif_decoys_share_it(self):
        samples = set()
        for style in STYLES:
            scene = typeset("QAFM", Random(8), style=style, animated=True)
            samples.add(scene.render().tobytes())
            with patch("verification.lettering.typeset", return_value=scene), \
                    patch.object(scene, "glyph", wraps=scene.glyph) as paint:
                next(orbit_frames("QAFM", "BS", Random(2)))
            self.assertEqual([(call.args[0], call.args[-1]) for call in paint.call_args_list],
                             [("B", scene.family), ("S", scene.family)])
        self.assertEqual(len(samples), len(STYLES))

    def test_all_eight_candidates_have_clearance_and_three_typefaces(self):
        rng = Random(123)
        for _ in range(100):
            centers = _click_centres(rng)
            self.assertEqual(len(centers), 8)
            for i, (x, y) in enumerate(centers):
                self.assertTrue(35 <= x <= 265 and 35 <= y <= 145)
                for u, v in centers[:i]:
                    self.assertGreater((x-u)**2 + (y-v)**2, 54**2)
                    self.assertGreaterEqual(max(abs(x-u), abs(y-v)), 51)
        letters = [(char, *pt) for char, pt in zip("琴绿风雨梦木飞花", centers)]
        for style in STYLES:
            with patch.object(Lettering, "glyph", autospec=True, side_effect=Lettering.glyph) as paint:
                scene = Lettering(rng, (300, 180), letters, chinese=True, style=style)
            self.assertEqual({call.args[-1] for call in paint.call_args_list}, set(HAN_FONTS))
            for tile, (x, y) in scene.layers:
                left, top, right, bottom = tile.getchannel("A").getbbox()
                self.assertTrue(x + left >= 0 and y + top >= 0)
                self.assertTrue(x + right <= 300*SCALE and y + bottom <= 180*SCALE)

    def test_mixed_runs_stay_inside_the_image_and_do_not_overlap(self):
        for seed, style in enumerate(STYLES * 2):
            for label in ("MMMMM", "69832", "1 - 8 = ?", "8 + 8 = ?"):
                scene = typeset(label, Random(seed), style=style)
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

    def test_flat_png(self):
        for kind in ("text", "arithmetic", "digits"):
            payload = generate(kind).payload
            self.assertEqual(set(payload), {"image", "image_width", "image_height", "instruction", "input_mode"})
            data = b64decode(payload["image"].split(",")[1])
            self.assertLess(len(data), 100_000)
            with Image.open(BytesIO(data)) as image:
                self.assertEqual((image.format, image.mode), ("PNG", "RGB"))

    def test_decoys_travel_in_opposite_directions_without_colliding(self):
        for direction in (-1, 1):
            path = [_orbit(i, direction, 19) for i in range(41)]
            for (a, b), (c, d) in zip(path, path[1:]):
                self.assertLess((c[0] - a[0]) * (d[0] - b[0]), 0)
                self.assertGreaterEqual((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2, 38 ** 2)
            for i in (0, 20):
                a, b = path[i]
                self.assertAlmostEqual(a[0], b[0])
                self.assertAlmostEqual(a[2], -b[2])
            self.assertLess(path[0][0][2] * path[20][0][2], 0)
            for start, end in zip(path[0], path[-1]):
                for a, b in zip(start, end):
                    self.assertAlmostEqual(a, b)

    def test_gif_round_trip_preserves_fixed_letters_and_leaves_no_trails(self):
        # Capture frames before GIF delta encoding, including the layer order.
        scene = typeset("QAFM", Random(5), animated=True)
        with patch("verification.lettering.typeset", return_value=scene), \
                patch.object(scene, "render", wraps=scene.render) as render:
            raw = list(orbit_frames("QAFM", "BS", Random(7)))
        data = _encode_gif(iter(raw))
        self.assertLess(len(data), 100_000)
        calls = render.call_args_list[1:]  # The first render prepares the palette.
        self.assertEqual(len(calls), 40)
        self.assertCountEqual([call.args[0] for call in calls[::10]], range(4))
        original = [scene.render(hidden).quantize(palette=raw[0], dither=Image.Dither.NONE).convert("RGB")
                    for hidden in range(4)]
        with Image.open(BytesIO(data)) as image:
            for i, call in enumerate(calls):
                self.assertEqual(call.args, calls[i // 10 * 10].args)
                image.seek(i)
                frame = image.convert("RGB")
                self.assertIsNone(ImageChops.difference(raw[i].convert("RGB"), frame).getbbox())
                # Outside the two moving tiles, every pixel must be stationary
                # for this blink phase, including the missing letter's shadow.
                mask = Image.new("L", frame.size, 255)
                for name in ("front", "back"):
                    glyph, (x, y) = call.kwargs[name]
                    mask.paste(0, (x // SCALE - 3, y // SCALE - 3,
                                   (x + glyph.width) // SCALE + 4, (y + glyph.height) // SCALE + 4))
                expected = original[call.args[0]]
                diff = ImageChops.difference(frame, expected)
                self.assertIsNone(ImageChops.multiply(diff, mask.convert("RGB")).getbbox())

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
