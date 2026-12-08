"""Draws the face as src/c/main.c does, for previews and the screenshot."""
import ctypes
import os
import subprocess
import tempfile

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


_lib = None


def library():
    """src/c/fill.c itself, so previews show what the watch draws."""
    global _lib
    if not _lib:
        path = os.path.join(tempfile.mkdtemp(), 'fill.so')
        subprocess.run(['gcc', '-O2', '-shared', '-fPIC', '-Wall', '-Werror', '-o', path,
                        'src/c/fill.c'], check=True)
        _lib = ctypes.CDLL(path)
        _lib.fill_word.argtypes = [
            ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    return _lib


def fill_word(atlas, boxes, text, grid, effect, level):
    cells = (ctypes.c_int16 * (4 * len(text)))(*[v for c in text for v in boxes[c]])
    out = ctypes.create_string_buffer(20 * 80)
    bits = None if grid else b''.join(gen.rows(atlas.convert('1', dither=Image.Dither.NONE)))
    library().fill_word(bits, 20, cells, bytes(gen.CHARS.index(c) for c in text), len(text),
                        gen.EFFECTS.index(effect), level, out, 20)
    return Image.frombytes('1', (160, 80), out.raw, 'raw', '1;R').crop((0, 0, 144, 80)).convert('L')


def label(screen, word, cx, cy):
    """A word in a box with a border and a drop shadow, centred on (cx, cy)."""
    word = word.point(lambda v: 255 if v > 127 else 0)
    word = word.crop(word.getbbox())
    w, h = word.size
    x = max(3, min(144 - w - 5, cx - w // 2))
    y = max(3, min(168 - h - 5, cy - h // 2))
    d = ImageDraw.Draw(screen)
    d.rounded_rectangle([x - 2, y - 2, x + w + 4, y + h + 4], 5, fill=0)       # shadow
    d.rounded_rectangle([x - 3, y - 3, x + w + 2, y + h + 2], 5, fill=255, outline=0)
    d.rounded_rectangle([x - 1, y - 1, x + w, y + h], 3, fill=0)
    screen.paste(255, (x, y), word)


def face(style, hour, minute):
    name, index, scene, inverted = gen.STYLES[style]
    layout = gen.ATLASES[index][3]
    boxes = gen.LAYOUTS[layout][0]
    atlas = gen.atlas(index).convert('L')
    s = Image.new('L', (144, 168), 0)
    first = NAMES[hour % 12]
    filled = name in gen.FILLS
    if filled:
        y1, y2, middle = 0, 83, 71
    elif layout:
        y1, y2, middle = (12 if first[0] == 'É' else -4), 82, 72
    else:
        y1, y2, middle = 17, 87, 78
    for text, y in ((first, y1), (NAMES[(hour + 1) % 12], y2)):
        if filled:
            level = 163 - minute * 163 // 60 - y
            s.paste(255, (0, y), fill_word(atlas, boxes, text, *gen.FILLS[name], level))
        else:
            big_word(s, atlas, boxes, text, y)
    if scene:
        stamp(s, getattr(gen.decor, scene)(), 0, 0)
    label(s, cut(atlas, boxes['tussen']), 62, 0)
    label(s, cut(atlas, boxes['en']), 123, middle + 12)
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
