"""Menu icon, store icon and screenshots. Run from the project root."""
import random
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, 'tools')
import gen
import preview


def can(d, x, y, s):
    """A spray can, `s` pixels per unit, with its mist to the left."""
    d.rounded_rectangle([x, y + 6 * s, x + 11 * s, y + 22 * s], radius=2 * s, fill=255)
    d.rectangle([x + 3 * s, y + 3 * s, x + 8 * s, y + 6 * s], fill=255)
    d.rectangle([x + 4 * s, y + 1 * s, x + 6 * s, y + 3 * s], fill=255)
    d.rectangle([x, y + 11 * s, x + 11 * s, y + 12 * s], fill=0)
    d.rectangle([x, y + 17 * s, x + 11 * s, y + 18 * s], fill=0)


def menu_icon():
    im = Image.new('L', (25, 25), 0)
    d = ImageDraw.Draw(im)
    can(d, 12, 1, 1)
    for p in [(14, 3), (9, 2), (7, 4), (9, 5), (4, 1), (4, 4), (6, 7), (2, 6), (8, 9),
              (1, 2), (3, 9), (9, 7)]:
        d.point(p, fill=255)
    d.point((14, 3), fill=0)
    im.convert('1', dither=Image.Dither.NONE).save('resources/images/menu_icon.png')


def store_icon(path):
    im = Image.new('L', (144, 168), 0)
    d = ImageDraw.Draw(im)
    can(d, 84, 4, 4)
    rng = random.Random(7)
    for _ in range(420):
        dist = rng.random()
        x = int(96 - 90 * dist)
        y = int(10 + rng.gauss(0, 3 + 22 * dist))
        if 0 <= y < 96:
            d.rectangle([x, y, x + 1, y + 1], fill=255)
    for text, y in (('RANDOM', 100), ('FUZZY', 133)):
        f = ImageFont.truetype(gen.FAT, 200)
        box = f.getbbox(text)
        g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
        ImageDraw.Draw(g).text((-box[0], -box[1]), text, font=f, fill=255)
        im.paste(255, (4, y), g.resize((136, 29), Image.LANCZOS))
    im.point(lambda v: 255 if v > 118 else 0).convert('1').save(path)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp'
    menu_icon()
    store_icon(f'{out}/Random Fuzzy icoon 144x168.png')
    for n, (style, hour, minute) in enumerate([(52, 14, 24), (36, 12, 45), (39, 16, 10)], 1):
        preview.face(style, hour, minute).convert('1').save(
            f'{out}/Random Fuzzy screenshot {n}.png')
