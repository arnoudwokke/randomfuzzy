"""Draws the styles of Random Fuzzy: one 1-bit atlas per style, and src/c/atlas.h.

All styles share one atlas layout. Run from the project root: python3 tools/gen.py
Needs Pillow and the OFL fonts below. The results are committed.
"""
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

G = '/usr/share/fonts/truetype/google-fonts/ofl/'
FAT = G + 'archivoblack/ArchivoBlack-Regular.ttf'
TALL = G + 'anton/Anton-Regular.ttf'
COMIC = G + 'comicrelief/ComicRelief-Bold.ttf'
SERIF = G + 'crimsontext/CrimsonText-SemiBoldItalic.ttf'

S = 6                       # supersampling
H, TOP = 62, 10             # glyph cell height; rows above the capitals (accents)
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


def blank(w, h=H):
    return Image.new('L', (w * S, h * S), 0)


def skeleton(ch, w, pen=7, bottom=H - 1, slant=0.0, jitter=0.0, chisel=None, rng=None,
             extend=False):
    """The letter drawn with a pen along my own strokes."""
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


def font_glyph(ch, w, path, bottom=H - 1, shear=0.0):
    """The letter from a font, stretched to fill its cell."""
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


STYLES = [s_tag, s_3d, s_throwup, s_stripes, s_drip, s_sticker, s_wild, s_brick,
          s_spray, s_split, s_neon, s_pixel, s_blocks, s_melt, s_stencil, s_chalk,
          s_checker, s_led, s_speed, s_shadow, s_wave, s_stitch, s_halftone, s_splat]
TILT = [3, 0, -4, 0, 2, 5, -3, 0, 0, 3, 0, 0, -2, 3, 0, 2, -3, 0, 0, 2, 0, -2, 3, 5]
WORD_FONT = [COMIC, FAT, COMIC, TALL, COMIC, SERIF, SERIF, FAT, COMIC, TALL, COMIC, FAT,
             FAT, COMIC, TALL, SERIF, FAT, FAT, SERIF, SERIF, COMIC, SERIF, FAT, COMIC]


def glyph(style, ch):
    fn = STYLES[style]
    cell = fn(ch, WIDTH[ch], random.Random(style * 1000 + ord(ch)))
    tilt = TILT[style] * (1 if CHARS.index(ch) % 2 else -1)
    if tilt:
        cell = cell.rotate(tilt, resample=Image.BICUBIC, center=(cell.width / 2, 36))
        cell = cell.point(lambda v: 255 if v > 118 else 0)
    return cell


def word(style, text):
    w, h = WORD_BOX[text]
    f = ImageFont.truetype(WORD_FONT[style], 200)
    box = f.getbbox(text)
    g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(g).text((-box[0], -box[1]), text, font=f, fill=255)
    k = min((w - 2) / g.width, (h - 2) / g.height)
    g = g.resize((round(g.width * k), round(g.height * k)), Image.LANCZOS)
    cell = Image.new('L', (w, h), 0)
    cell.paste(g, ((w - g.width) // 2, (h - g.height) // 2))
    return cell.point(lambda v: 255 if v > 105 else 0)


# -------------------------------------------------------------------- atlas ---
def pack():
    """Boxes of all glyphs and words in an atlas 144 pixels wide."""
    boxes, rows = {}, []
    items = [(c, WIDTH[c], H) for c in CHARS] + [(t, *WORD_BOX[t]) for t in WORDS]
    for name, w, h in sorted(items, key=lambda i: (-i[2], -i[1])):
        for row in rows:        # first row of this height with room
            if row[1] == h and row[2] + w <= 144:
                break
        else:
            row = [rows[-1][0] + rows[-1][1] if rows else 0, h, 0]
            rows.append(row)
        boxes[name] = (row[2], row[0], w, h)
        row[2] += w
    return boxes, rows[-1][0] + rows[-1][1]


BOXES, ATLAS_H = pack()


def atlas(style):
    im = Image.new('L', (144, ATLAS_H), 0)
    for c in CHARS:
        im.paste(glyph(style, c), BOXES[c][:2])
    for t in WORDS:
        im.paste(word(style, t), BOXES[t][:2])
    return im.convert('1', dither=Image.Dither.NONE)


def main():
    for i in range(len(STYLES)):
        atlas(i).save(f'resources/styles/s{i:02d}.png')
    names = CHARS.replace('É', 'e')     # 'e' stands for É in the C code
    out = ['// Generated by tools/gen.py', '#pragma once', '',
           f'#define STYLE_COUNT {len(STYLES)}', f'#define GLYPH_HEIGHT {H}', '',
           '// The characters, in the order of GLYPHS; e stands for É.',
           f'static const char GLYPH_CHARS[] = "{names}";', '',
           'static const GRect GLYPHS[] = {']
    out += ['  {{%d, %d}, {%d, %d}},' % BOXES[c] for c in CHARS]
    out += ['};', '', 'typedef enum { ' + ', '.join(
        'WORD_' + t.upper().replace(' ', '_') for t in WORDS) + ' } Word;', '',
        'static const GRect WORDS[] = {']
    out += ['  {{%d, %d}, {%d, %d}},' % BOXES[t] for t in WORDS]
    out += ['};', '', 'static const uint32_t STYLE_RESOURCES[STYLE_COUNT] = {']
    out += [f'  RESOURCE_ID_STYLE_{i:02d},' for i in range(len(STYLES))]
    out += ['};', '']
    open('src/c/atlas.h', 'w').write('\n'.join(out))
    print('atlas 144 x', ATLAS_H, '=', 20 * ATLAS_H + 12, 'bytes,', len(STYLES), 'styles,',
          (20 * ATLAS_H + 12) * len(STYLES), 'total')


if __name__ == '__main__':
    main()
