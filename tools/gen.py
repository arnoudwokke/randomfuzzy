"""Draws the styles of Random Fuzzy: one 1-bit atlas per style, and src/c/atlas.h.

All styles share one atlas layout. Run from the project root: python3 tools/gen.py
Needs Pillow and the OFL fonts below. The results are committed.
"""
import base64
import io
import json
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import decor

G = '/usr/share/fonts/truetype/google-fonts/ofl/'
FAT = G + 'archivoblack/ArchivoBlack-Regular.ttf'
TALL = G + 'anton/Anton-Regular.ttf'
COMIC = G + 'comicrelief/ComicRelief-Bold.ttf'
SERIF = G + 'crimsontext/CrimsonText-SemiBoldItalic.ttf'
SERIF_UP = G + 'crimsontext/CrimsonText-Bold.ttf'
SANS = G + 'dmsans/DMSans[opsz,wght].ttf'
MONO = G + 'anonymouspro/AnonymousPro-Bold.ttf'

S = 6                       # supersampling
TOP = 10                    # rows above the capitals, for accents
HEIGHTS = [62, 78]          # glyph cell height of the layouts: normal, huge
H = HEIGHTS[0]              # that of the style being drawn
CHARS = 'ACDEÉFGHIJLNRSTVWZPY1234567'
WIDTH = {c: 28 for c in CHARS}
WIDTH.update({'I': 13, 'J': 23, 'W': 36, '1': 19, 'L': 25, 'F': 25, 'E': 26, 'É': 26,
              'T': 27, 'A': 30, 'V': 29, 'N': 29})
WORDS = ['tussen', 'en', 'nog', 'minuten naar', 'minuut naar']
WORD_BOX = {'tussen': (86, 24), 'en': (34, 22), 'nog': (46, 24),
            'minuten naar': (126, 20), 'minuut naar': (118, 20)}


# ---------------------------------------------------------------- skeletons ---
def arc(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# Strokes in a unit box, y downwards; angles clockwise from the right.
SKEL = {
    'A': [[(0, 1), (.5, 0), (1, 1)], [(.2, .65), (.8, .65)]],
    'C': [arc(.55, .5, .55, .5, 315, 45)],
    'D': [[(0, 0), (0, 1)], [(0, 0), (.4, 0)] + arc(.4, .5, .6, .5, 270, 450) + [(0, 1)]],
    'E': [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, .5), (.75, .5)]],
    'F': [[(1, 0), (0, 0), (0, 1)], [(0, .5), (.75, .5)]],
    'G': [arc(.55, .5, .55, .5, 320, 20) + [(1, .55), (.58, .55)]],
    'H': [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]],
    'I': [[(.5, 0), (.5, 1)]],
    'J': [[(.9, 0), (.9, .68)] + arc(.45, .68, .45, .32, 0, 170)],
    'L': [[(0, 0), (0, 1), (1, 1)]],
    'N': [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    'P': [[(0, 1), (0, 0), (.55, 0)] + arc(.55, .28, .45, .28, 270, 450) + [(0, .56)]],
    'R': [[(0, 1), (0, 0), (.55, 0)] + arc(.55, .27, .45, .27, 270, 450) + [(0, .54)],
          [(.45, .54), (1, 1)]],
    'S': [arc(.5, .25, .5, .25, 340, 90) + arc(.5, .75, .5, .25, 270, 520)],
    'T': [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    'V': [[(0, 0), (.5, 1), (1, 0)]],
    'W': [[(0, 0), (.25, 1), (.5, .3), (.75, 1), (1, 0)]],
    'Y': [[(0, 0), (.5, .5), (1, 0)], [(.5, .5), (.5, 1)]],
    'Z': [[(0, 0), (1, 0), (0, 1), (1, 1)]],
    '1': [[(.05, .25), (.65, 0), (.65, 1)]],
    '2': [arc(.5, .28, .5, .28, 180, 395) + [(0, 1), (1, 1)]],
    '3': [arc(.45, .25, .5, .25, 200, 450), arc(.45, .75, .55, .25, 270, 520)],
    '4': [[(.75, 1), (.75, 0), (0, .68), (1, .68)]],
    '5': [[(.95, 0), (.1, 0), (.05, .46)] + arc(.46, .68, .54, .32, 220, 520)],
    '6': [[(.85, .02), (.35, .2), (.05, .55), (.02, .7)], arc(.5, .7, .48, .3, 0, 360)],
    '7': [[(0, 0), (1, 0), (.35, 1)]],
}


def blank(w, h=None):
    h = h or H
    return Image.new('L', (w * S, h * S), 0)


def skeleton(ch, w, pen=7, bottom=None, slant=0.0, jitter=0.0, chisel=None, rng=None,
             extend=False):
    """The letter drawn with a pen along my own strokes."""
    bottom = bottom or H - 1
    im = blank(w)
    d = ImageDraw.Draw(im)
    base = 'E' if ch == 'É' else ch
    if ch == 'W':       # four strokes close together: a thinner pen
        pen *= .7
    m = pen / 2 + .5
    x0, x1 = m, w - 1 - m
    y0, y1 = TOP + m, bottom - m
    lean = slant * (x1 - x0)
    rng = rng or random.Random(ord(ch))

    def point(p):
        x = x0 + p[0] * (x1 - x0 - lean) + lean * (1 - p[1])
        y = y0 + p[1] * (y1 - y0)
        return ((x + rng.uniform(-jitter, jitter)) * S, (y + rng.uniform(-jitter, jitter)) * S)

    strokes = [[point(p) for p in s] for s in SKEL[base]]
    for s in strokes:
        if chisel:      # a flat marker tip held at an angle
            dx = math.cos(math.radians(-45)) * chisel * S / 2
            dy = math.sin(math.radians(-45)) * chisel * S / 2
            for (ax, ay), (bx, by) in zip(s, s[1:]):
                d.polygon([(ax - dx, ay - dy), (ax + dx, ay + dy),
                           (bx + dx, by + dy), (bx - dx, by - dy)], fill=255)
                d.line([ax, ay, bx, by], fill=255, width=int(2.5 * S))
        else:
            d.line(s, fill=255, width=int(pen * S), joint='curve')
            for x, y in s:
                r = pen * S / 2
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    if extend:          # wildstyle: arrow heads on the ends of the first stroke
        s = strokes[0]
        for (ax, ay), (bx, by) in ((s[1], s[0]), (s[-2], s[-1])):
            a = math.atan2(by - ay, bx - ax)
            tip = (bx + math.cos(a) * 6 * S, by + math.sin(a) * 6 * S)
            side = [(bx + math.cos(a + t) * 6 * S, by + math.sin(a + t) * 6 * S)
                    for t in (math.pi / 2, -math.pi / 2)]
            d.polygon([tip] + side, fill=255)
    if ch == 'É':
        d.line([((w * .4) * S, (TOP - 2.5) * S), ((w * .68) * S, 1.5 * S)], fill=255,
               width=int(min(pen, 5) * S))
    return im


def font_glyph(ch, w, path, bottom=None, shear=0.0):
    """The letter from a font, stretched to fill its cell."""
    bottom = bottom or H - 1
    base = 'E' if ch == 'É' else ch
    f = ImageFont.truetype(path, 200)
    box = f.getbbox(base)
    g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(g).text((-box[0], -box[1]), base, font=f, fill=255)
    gw = w - 2
    if base in 'I1':
        gw = w - 3
    g = g.resize((gw * S, (bottom - TOP) * S), Image.LANCZOS)
    im = blank(w)
    im.paste(g, (S, TOP * S))
    if shear:
        im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * im.height / 2, 0, 1, 0),
                          resample=Image.BICUBIC)
    if ch == 'É':
        ImageDraw.Draw(im).polygon([(w * .35 * S, (TOP - 2) * S), (w * .55 * S, 1 * S),
                                    (w * .82 * S, 1 * S), (w * .55 * S, (TOP - 2) * S)], fill=255)
    return im


# ------------------------------------------------------------------ effects ---
def small(im):
    """Down to the watch's pixels, black or white."""
    return im.resize((im.width // S, im.height // S), Image.BOX).point(
        lambda v: 255 if v > 118 else 0)


def erode(m, n):
    for _ in range(n):
        m = m.filter(ImageFilter.MinFilter(3))
    return m


def dilate(m, n):
    for _ in range(n):
        m = m.filter(ImageFilter.MaxFilter(3))
    return m


def shift(m, dx, dy):
    out = Image.new('L', m.size, 0)
    out.paste(m, (dx, dy))
    return out


def minus(a, b):
    return ImageChops.subtract(a, b)


def plus(a, b):
    return ImageChops.lighter(a, b)


def times(a, b):
    return ImageChops.darker(a, b)


def pattern(size, fn):
    out = Image.new('L', size, 0)
    out.putdata([255 if fn(x, y) else 0 for y in range(size[1]) for x in range(size[0])])
    return out


def outline(m, n=2):
    return minus(m, erode(m, n))


def extrude(m, dx, dy, steps):
    """A white face, a black gap and a hatched side: 3D block letters."""
    face = shift(m, 0, 0)
    side = Image.new('L', m.size, 0)
    for i in range(1, steps + 1):
        side = plus(side, shift(m, dx * i, dy * i))
    side = minus(side, dilate(face, 1))
    side = times(side, pattern(m.size, lambda x, y: (x + y) % 2 == 0))
    return plus(face, side)


def drips(m, rng, n=3, length=11):
    d = ImageDraw.Draw(m)
    w, h = m.size
    px = m.load()
    cols = []
    for x in range(2, w - 2):
        ys = [y for y in range(h) if px[x, y]]
        if ys and ys[-1] > h * .5:
            cols.append((x, ys[-1]))
    rng.shuffle(cols)
    used = []
    for x, y in cols:
        if len(used) == n or any(abs(x - u) < 6 for u in used):
            continue
        used.append(x)
        end = min(h - 3, y + rng.randint(5, length))
        d.line([x, y - 1, x, end], fill=255, width=2)
        d.ellipse([x - 1, end - 1, x + 2, end + 2], fill=255)
    return m


def speckle(m, rng, density=.16, reach=3):
    near = minus(dilate(m, reach), m)
    dots = Image.new('L', m.size, 0)
    dots.putdata([255 if rng.random() < density else 0 for _ in range(m.width * m.height)])
    return plus(m, times(near, dots))


# ------------------------------------------------------------------- styles ---
# Each takes (character, cell width, random) and returns a 1-bit cell.
def s_tag(c, w, r):
    return small(skeleton(c, w, 5, slant=.28, jitter=.8, chisel=9, rng=r))


def s_throwup(c, w, r):
    m = small(skeleton(c, w, 11))
    white = minus(m, minus(erode(m, 2), erode(m, 3)))
    shine = times(erode(m, 4), shift(minus(m, shift(m, 3, 3)), 3, 3))
    return minus(white, shine)


def s_drip(c, w, r):
    return drips(small(skeleton(c, w, 8, bottom=H - 11, jitter=.5, rng=r)), r)


def s_spray(c, w, r):
    m = small(skeleton(c, w - 0, 6, jitter=.6, rng=r))
    return speckle(m, r, .28, 3)


def s_wild(c, w, r):
    m = small(skeleton(c, w, 7, slant=.22, extend=True))
    return plus(outline(m, 2), shift(minus(m, erode(m, 1)), 2, 2))


def s_neon(c, w, r):
    m = small(skeleton(c, w, 10))
    return plus(outline(m, 1), small(skeleton(c, w, 2.2, bottom=H - 5)) if False else
                minus(erode(m, 3), erode(m, 4)))


def s_chalk(c, w, r):
    m = small(skeleton(c, w, 7, jitter=1.0, rng=r))
    holes = Image.new('L', m.size, 0)
    holes.putdata([255 if r.random() < .22 else 0 for _ in range(m.width * m.height)])
    return minus(m, times(holes, m))


def s_stitch(c, w, r):
    m = small(skeleton(c, w, 9))
    dash = pattern(m.size, lambda x, y: (x + y) % 7 < 4)
    return plus(times(outline(m, 1), dash), erode(m, 3))


def s_led(c, w, r):
    m = small(skeleton(c, w, 8))
    out = Image.new('L', m.size, 0)
    d = ImageDraw.Draw(out)
    px = m.load()
    for y in range(1, m.height - 2, 4):
        for x in range(1, m.width - 2, 4):
            if px[x + 1, y + 1]:
                d.rectangle([x, y, x + 2, y + 2], fill=255)
    return out


def s_blocks(c, w, r):
    m = small(skeleton(c, w - 4, 7, bottom=H - 5, chisel=None))
    cell = Image.new('L', (w, H), 0)
    cell.paste(m, (0, 0))
    return extrude(cell, 1, 1, 5)


def s_3d(c, w, r):
    m = small(font_glyph(c, w - 5, FAT, bottom=H - 6))
    cell = Image.new('L', (w, H), 0)
    cell.paste(m, (5, 0))
    return extrude(cell, -1, 1, 5)


def s_shadow(c, w, r):
    m = small(font_glyph(c, w - 3, FAT, bottom=H - 4))
    cell = Image.new('L', (w, H), 0)
    cell.paste(m, (0, 0))
    shadow = minus(shift(cell, 3, 3), dilate(cell, 1))
    return plus(outline(cell, 2), shadow)


def s_stencil(c, w, r):
    m = small(font_glyph(c, w, TALL))
    d = ImageDraw.Draw(m)
    for y in (TOP + 15, TOP + 35):
        d.line([0, y, w, y - 3], fill=0, width=3)
    return m


def s_stripes(c, w, r):
    m = small(font_glyph(c, w, FAT))
    lines = pattern(m.size, lambda x, y: y % 5 < 3)
    return plus(outline(m, 1), times(m, lines))


def s_halftone(c, w, r):
    m = small(font_glyph(c, w, FAT))
    fade = pattern(m.size, lambda x, y: y < 28 or ((x + y) % 2 == 0 and y < 45)
                   or (x % 3 == 0 and y % 3 == 0))
    return plus(outline(m, 1), times(m, fade))


def s_splat(c, w, r):
    m = small(font_glyph(c, w - 2, COMIC))
    cell = Image.new('L', (w, H), 0)
    cell.paste(m, (1, 0))
    d = ImageDraw.Draw(cell)
    for _ in range(7):
        x, y, s = r.randrange(w), r.randrange(TOP, H), r.choice([1, 1, 2, 3])
        d.ellipse([x - s, y - s, x + s, y + s], fill=255)
    return cell


def s_pixel(c, w, r):
    m = small(font_glyph(c, w, FAT))
    low = m.resize((max(1, w // 4), H // 4), Image.BOX).point(lambda v: 255 if v > 110 else 0)
    big = low.resize((low.width * 4, low.height * 4), Image.NEAREST)
    cell = Image.new('L', (w, H), 0)
    cell.paste(big, (0, 0))
    return times(cell, pattern(cell.size, lambda x, y: x % 4 != 3 and y % 4 != 3))


def s_brick(c, w, r):
    m = small(font_glyph(c, w, FAT))
    mortar = pattern(m.size, lambda x, y: y % 7 == 0 or (x + (y // 7) % 2 * 5) % 10 == 0)
    return plus(outline(m, 1), minus(m, mortar))


def s_checker(c, w, r):
    m = small(font_glyph(c, w, FAT))
    squares = pattern(m.size, lambda x, y: (x // 5 + y // 5) % 2 == 0)
    return plus(outline(m, 2), times(m, squares))


def s_wave(c, w, r):
    m = font_glyph(c, w - 4, FAT)
    out = blank(w)
    for y in range(m.height):
        out.paste(m.crop((0, y, m.width, y + 1)),
                  (int((2 + 1.4 * math.sin(y / S / 6.5)) * S), y))
    return small(out)


def s_split(c, w, r):
    m = small(font_glyph(c, w, FAT))
    cut = [(0, 0), (w, 0), (w, 26)]
    cut += [(x, 38 if (x // 5) % 2 else 30) for x in range(w, -1, -5)]
    upper = Image.new('L', m.size, 0)
    ImageDraw.Draw(upper).polygon(cut, fill=255)
    return plus(times(m, upper), outline(m, 2))


def s_sticker(c, w, r):
    letter = small(font_glyph(c, w - 4, COMIC, bottom=H - 4))
    cell = Image.new('L', (w, H), 0)
    d = ImageDraw.Draw(cell)
    d.rounded_rectangle([0, TOP - 2, w - 1, H - 1], radius=7, fill=255)
    if c == 'É':
        d.rectangle([w // 4, 0, w - 4, TOP], fill=255)
    cell.paste(0, (2, 1), letter)
    return cell


def s_speed(c, w, r):
    room = min(8, w // 4)      # less trail for a narrow letter
    m = small(font_glyph(c, w - room, TALL, shear=.22))
    cell = Image.new('L', (w, H), 0)
    cell.paste(m, (room, 0))
    trail = Image.new('L', (w, H), 0)
    for i in range(2, room + 1):
        trail = plus(trail, shift(cell, -i, 0))
    trail = times(minus(trail, dilate(cell, 1)), pattern(cell.size, lambda x, y: y % 4 == 0))
    return plus(cell, trail)


def s_melt(c, w, r):
    soft = font_glyph(c, w, COMIC, bottom=H - 11).filter(ImageFilter.GaussianBlur(S * 1.6))
    m = small(soft.point(lambda v: 255 if v > 80 else 0))
    return drips(m, r, 4, 12)


# ------------------------------------------------------------- newer styles ---
def plain(c, w, path, pad=2, bottom=None, shear=0.0):
    """A font letter centred in its cell with `pad` empty columns."""
    cell = Image.new('L', (w, H), 0)
    inner = max(4, w - 2 * pad)
    m = small(font_glyph(c, inner, path, bottom=bottom, shear=shear))
    cell.paste(m, ((w - inner) // 2, 0))
    return cell


def s_business(c, w, r):
    cell = plain(c, w, SERIF_UP, pad=1, bottom=H - 8)
    ImageDraw.Draw(cell).line([1, H - 4, w - 2, H - 4], fill=255)
    return cell


def s_sleek(c, w, r):
    return small(skeleton(c, w, 2.6))


def s_playful(c, w, r):
    bottom = H - 1 - r.choice([0, 6, 10])
    cell = plain(c, w, COMIC, bottom=bottom)
    d = ImageDraw.Draw(cell)
    if bottom < H - 5:
        d.ellipse([w // 2 - 3, H - 5, w // 2 + 2, H - 1], fill=255)
    return cell


def s_bubbly(c, w, r):
    soft = font_glyph(c, w, FAT).filter(ImageFilter.GaussianBlur(S * 2.0))
    m = small(soft.point(lambda v: 255 if v > 78 else 0))
    shine = Image.new('L', m.size, 0)
    d = ImageDraw.Draw(shine)
    for y in range(TOP + 4, H - 6, 17):
        d.ellipse([w * .22, y, w * .22 + 4, y + 5], fill=255)
    return minus(m, times(shine, erode(m, 2)))


def s_paper(c, w, r):
    cell = plain(c, w, SERIF_UP, pad=1, bottom=H - 9)
    d = ImageDraw.Draw(cell)
    d.rectangle([0, H - 6, w - 1, H - 4], fill=255)
    d.line([0, H - 2, w - 1, H - 2], fill=255)
    return cell


def s_typewriter(c, w, r):
    cell = plain(c, w, MONO, pad=1, bottom=H - 2)
    holes = Image.new('L', cell.size, 0)
    holes.putdata([255 if r.random() < .09 else 0 for _ in range(w * H)])
    return minus(cell, holes)


def s_disco(c, w, r):
    m = plain(c, w, FAT, pad=1)
    glitter = pattern(m.size, lambda x, y: (x + y) % 8 < 5 and (x - y) % 8 < 6)
    cell = plus(outline(m, 1), times(m, glitter))
    d = ImageDraw.Draw(cell)
    for _ in range(3):
        x, y = r.randrange(3, w - 3), r.randrange(TOP, H - 3)
        d.line([x - 3, y, x + 3, y], fill=255)
        d.line([x, y - 3, x, y + 3], fill=255)
    return cell


def s_snow(c, w, r):
    m = small(skeleton(c, w, 8, bottom=H - 2))
    cap = minus(m, shift(m, 0, 4))      # the top edges: snow lies there
    body = outline(m, 2)
    cell = plus(body, dilate(cap, 1))
    d = ImageDraw.Draw(cell)
    for _ in range(5):
        x, y = r.randrange(1, w - 1), r.randrange(TOP, H - 1)
        d.point((x, y), fill=255)
    return cell


def s_inline(c, w, r):
    m = plain(c, w, FAT, pad=1)
    return minus(m, minus(erode(m, 2), erode(m, 3)))


def s_stars(c, w, r):
    m = small(skeleton(c, w, 8))
    cell = Image.new('L', m.size, 0)
    d = ImageDraw.Draw(cell)
    px = m.load()
    for row, y in enumerate(range(TOP + 2, H - 1, 5)):
        for x in range(2 + (row % 2) * 2, w - 2, 5):
            if px[x, y]:
                d.line([x - 2, y, x + 2, y], fill=255)
                d.line([x, y - 2, x, y + 2], fill=255)
                d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=255)
    return cell


def s_calligraphy(c, w, r):
    return small(skeleton(c, w, 3, chisel=8))


def s_robot(c, w, r):
    m = small(skeleton(c, w, 7))
    grid = pattern(m.size, lambda x, y: x % 6 < 5 and y % 6 < 5)
    low = m.resize((max(1, w // 3), H // 3), Image.BOX).point(lambda v: 255 if v > 90 else 0)
    big = low.resize((low.width * 3, low.height * 3), Image.NEAREST)
    cell = Image.new('L', (w, H), 0)
    cell.paste(big, (0, 0))
    return times(cell, grid)


def s_bones(c, w, r):
    m = small(skeleton(c, w, 5, bottom=H - 2))
    big = small(skeleton(c, w, 5, bottom=H - 2))
    d = ImageDraw.Draw(big)
    base = 'E' if c == 'É' else c
    for stroke in SKEL[base]:           # knobs on the ends of every stroke
        for px_, py_ in (stroke[0], stroke[-1]):
            x = 3 + px_ * (w - 7)
            y = TOP + 3 + py_ * (H - 2 - TOP - 6)
            for dx in (-2, 2):
                d.ellipse([x + dx - 2, y - 2, x + dx + 2, y + 2], fill=255)
    joint = pattern(m.size, lambda x, y: y % 13 < 12)
    return times(big, joint)


def s_candy(c, w, r):
    m = small(skeleton(c, w, 10))
    stripe = pattern(m.size, lambda x, y: (x + y) % 9 < 4)
    return plus(outline(m, 1), times(m, stripe))


def s_cat(c, w, r):
    soft = font_glyph(c, w, COMIC).filter(ImageFilter.GaussianBlur(S * .8))
    cell = small(soft.point(lambda v: 255 if v > 100 else 0))
    d = ImageDraw.Draw(cell)
    for a, tip, b in ((1, 2, w * .42), (w - 2, w - 3, w * .58)):    # ears
        d.polygon([(a, TOP + 6), (tip, 1), (b, TOP + 3)], fill=255)
        d.line([(a + (2 if a < w / 2 else -2), TOP - 1), (tip, 5)], fill=0)
    return cell


def s_marker(c, w, r):
    return small(skeleton(c, w, 12, jitter=.5, rng=r))


def s_giant(c, w, r):
    return small(font_glyph(c, w, FAT))


def s_tower(c, w, r):
    m = small(font_glyph(c, w, TALL))
    return minus(m, minus(erode(m, 2), erode(m, 3)))


# The letter sets ("atlases"): drawing, tilt, font of the small words, layout
ATLASES = [
    (s_tag, 3, COMIC, 0), (s_business, 0, SERIF_UP, 0), (s_playful, 7, COMIC, 0),
    (s_sleek, 0, SANS, 0), (s_bubbly, -3, COMIC, 0), (s_3d, 0, FAT, 0),
    (s_throwup, -4, COMIC, 0), (s_stripes, 0, TALL, 0), (s_drip, 2, COMIC, 0),
    (s_sticker, 5, SERIF, 0), (s_wild, -3, SERIF, 0), (s_brick, 0, FAT, 0),
    (s_spray, 0, COMIC, 0), (s_split, 3, TALL, 0), (s_neon, 0, COMIC, 0),
    (s_pixel, 0, MONO, 0), (s_blocks, -2, FAT, 0), (s_melt, 3, COMIC, 0),
    (s_stencil, 0, TALL, 0), (s_chalk, 2, SERIF, 0), (s_checker, -3, FAT, 0),
    (s_led, 0, MONO, 0), (s_speed, 0, SERIF, 0), (s_shadow, 2, SERIF, 0),
    (s_wave, 0, COMIC, 0), (s_stitch, -2, SERIF, 0), (s_halftone, 3, FAT, 0),
    (s_splat, 5, COMIC, 0), (s_paper, 0, SERIF_UP, 0), (s_typewriter, 0, MONO, 0),
    (s_disco, 4, FAT, 0), (s_snow, 0, SANS, 0), (s_inline, 0, FAT, 0),
    (s_stars, 0, SERIF, 0), (s_calligraphy, 0, SERIF, 0), (s_robot, 0, MONO, 0),
    (s_bones, 3, COMIC, 0), (s_candy, 0, COMIC, 0), (s_cat, 4, COMIC, 0),
    (s_giant, 0, FAT, 1), (s_tower, 0, TALL, 1), (s_bubbly, -4, COMIC, 1),
    (s_marker, 5, COMIC, 1),
]

# What can be chosen: name, atlas, scene (decor.py) or None, black on white.
# New ones go at the end, so a saved choice keeps its meaning.
FIRST = ['Graffiti', 'Zakelijk', 'Speels', 'Strak', 'Bubbly', 'Blok 3D', 'Throw-up',
         'Matroos', 'Druipverf', 'Sticker', 'Wildstyle', 'Baksteen', 'Spuitbus', 'Zigzag',
         'Neon', 'Pixel', 'Skyline', 'Gesmolten', 'Stencil', 'Krijtbord', 'Finishvlag',
         'Stationsbord', 'Haast', 'Retro', 'Golfslag', 'Naaiwerk', 'Stripboek',
         'Verfspetters', 'Krant', 'Typemachine', 'Disco', 'Winter', 'Dubbel',
         'Sterrenhemel', 'Kalligrafie', 'Robot']
STYLES = [(name, i, None, False) for i, name in enumerate(FIRST)]
STYLES += [
    ('Halloween', 36, 'halloween', False), ('Kerst', 37, 'christmas', False),
    ('Moeras', 24, 'swamp', False), ('Poes', 38, 'whiskers', False),
    ('Sinterklaas', 4, 'saint', False), ('Ruimte', 14, 'space', False),
    ('Liefde', 2, 'love', False), ('Zomer', 7, 'summer', False),
    ('Oceaan', 6, 'ocean', False), ('Feestje', 30, 'party', False),
    ('Koffiepauze', 29, 'coffee', False), ('Onweer', 13, 'thunder', False),
    ('Reus', 39, None, False), ('Toren', 40, None, False),
    ('Mega bubbel', 41, None, False), ('Dikke stift', 42, None, False),
]
# Edge to edge: the letters are stretched on the watch (src/c/fill.c)
FILLED = len(STYLES)
EFFECTS = ['SOLID', 'SHADOW', 'INLINE', 'OUTLINE', 'DOTS', 'SQUARES', 'HOURGLASS',
           'STREET', 'SWIRL', 'WOBBLE']
FILLS = {}      # name: (letters from grid.h instead of the atlas, effect)
for name, index, grid, effect in [
        ('Vol', 39, False, 'SOLID'), ('Vol bubbel', 41, False, 'SOLID'),
        ('Vol stift', 42, False, 'SOLID'), ('Vol toren', 40, False, 'SOLID'),
        ('Vol graffiti', 0, False, 'SOLID'), ('Vol baksteen', 11, False, 'SOLID'),
        ('Vol blokken', 16, False, 'SOLID'),
        ('Zandloper', 39, False, 'HOURGLASS'), ('Slagschaduw', 39, False, 'SHADOW'),
        ('Racestreep', 39, False, 'INLINE'), ('Straatmix', 39, False, 'STREET'),
        ('Groovy', 39, False, 'SWIRL'), ('Spijker', 3, False, 'SOLID'),
        ('Spookschrift', 34, False, 'WOBBLE'), ('8-bit', 15, True, 'SOLID'),
        ('Retro schaduw', 15, True, 'SHADOW'), ('Lijnblok', 15, True, 'OUTLINE'),
        ('Stippen', 15, True, 'DOTS'), ('Ruitjes', 15, True, 'SQUARES')]:
    STYLES.append((name, index, None, False))
    FILLS[name] = (grid, effect)

# Letters of 5 pixels wide (narrower for I), for the styles built on a grid
GRID = {
    'A': '00100 01110 11011 11011 11111 11011 11011', 'C': '01111 11000 11000 11000 11000 11000 01111',
    'D': '11100 11110 11011 11011 11011 11110 11100', 'E': '11111 11000 11000 11110 11000 11000 11111',
    'É': '00110 01100 00000 11111 11000 11000 11110 11000 11000 11111',
    'F': '11111 11000 11000 11110 11000 11000 11000', 'G': '01111 11000 11000 11011 11011 11011 01111',
    'H': '11011 11011 11011 11111 11011 11011 11011', 'I': '111 010 010 010 010 010 111',
    'J': '00111 00011 00011 00011 00011 11011 01110', 'L': '11000 11000 11000 11000 11000 11000 11111',
    'N': '10001 11001 11101 11111 10111 10011 10001', 'R': '11110 11011 11011 11110 11100 11110 11011',
    'S': '01111 11000 11000 01110 00011 00011 11110', 'T': '11111 01110 01110 01110 01110 01110 01110',
    'V': '11011 11011 11011 11011 11011 01110 00100', 'W': '10001 10001 10001 10101 10101 11111 01010',
    'Z': '11111 00011 00110 01100 11000 11000 11111', 'P': '11110 11011 11011 11110 11000 11000 11000',
    'Y': '11011 11011 11011 01110 00100 00100 00100', '1': '0110 1110 0110 0110 0110 0110 1111',
    '2': '01110 11011 00011 00110 01100 11000 11111', '3': '11110 00011 00011 01110 00011 00011 11110',
    '4': '00011 00111 01111 11011 11111 00011 00011', '5': '11111 11000 11110 00011 00011 11011 01110',
    '6': '01110 11000 11000 11110 11011 11011 01110', '7': '11111 00011 00110 01100 01100 01100 01100',
}


def write_grid():
    rows = [GRID[c].split() for c in CHARS]
    open('src/c/grid.h', 'w').write('\n'.join(
        ['// Generated by tools/gen.py: letters on a grid, in the order of GLYPH_CHARS',
         '#pragma once', '#include <stdint.h>', '',
         'static const uint8_t GRID_WIDTHS[] = {%s};' % ', '.join(str(len(r[0])) for r in rows),
         'static const uint8_t GRID_HEIGHTS[] = {%s};' % ', '.join(str(len(r)) for r in rows),
         'static const uint8_t GRID_LETTERS[][10] = {']
        + ['  {%s},' % ', '.join(str(int(bits, 2)) for bits in r) for r in rows] + ['};', '']))


def glyph(atlas_index, ch):
    fn, angle, _, _ = ATLASES[atlas_index]
    cell = fn(ch, WIDTH[ch], random.Random(atlas_index * 1000 + ord(ch)))
    tilt = angle * (1 if CHARS.index(ch) % 2 else -1)
    if tilt:
        cell = cell.rotate(tilt, resample=Image.BICUBIC, center=(cell.width / 2, H * .58))
        cell = cell.point(lambda v: 255 if v > 118 else 0)
    return cell


def word(style, text):
    w, h = WORD_BOX[text]
    f = ImageFont.truetype(ATLASES[style][2], 200)
    box = f.getbbox(text)
    g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(g).text((-box[0], -box[1]), text, font=f, fill=255)
    k = min((w - 2) / g.width, (h - 2) / g.height)
    g = g.resize((round(g.width * k), round(g.height * k)), Image.LANCZOS)
    cell = Image.new('L', (w, h), 0)
    cell.paste(g, ((w - g.width) // 2, (h - g.height) // 2))
    return cell.point(lambda v: 255 if v > 105 else 0)


# -------------------------------------------------------------------- atlas ---
def pack(height):
    """Boxes of all glyphs and words in an atlas 144 pixels wide."""
    boxes, lines = {}, []
    items = [(c, WIDTH[c], height) for c in CHARS] + [(t, *WORD_BOX[t]) for t in WORDS]
    for name, w, h in sorted(items, key=lambda i: (-i[2], -i[1])):
        for line in lines:      # first row of this height with room
            if line[1] == h and line[2] + w <= 144:
                break
        else:
            line = [lines[-1][0] + lines[-1][1] if lines else 0, h, 0]
            lines.append(line)
        boxes[name] = (line[2], line[0], w, h)
        line[2] += w
    return boxes, lines[-1][0] + lines[-1][1]


LAYOUTS = [pack(h) for h in HEIGHTS]


def atlas(index):
    global H
    layout = ATLASES[index][3]
    H = HEIGHTS[layout]
    boxes, height = LAYOUTS[layout]
    im = Image.new('L', (144, height), 0)
    for c in CHARS:
        im.paste(glyph(index, c), boxes[c][:2])
    for t in WORDS:
        im.paste(word(index, t), boxes[t][:2])
    H = HEIGHTS[0]
    return im.convert('1', dither=Image.Dither.NONE)


def rows(image):
    """The atlas as the watch keeps it: rows of 20 bytes, leftmost pixel lowest bit."""
    px = image.load()
    out = []
    for y in range(image.height):
        row = bytearray(20)
        for x in range(image.width):
            if px[x, y]:
                row[x // 8] |= 1 << (x % 8)
        out.append(row)
    return out


def pack_bytes(image):
    """Each row XOR the one above, then run lengths (src/c/unpack.c)."""
    previous, flat = bytes(20), bytearray()
    for row in rows(image):
        flat += bytes(a ^ b for a, b in zip(row, previous))
        previous = row
    out, i = bytearray(), 0

    def run_at(i):
        n = 1
        while i + n < len(flat) and n < 130 and flat[i + n] == flat[i]:
            n += 1
        return n

    while i < len(flat):
        n = run_at(i)
        if n >= 3:                      # 128..255: the next byte, 3..130 times
            out += bytes([128 + n - 3, flat[i]])
            i += n
        else:                           # 0..127: 1..128 bytes as they are
            j = i
            while j < len(flat) and j - i < 128 and run_at(j) < 3:
                j += 1
            out += bytes([j - i - 1]) + flat[i:j]
            i = j
    return bytes(out)


def main():
    write_grid()
    total = 0
    scenes = [scene.__name__ for scene in decor.SCENES]
    for kind, count, draw in (('a', len(ATLASES), atlas),
                              ('d', len(scenes), lambda i: decor.SCENES[i]().convert('1'))):
        for i in range(count):
            data = pack_bytes(draw(i))
            open(f'resources/styles/{kind}{i:02d}.bin', 'wb').write(data)
            total += len(data)

    out = ['// Generated by tools/gen.py', '#pragma once', '',
           f'#define STYLE_COUNT {len(STYLES)}', f'#define LAYOUT_COUNT {len(HEIGHTS)}',
           f'#define SCENE_HEIGHT 168', '',
           '// The characters, in the order of GLYPHS; e stands for É.',
           f'static const char GLYPH_CHARS[] = "{CHARS.replace("É", "e")}";', '',
           'typedef enum { ' + ', '.join(
               'WORD_' + t.upper().replace(' ', '_') for t in WORDS) + ' } Word;', '']
    for name, keys in (('GLYPHS', CHARS), ('WORDS', WORDS)):
        out.append(f'static const GRect {name}[LAYOUT_COUNT][{len(keys)}] = {{')
        for boxes, _ in LAYOUTS:
            out.append('  {')
            out += ['    {{%d, %d}, {%d, %d}},' % boxes[k] for k in keys]
            out.append('  },')
        out += ['};', '']
    out += ['static const int16_t ATLAS_HEIGHTS[LAYOUT_COUNT] = {'
            + ', '.join(str(h) for _, h in LAYOUTS) + '};', '',
            'typedef struct {', '  uint32_t atlas;', '  uint32_t scene;     // 0: none',
            '  uint8_t layout;', '  bool inverted;', '  bool filled;        // edge to edge',
            '  bool grid;          // filled with the letters of grid.h',
            '  uint8_t effect;     // a FillEffect',
            '} Style;', '',
            'static const Style STYLES[STYLE_COUNT] = {']
    for i, (name, index, scene, inverted) in enumerate(STYLES):
        res = f'RESOURCE_ID_SCENE_{scenes.index(scene):02d}' if scene else '0'
        out.append(f'  {{RESOURCE_ID_ATLAS_{index:02d}, {res}, {ATLASES[index][3]}, '
                   f'{"true" if inverted else "false"}, {"true" if name in FILLS else "false"}, '
                   f'{"true" if FILLS.get(name, (False, ""))[0] else "false"}, '
                   f'{EFFECTS.index(FILLS.get(name, (False, "SOLID"))[1])}}},   // {name}')
    out += ['};', '']
    open('src/c/atlas.h', 'w').write('\n'.join(out))

    import preview
    pictures = []
    for i in range(len(STYLES)):
        buffer = io.BytesIO()
        preview.face(i, 14, 24).convert('1').save(buffer, 'PNG', optimize=True)
        pictures.append(base64.b64encode(buffer.getvalue()).decode())
    names = ', '.join("'%s'" % n for n, *_ in STYLES)
    open('src/pkjs/styles.js', 'w').write(
        '// Generated by tools/gen.py\nvar NAMES = [' + names + '];\nvar PICTURES = [\n'
        + ''.join("  '%s',\n" % p for p in pictures)
        + '];\nmodule.exports = {names: NAMES, pictures: PICTURES};\n')

    # package.json: the resources
    package = json.load(open('package.json'))
    media = package['pebble']['resources']['media'][:1]
    media += [{'type': 'raw', 'name': f'ATLAS_{i:02d}', 'file': f'styles/a{i:02d}.bin'}
              for i in range(len(ATLASES))]
    media += [{'type': 'raw', 'name': f'SCENE_{i:02d}', 'file': f'styles/d{i:02d}.bin'}
              for i in range(len(scenes))]
    package['pebble']['resources']['media'] = media
    json.dump(package, open('package.json', 'w'), indent=2)
    print(len(STYLES), 'styles,', len(ATLASES), 'atlases,', total, 'bytes packed')


if __name__ == '__main__':
    main()
