"""Draws the face as src/c/main.c does, for previews and the screenshot."""
from PIL import Image, ImageDraw, ImageFilter

import gen

NAMES = ['TWAALF', 'ÉÉN', 'TWEE', 'DRIE', 'VIER', 'VIJF', 'ZES', 'ZEVEN', 'ACHT',
         'NEGEN', 'TIEN', 'ELF']


EDGE = ((-2, -1), (-2, 1), (2, -1), (2, 1), (-1, -2), (1, -2), (-1, 2), (1, 2),
        (-2, 0), (2, 0), (0, -2), (0, 2))


def stamp(screen, part, x, y):
    for dx, dy in EDGE:
        screen.paste(0, (x + dx, y + dy), part)
    screen.paste(255, (x, y), part)


def cut(atlas, box):
    x, y, w, h = box
    return atlas.crop((x, y, x + w, y + h))


def big_word(screen, atlas, boxes, text, y):
    widths = [gen.WIDTH[c] for c in text]
    n = len(text)
    gap = 1
    if n > 1 and sum(widths) + gap * (n - 1) > 142:
        gap = -((sum(widths) - 142 + n - 2) // (n - 1))
    x = (144 - sum(widths) - gap * (n - 1)) // 2
    for i, c in enumerate(text):
        stamp(screen, cut(atlas, boxes[c]), x, y + (2 if i % 2 else 0))
        x += widths[i] + gap


def fill_word(atlas, boxes, text):
    """The same as src/c/fill.c: the word stretched to 144 x 80."""
    height, gap = 80, 3
    parts = []
    for c in text[:8]:
        part = cut(atlas, boxes[c]).point(lambda v: 255 if v > 127 else 0)
        parts.append(part.crop(part.getbbox()) if part.getbbox() else part)
    weights = [max(p.width, 12) for p in parts]
    room = 144 - gap * (len(parts) - 1)
    out = Image.new('L', (144, height), 0)
    before = 0
    for i, part in enumerate(parts):
        start = room * before // sum(weights) + gap * i
        before += weights[i]
        width = room * before // sum(weights) + gap * i - start
        for y in range(height):
            for x in range(width):
                if part.getpixel((x * part.width // width, y * part.height // height)):
                    out.putpixel((start + x, y), 255)
    return out


def face(style, hour, minute):
    _, index, scene, inverted = gen.STYLES[style]
    layout = gen.ATLASES[index][3]
    boxes = gen.LAYOUTS[layout][0]
    atlas = gen.atlas(index).convert('L')
    s = Image.new('L', (144, 168), 0)
    first = NAMES[hour % 12]
    filled = style >= gen.FILLED
    if filled:
        y1, y2, middle = 0, 83, 71
    elif layout:
        y1, y2, middle = (12 if first[0] == 'É' else -4), 82, 72
    else:
        y1, y2, middle = 17, 87, 78
    for text, y in ((first, y1), (NAMES[(hour + 1) % 12], y2)):
        if filled:
            s.paste(255, (0, y), fill_word(atlas, boxes, text))
        else:
            big_word(s, atlas, boxes, text, y)
    if scene:
        stamp(s, getattr(gen.decor, scene)(), 0, 0)
    stamp(s, cut(atlas, boxes['tussen']), 24, -1)
    stamp(s, cut(atlas, boxes['en']), 106, middle)
    d = ImageDraw.Draw(s)
    y, w, half, end, dot = (165, 127, 2, 2, 2) if layout or filled else (157, 127, 3, 6, 5)
    d.line([8, y, 8 + w, y], fill=255)
    for q in range(5):
        x = 8 + w * q // 4
        k = end if q in (0, 4) else half
        d.line([x, y - k, x, y + k], fill=255)
    px = 8 + w * minute // 60
    d.ellipse([px - dot, y - dot, px + dot, y + dot], fill=255)
    return s.point(lambda v: 255 - v) if inverted else s


def sheet(items, path, scale=2, columns=4):
    rows = (len(items) + columns - 1) // columns
    out = Image.new('L', (columns * (144 * scale + 8) + 8, rows * (168 * scale + 8) + 8), 190)
    for i, im in enumerate(items):
        out.paste(im.resize((144 * scale, 168 * scale), Image.NEAREST),
                  (8 + (i % columns) * (144 * scale + 8), 8 + (i // columns) * (168 * scale + 8)))
    out.save(path)
