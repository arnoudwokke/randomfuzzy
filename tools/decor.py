"""Scenes laid over the face, 144x168. Free room: the top corners and the left
half of the strip between the two hour words (about y 68-98)."""
import math
import random

from PIL import Image, ImageDraw

S = 4


class Pen:
    def __init__(self):
        self.im = Image.new('L', (144 * S, 168 * S), 0)
        self.d = ImageDraw.Draw(self.im)

    def poly(self, pts, fill=255):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=fill)

    def oval(self, x, y, rx, ry=None, fill=255):
        ry = ry or rx
        self.d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], fill=fill)

    def line(self, pts, w=2, fill=255):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=int(w * S), joint='curve')

    def done(self):
        return self.im.resize((144, 168), Image.BOX).point(lambda v: 255 if v > 110 else 0)


def heart(p, x, y, r):
    p.oval(x - r * .5, y, r * .6)
    p.oval(x + r * .5, y, r * .6)
    p.poly([(x - r * 1.08, y + r * .2), (x + r * 1.08, y + r * .2), (x, y + r * 1.4)])


def star(p, x, y, r):
    p.poly([(x + (r if i % 2 == 0 else r * .42) * math.sin(i * math.pi / 5),
             y - (r if i % 2 == 0 else r * .42) * math.cos(i * math.pi / 5)) for i in range(10)])


def pumpkin(p, x, y):
    for dx, rx in ((-8, 8), (8, 8), (0, 9)):
        p.oval(x + dx, y, rx, 11)
        p.oval(x + dx, y, rx - 1, 10, fill=255)
    p.line([(x - 5, y - 9), (x - 6, y + 9)], 1, 0)
    p.line([(x + 5, y - 9), (x + 6, y + 9)], 1, 0)
    p.line([(x, y - 11), (x + 3, y - 15)], 3)
    for s in (-1, 1):
        p.poly([(x + s * 9, y - 1), (x + s * 5, y - 6), (x + s * 2, y - 1)], 0)
    p.poly([(x - 9, y + 3), (x - 5, y + 5), (x - 2, y + 3), (x + 2, y + 6), (x + 6, y + 3),
            (x + 9, y + 3), (x + 4, y + 9), (x - 4, y + 9)], 0)


def bat(p, x, y, s=1.0):
    pts = [(0, -2), (2, -5), (3, -1), (8, -4), (14, -2), (11, 0), (12, 4), (8, 2), (6, 5),
           (3, 2), (0, 5), (-3, 2), (-6, 5), (-8, 2), (-12, 4), (-11, 0), (-14, -2), (-8, -4),
           (-3, -1), (-2, -5)]
    p.poly([(x + a * s, y + b * s) for a, b in pts])


def halloween():
    p = Pen()
    pumpkin(p, 19, 84)
    bat(p, 128, 9)
    bat(p, 56, 80, .7)
    for a in range(0, 91, 22):                      # a web in the corner
        p.line([(0, 0), (30 * math.cos(math.radians(a)), 30 * math.sin(math.radians(a)))], .8)
    for r in (10, 18, 26):
        p.line([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
                for a in range(0, 91, 22)], .8)
    return p.done()


def tree(p, x, y):
    for top, w in ((-14, 7), (-8, 10), (-1, 13)):
        p.poly([(x, y + top), (x + w, y + top + 11), (x - w, y + top + 11)])
    p.poly([(x - 3, y + 10), (x + 3, y + 10), (x + 3, y + 15), (x - 3, y + 15)])
    star(p, x, y - 15, 4)
    for dx, dy in ((-2, -5), (3, 1), (-5, 6), (6, 7)):
        p.oval(x + dx, y + dy, 1.6, fill=0)


def christmas():
    p = Pen()
    tree(p, 16, 83)
    p.poly([(2, 17), (13, 1), (24, 7), (19, 17)])       # a Santa hat
    p.oval(25, 8, 3.5)
    p.line([(1, 19), (21, 19)], 5)
    r = random.Random(3)
    for _ in range(26):
        x, y = r.choice([(r.randrange(118, 143), r.randrange(0, 20)),
                         (r.randrange(34, 100), r.randrange(72, 94))])
        p.oval(x, y, r.choice([.8, 1.2]))
    return p.done()


def swamp():
    p = Pen()
    x, y = 22, 87                                           # a frog
    p.oval(x, y + 2, 14, 9)
    for s in (-1, 1):
        p.oval(x + s * 7, y - 7, 5.5)
        p.oval(x + s * 7, y - 7, 2, fill=0)
        p.line([(x + s * 9, y + 6), (x + s * 18, y + 10), (x + s * 11, y + 11)], 3)
    p.line([(x - 8, y + 1), (x - 3, y + 4), (x + 3, y + 4), (x + 8, y + 1)], 1.4, 0)
    for rx, top in ((124, 2), (133, 8), (141, 0)):          # reeds
        p.line([(rx, 22), (rx - 1, top)], 1.2)
        p.oval(rx - 1, top + 5, 2, 5)
    for bx, by, br in ((52, 80, 3), (62, 90, 2), (46, 93, 1.5)):
        p.oval(bx, by, br)
        p.oval(bx, by, br - 1, fill=0)
    return p.done()


def saint():
    p = Pen()
    p.poly([(3, 20), (3, 10), (12, 0), (21, 10), (21, 20)])     # a mitre
    p.line([(12, 4), (12, 17)], 2, 0)
    p.line([(8, 9), (16, 9)], 2, 0)
    r = random.Random(11)
    for _ in range(16):                                        # pepernoten
        p.oval(r.randrange(4, 62), r.randrange(74, 94), r.choice([2.5, 3, 3.5]))
    star(p, 132, 9, 8)
    return p.done()


def space():
    p = Pen()
    p.poly([(8, 90), (30, 74), (42, 70), (39, 82), (24, 96)])  # a rocket
    p.oval(31, 80, 3, fill=0)
    p.poly([(14, 86), (4, 84), (12, 80)])
    p.poly([(27, 93), (28, 102), (21, 97)])
    p.line([(9, 94), (2, 101)], 2)
    p.line([(13, 96), (9, 103)], 1.2)
    p.oval(131, 11, 7)
    p.line([(118, 17), (144, 5)], 1.6)
    for x, y, r in ((6, 6, 4), (16, 15, 2.5), (58, 78, 3), (50, 92, 2)):
        star(p, x, y, r)
    return p.done()


def love():
    p = Pen()
    heart(p, 15, 78, 9)
    heart(p, 40, 86, 5)
    heart(p, 56, 76, 3.5)
    heart(p, 10, 5, 5)
    heart(p, 132, 6, 6)
    p.line([(0, 90), (62, 74)], 1.2)
    p.poly([(62, 74), (54, 72), (57, 80)])
    return p.done()


def summer():
    p = Pen()
    x, y = 21, 83
    p.oval(x, y, 8)
    for a in range(0, 360, 45):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.line([(x + 11 * c, y + 11 * s), (x + 17 * c, y + 17 * s)], 2.2)
    p.line([(6 + i * 3 + 34, 86 + (3 if i % 2 else -1)) for i in range(9)], 1.6)
    p.line([(6 + i * 3 + 34, 93 + (3 if i % 2 else -1)) for i in range(9)], 1.6)
    p.poly([(120, 14), (143, 14), (131, 1)])            # a parasol
    p.line([(131, 12), (131, 22)], 1.6)
    return p.done()


def fish(p, x, y, s, way=1):
    p.oval(x, y, 8 * s, 5 * s)
    p.poly([(x - way * 6 * s, y), (x - way * 14 * s, y - 6 * s), (x - way * 14 * s, y + 6 * s)])
    p.oval(x + way * 4 * s, y - 1.5 * s, 1.3, fill=0)


def ocean():
    p = Pen()
    fish(p, 24, 84, 1.3)
    fish(p, 52, 76, .7)
    fish(p, 128, 9, .9, -1)
    for x, y, r in ((46, 92, 3), (56, 90, 2), (6, 6, 4), (15, 13, 2.5)):
        p.oval(x, y, r)
        p.oval(x, y, r - 1.1, fill=0)
    return p.done()


def party():
    p = Pen()
    for x, y in ((12, 78), (30, 74)):                       # balloons
        p.oval(x, y, 7, 8.5)
        p.line([(x, y + 8), (x + 3, y + 14), (x - 1, y + 20)], .9)
        p.oval(x - 2, y - 3, 1.6, fill=0)
    r = random.Random(5)
    for _ in range(40):
        x, y = r.choice([(r.randrange(40, 98), r.randrange(72, 95)),
                         (r.randrange(0, 22), r.randrange(0, 18)),
                         (r.randrange(116, 143), r.randrange(0, 18))])
        a = r.uniform(0, math.pi)
        p.line([(x, y), (x + 3 * math.cos(a), y + 3 * math.sin(a))], 1.5)
    return p.done()


def coffee():
    p = Pen()
    p.poly([(8, 78), (32, 78), (29, 96), (11, 96)])
    p.oval(33, 85, 6)
    p.oval(33, 85, 3, fill=0)
    p.line([(10, 82), (30, 82)], 1.4, 0)
    for x in (14, 21, 28):
        p.line([(x, 75), (x - 2, 72), (x + 1, 69), (x - 1, 66)], 1.3)
    for x, y in ((50, 80), (60, 90), (131, 9)):              # beans
        p.oval(x, y, 4, 5.5)
        p.line([(x + 1, y - 5), (x - 1, y), (x + 1, y + 5)], 1.2, 0)
    return p.done()


def thunder():
    p = Pen()
    for x, y, r in ((14, 77, 7), (23, 73, 9), (33, 78, 7)):
        p.oval(x, y, r)
    p.poly([(7, 77), (39, 77), (39, 84), (7, 84)])
    p.poly([(23, 82), (15, 95), (21, 94), (18, 105), (31, 89), (24, 90), (29, 82)])
    for x in (44, 52, 60, 122, 131, 140):
        y = 76 if x < 100 else 2
        p.line([(x, y), (x - 4, y + 9)], 1.2)
    return p.done()


def whiskers():
    p = Pen()
    for y0, y1 in ((76, 72), (84, 84), (92, 96)):
        p.line([(26, 84 + (y0 - 84) * .3), (2, y1)], 1.2)
        p.line([(38, 84 + (y0 - 84) * .3), (62, y1)], 1.2)
    p.poly([(27, 80), (37, 80), (32, 86)])
    p.line([(28, 91), (32, 87), (36, 91)], 1.4)
    return p.done()


SCENES = [halloween, christmas, swamp, saint, space, love, summer, ocean, party, coffee,
          thunder, whiskers]
