"""Draws the face as src/c/main.c does, for previews and the screenshot."""
from PIL import Image, ImageDraw, ImageFilter

import gen

NAMES = ['TWAALF', 'ÉÉN', 'TWEE', 'DRIE', 'VIER', 'VIJF', 'ZES', 'ZEVEN', 'ACHT',
         'NEGEN', 'TIEN', 'ELF']


def stamp(screen, atlas, box, x, y):
    x0, y0, w, h = box
    part = atlas.crop((x0, y0, x0 + w, y0 + h))
    for dx, dy in ((-2, -1), (-2, 1), (2, -1), (2, 1), (-1, -2), (1, -2), (-1, 2), (1, 2),
                   (-2, 0), (2, 0), (0, -2), (0, 2)):
        screen.paste(0, (x + dx, y + dy), part)
    screen.paste(255, (x, y), part)


def big_word(screen, atlas, text, y):
    widths = [gen.WIDTH[c] for c in text]
    n = len(text)
    gap = 1
    if sum(widths) + gap * (n - 1) > 142:
        gap = -((sum(widths) - 142 + n - 2) // (n - 1))
    x = (144 - sum(widths) - gap * (n - 1)) // 2
    for i, c in enumerate(text):
        stamp(screen, atlas, gen.BOXES[c], x, y + (2 if i % 2 else 0))
        x += widths[i] + gap


def face(style, hour, minute, atlas=None):
    atlas = atlas or gen.atlas(style).convert('L')
    s = Image.new('L', (144, 168), 0)
    big_word(s, atlas, NAMES[hour % 12], 17)
    big_word(s, atlas, NAMES[(hour + 1) % 12], 87)
    stamp(s, atlas, gen.BOXES['tussen'], 24, -1)
    stamp(s, atlas, gen.BOXES['en'], 106, 78)
    d = ImageDraw.Draw(s)
    y, w = 157, 127
    d.line([8, y, 8 + w, y], fill=255)
    for q in range(5):
        x = 8 + w * q // 4
        k = 6 if q in (0, 4) else 3
        d.line([x, y - k, x, y + k], fill=255)
    px = 8 + w * minute // 60
    d.ellipse([px - 5, y - 5, px + 5, y + 5], fill=255)
    return s


def sheet(items, path, scale=2, columns=4):
    rows = (len(items) + columns - 1) // columns
    out = Image.new('L', (columns * (144 * scale + 8) + 8, rows * (168 * scale + 8) + 8), 190)
    for i, im in enumerate(items):
        out.paste(im.resize((144 * scale, 168 * scale), Image.NEAREST),
                  (8 + (i % columns) * (144 * scale + 8), 8 + (i // columns) * (168 * scale + 8)))
    out.save(path)
