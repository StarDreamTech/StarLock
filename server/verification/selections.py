"""Ordered text clicks and semantic image grids, with private answer geometry."""
import base64
import json
import math
import secrets
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from random import SystemRandom

from PIL import Image, ImageOps

from .lettering import Lettering
from .sliders import png

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
CLICK_WIDTH, CLICK_HEIGHT, CLICK_COUNT = 300, 180, 3
CLICK_CHARACTERS = (
    '星月山水风云花鸟鱼雨春夏秋冬红蓝绿紫光梦海林石竹火马金银木'
    '雪虹雷霞河湖松叶果泉岛桥城钟灯夜帆舟鹿兔猫象牛羊龙鹤燕'
    '琴书画茶酒歌诗乐笑心安福喜香远晴空明天白飞南北东西路'
    '彩沙田树园贝草浪帘窗船宫谷羽蝶鹰梅'
)
CLICK_OPTIONS = 8
SEMANTIC_QUESTIONS = {
    'car': ('请选择所有用于道路行驶的小汽车', '请选择所有有四个车轮的小汽车'),
    'boat': ('请选择所有能在水上航行的交通工具', '请选择所有可以载人在水面行驶的交通工具'),
    'fruit': ('请选择所有可以食用的水果', '请选择所有生长在植物上的水果'),
}


def _click_centres(rng):
    # Start from a complete packing. Greedy random placement often gets stuck
    # at seven, making the fallback grid the most frequent layout.
    if rng.randrange(2):
        centers = [(x + rng.randint(-6, 6), y + rng.randint(-12, 12))
                   for y in (48, 132) for x in (42, 114, 186, 258)]
    else:
        staggered = [(x, y) for y in (36, 144) for x in (50, 150, 250)] + [(100, 90), (200, 90)]
        centers = [(x + rng.randint(-10, 10), y + rng.randint(-1, 1)) for x, y in staggered]
    for _ in range(3):
        rng.shuffle(centers)
        for i in range(len(centers)):
            others = centers[:i] + centers[i + 1:]
            for attempt in range(14):
                if attempt < 7:
                    x, y = rng.randint(35, CLICK_WIDTH - 35), rng.randint(35, CLICK_HEIGHT - 35)
                else:
                    x, y = centers[i][0] + rng.randint(-14, 14), centers[i][1] + rng.randint(-14, 14)
                    if not (35 <= x <= CLICK_WIDTH - 35 and 35 <= y <= CLICK_HEIGHT - 35):
                        continue
                # Keep both the round hit areas and the square glyphs disjoint.
                if all(math.hypot(x - u, y - v) >= 59 and max(abs(x - u), abs(y - v)) >= 51
                       for u, v in others):
                    centers[i] = (x, y)
                    break
    return centers


def generate_text_click():
    rng = SystemRandom()
    characters = rng.sample(CLICK_CHARACTERS, CLICK_OPTIONS)
    targets = rng.sample(range(CLICK_OPTIONS), CLICK_COUNT)
    centers = _click_centres(rng)
    rng.shuffle(centers)
    letters = [(char, x, y) for char, (x, y) in zip(characters, centers)]
    image = Lettering(rng, (CLICK_WIDTH, CLICK_HEIGHT), letters, chinese=True).render()
    # Bound transfer size on small screens, without adding dithering to fine strokes.
    image = image.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    payload = {'instruction': '请依次点击 ' + ' → '.join('「' + characters[index] + '」' for index in targets),
               'image': png(image), 'image_width': CLICK_WIDTH, 'image_height': CLICK_HEIGHT,
               'required_clicks': CLICK_COUNT}
    solution = {'targets': [{'x': centers[index][0] / CLICK_WIDTH, 'y': centers[index][1] / CLICK_HEIGHT} for index in targets],
                'radius': 27}
    return payload, solution


def matches_text_click(payload, solution, answer):
    if not isinstance(answer, dict) or set(answer) != {'points'} or not isinstance(answer['points'], list):
        return False
    points = answer['points']
    if len(points) != len(solution['targets']):
        return False
    for point, target in zip(points, solution['targets']):
        if not isinstance(point, dict) or set(point) != {'x', 'y'}:
            return False
        if any(type(point[key]) not in (int, float) or not 0 <= point[key] <= 1 or not math.isfinite(point[key]) for key in ('x', 'y')):
            return False
        distance = math.hypot((point['x'] - target['x']) * payload['image_width'],
                              (point['y'] - target['y']) * payload['image_height'])
        if distance > solution['radius']:
            return False
    return True


@lru_cache(maxsize=1)
def semantic_catalog():
    return json.loads((ASSETS / 'semantic' / 'manifest.json').read_text())['images']


@lru_cache(maxsize=32)
def semantic_tile(filename):
    with Image.open(ASSETS / 'semantic' / filename) as original:
        image = ImageOps.fit(original.convert('RGB'), (192, 192), Image.Resampling.LANCZOS)
        stream = BytesIO()
        image.save(stream, 'JPEG', quality=84, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(stream.getvalue()).decode()


def generate_semantic_grid():
    rng = SystemRandom()
    category = rng.choice(tuple(SEMANTIC_QUESTIONS))
    source = semantic_catalog()
    targets = rng.sample([item for item in source if item['category'] == category], rng.randint(2, 4))
    distractors = rng.sample([item for item in source if item['category'] != category], 9 - len(targets))
    items = targets + distractors
    rng.shuffle(items)
    tiles, expected = [], []
    for item in items:
        tile_id = 'tile_' + secrets.token_urlsafe(12)
        tiles.append({'id': tile_id, 'image': semantic_tile(item['file'])})
        if item['category'] == category:
            expected.append(tile_id)
    payload = {'instruction': rng.choice(SEMANTIC_QUESTIONS[category]), 'columns': 3, 'tiles': tiles}
    return payload, {'tile_ids': expected}


def matches_semantic_grid(payload, solution, answer):
    if not isinstance(answer, dict) or set(answer) != {'tile_ids'} or not isinstance(answer['tile_ids'], list):
        return False
    ids = answer['tile_ids']
    if not 1 <= len(ids) <= 9 or any(not isinstance(value, str) or not 1 <= len(value) <= 80 for value in ids):
        return False
    if len(ids) != len(set(ids)) or not set(ids).issubset({tile['id'] for tile in payload['tiles']}):
        return False
    return set(ids) == set(solution['tile_ids'])
