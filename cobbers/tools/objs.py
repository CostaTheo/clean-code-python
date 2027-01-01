"""Original world objects, modelled once and rendered in top-down 3/4 view.
Axes: X right, Y up, Z south (towards the viewer). Origin = middle of the footprint's south edge. 16 units = 1 map cell.
"""

import math, random
from sdf import *

OBJ = {}


def obj(w, d, h=32, mx=8, door=None, solid=True, name=None, flat=False, walk=()):
    """w,d footprint in cells; h extra pixels above; door = column of door; walk = footprint cells (c,r) left walkable"""

    def deco(f):
        OBJ[name or f.__name__] = dict(f=f, w=w, d=d, h=h, mx=mx, door=door, solid=solid, flat=flat, walk=set(walk))
        return f

    return deco


def render_obj(name, ss=4):
    """-> palette-index image whose bottom row is the footprint's south edge, auto-sized upwards"""
    o = OBJ[name]
    s = Scene()
    o['f'](s)
    W = o['w'] * 16 + o['mx'] * 2
    ph = 45
    k = math.sin(math.radians(ph))
    top = max(p.bc[1] - p.bc[2] + 1.45 * p.br for p in s.pr if p.op < 2)
    H = int(min(max(top + 6, o['d'] * 16 + 4), 260)) + 7 & ~7
    # stretch so ground cells stay square
    t = Scene()
    t.st = [np.diag([1, 1 / k, 1 / k, 1.0])]
    o['f'](t)
    g = t.gbuf(W, H, 1, 0, ph, W / 2, H, ss, light=(-0.42, 0.78, 0.46))
    im = pixelize(*g, ss=ss, inner=3.2)
    r = np.nonzero(im.any(1))[0]
    return im[min(r[0] if len(r) else 0, H - o['d'] * 16) :]


def roof(s, c, x0, x1, z0, z1, y, rise, over=3, ribs=5, c2=None):
    """gable roof, ridge along X"""
    zm = (z0 + z1) / 2
    L = (x1 - x0) / 2 + over
    xm = (x0 + x1) / 2
    prof = [
        (-(z1 - zm) - over, y - 1),
        (0, y + rise),
        ((z1 - zm) + over, y - 1),
        ((z1 - zm) + over, y + 1.2),
        (0, y + rise + 2.6),
        (-(z1 - zm) - over, y + 1.2),
    ]
    s.pri(c, [(-a, b) for a, b in prof], L, (xm, 0, zm), (0, 90, 0), rd=0.4)
    s.pri(
        c2 or 'cream',
        [(-(z1 - zm), y - 2), (0, y + rise), (z1 - zm, y - 2)],
        L - over - 0.2,
        (xm, 0, zm),
        (0, 90, 0),
        rd=0.1,
    )
    n = int((2 * L) / ribs)
    for i in range(n + 1):
        x = xm - L + 0.6 + i * (2 * L - 1.2) / n
        s.cap(c, (x, y + rise + 2.4, zm), (x, y + 1, z1 + over - 0.4), 0.95)
    s.cap(c, (xm - L, y + rise + 2.6, zm), (xm + L, y + rise + 2.6, zm), 1.5)


def window(s, x, y, z, w=5, h=5, fr='white', gl='sky'):
    s.box(fr, x, y, z, w + 1.2, h + 1.2, 0.9, 0.3).box(gl, x, y, z + 0.6, w, h, 0.8, 0.2).box(
        fr, x, y, z + 1.1, 0.5, h, 0.5, 0.1
    ).box(fr, x, y - h - 1.4, z + 1, w + 2, 0.8, 1.4, 0.3)


def doorway(s, x, z, c='wood', h=22, w=6.5):
    s.box('cream', x, h / 2, z, w + 1.4, h / 2 + 1, 0.9, 0.3).box(c, x, h / 2, z + 0.6, w, h / 2, 0.8, 0.2).sph(
        'gold', x + w - 2, h / 2, z + 1.6, 0.9
    )


def house(s, wall, rf, w=5, d=3, door=2, hgt=26, tank=False, ver=True, rise=15):
    x0, x1, z0 = -w * 8 + 2, w * 8 - 2, -d * 16 + 3
    dx = -w * 8 + door * 16 + 8
    s.box(wall, 0, hgt / 2, (z0 - 6) / 2, (x1 - x0) / 2, hgt / 2, (-6 - z0) / 2, 0.4)
    for i in range(5):
        s.box(wall, 0, 2.5 + i * 5, -6, (x1 - x0) / 2 + 0.3, 0.35, 0.5, 0.1)
    for c in range(w):
        x = -w * 8 + c * 16 + 8
        if c != door:
            window(s, x, 14, -6, 4.4, 4.6)
    doorway(s, dx, -6)
    roof(s, rf, x0, x1, z0, -6, hgt, rise)
    if ver:
        for x in (x0 + 1, dx - 9, dx + 9, x1 - 1):
            s.cyl('white', (x, 0, -1.5), (x, 20, -1.5), 1.1, rd=0.2)
        s.box(rf, 0, 21, -2.6, (x1 - x0) / 2 + 2, 1, 4.4, 0.4, (12, 0, 0))
    if tank:
        s.cyl('silver', (x1 - 5, 0, -5), (x1 - 5, 20, -5), 7, rd=1)


# ---- plants ----
def blob(s, c, pts, k=2.2):
    for i, (x, y, z, r) in enumerate(pts):
        s.sph(c, x, y, z, r, op=0 if i == 0 else 1, k=k)


@obj(1, 1, 46, 14)
def gum(s):
    s.cap('cream', (0, 0, -8), (1.5, 20, -9), 2.9, 2).cap('cream', (1, 16, -9), (-7, 30, -9), 1.9, 1.1).cap(
        'cream', (1.5, 20, -9), (8, 33, -9), 1.7, 1
    )
    blob(
        s,
        'gum',
        [
            (-9, 32, -9, 7.4),
            (-2, 38, -11, 8.4),
            (8, 35, -9, 8.2),
            (1, 30, -5, 6.6),
            (14, 30, -9, 5),
            (-14, 28, -8, 4.6),
        ],
    )


@obj(1, 1, 40, 12)
def gum2(s):
    s.cap('tan', (0, 0, -8), (-1.5, 18, -9), 2.7, 1.9).cap('tan', (-1, 14, -9), (6, 25, -9), 1.6, 1)
    blob(s, 'gum', [(-6, 26, -9, 8), (5, 29, -10, 8), (0, 21, -6, 6.4), (11, 24, -8, 5)])


@obj(1, 1, 30, 9)
def wattle(s):
    s.cap('wood', (0, 0, -8), (0, 12, -8), 2, 1.4)
    blob(s, 'gum', [(-5, 17, -8, 7), (5, 18, -8, 7), (0, 23, -9, 7.4)])
    R = random.Random(3)
    for i in range(26):
        a, b = R.uniform(0, 6.28), R.uniform(-0.4, 1.4)
        s.sph(
            'yellow',
            11.4 * math.cos(a) * math.cos(b),
            19 + 9.5 * math.sin(b),
            -8 + 8 * abs(math.sin(a)) * math.cos(b),
            1.9,
        )


@obj(1, 1, 46, 14)
def palm(s):
    for i in range(6):
        s.cap('wood' if i % 2 else 'tan', (i * 0.5, i * 5, -8), (i * 0.5 + 0.6, i * 5 + 5, -8), 2.6 - i * 0.15)
    for a in range(0, 360, 40):
        q = math.radians(a + 10)
        c, t = math.cos(q), math.sin(q)
        s.cap('green', (3.6, 32, -8), (3.6 + 8 * c, 37, -8 + 7 * t), 1.5, 1.9).cap(
            'green', (3.6 + 8 * c, 37, -8 + 7 * t), (3.6 + 16 * c, 28, -8 + 13 * t), 1.9, 0.5
        )
    s.sph('wood', 2, 30, -5, 2).sph('wood', 5.6, 30, -5, 2)


@obj(1, 1, 50, 8)
def pine(s):
    s.cyl('wood', (0, 0, -8), (0, 12, -8), 2.4, 2)
    for i in range(6):
        s.cyl('jungle', (0, 8 + i * 7, -8), (0, 15 + i * 7, -8), 11.6 - i * 1.75, 3.4 - i * 0.5, 1)


@obj(1, 1, 50, 8)
def snowpine(s):
    s.cyl('wood', (0, 0, -8), (0, 12, -8), 2.4, 2)
    for i in range(6):
        s.cyl('jungle', (0, 8 + i * 7, -8), (0, 14 + i * 7, -8), 11.6 - i * 1.75, 3.4 - i * 0.5, 1).cyl(
            'snow', (0, 11 + i * 7, -8), (0, 15.6 + i * 7, -8), 8.6 - i * 1.35, 3 - i * 0.45, 1
        )


@obj(1, 1, 40, 13)
def snowgum(s):
    s.cap('cream', (0, 0, -8), (-2, 14, -8), 3, 2.2).cap('coral', (-2, 13, -8), (-9, 25, -8), 2, 1.1).cap(
        'cream', (-2, 13, -8), (7, 26, -8), 2, 1
    )
    blob(s, 'gum', [(-10, 26, -8, 6.6), (-1, 31, -10, 6.4), (9, 27, -8, 7)])
    blob(s, 'snow', [(-10, 31, -9, 5), (-1, 35.5, -11, 5), (9, 32, -9, 5.4)])


@obj(1, 1, 56, 16)
def rain(s):
    s.cap('wood', (0, 0, -8), (0, 28, -8), 4.4, 3).both(lambda q: 0)
    for a in (20, 90, 160, 250):
        q = math.radians(a)
        s.cap('wood', (0, 7, -8), (8 * math.cos(q), 0, -8 + 7 * math.sin(q)), 2, 1)
    blob(
        s,
        'jungle',
        [(-10, 34, -8, 9), (0, 42, -10, 10.5), (11, 35, -8, 9), (0, 31, -3, 8), (-17, 30, -8, 5), (18, 30, -8, 5)],
    )


@obj(1, 1, 30, 12)
def treefern(s):
    s.cyl('wood', (0, 0, -8), (0, 16, -8), 2.6, 2.1)
    for a in range(0, 360, 36):
        q = math.radians(a)
        c, t = math.cos(q), math.sin(q)
        s.cap('jungle', (0, 16, -8), (7 * c, 20.5, -8 + 6 * t), 1.1, 1.9).cap(
            'jungle', (7 * c, 20.5, -8 + 6 * t), (14.5 * c, 13, -8 + 11 * t), 1.9, 0.4
        )


@obj(1, 1, 34, 8)
def deadtree(s):
    s.cap('tan', (0, 0, -8), (1, 18, -8), 2.7, 1.8).cap('tan', (1, 16, -8), (-9, 29, -8), 1.6, 0.5).cap(
        'tan', (1, 18, -8), (8, 32, -8), 1.5, 0.5
    ).cap('tan', (-3, 21, -8), (-11, 20, -8), 1, 0.4).cap('tan', (4, 24, -8), (12, 24, -8), 1, 0.4)


@obj(1, 1, 24, 6)
def grasstree(s):
    s.cyl('black', (0, 0, -8), (0, 10, -8), 3, 2.8)
    for a in range(0, 360, 30):
        q = math.radians(a)
        s.cap('grass', (0, 11, -8), (10 * math.cos(q), 11 + 4 * math.sin(a * 0.1), -8 + 9 * math.sin(q)), 1.3, 0.4)
    s.sph('grass', 0, 12, -8, 4).cap('wood', (0, 13, -8), (0, 30, -8), 0.8, 1.5)


@obj(1, 1, 8, 3)
def bush(s):
    blob(s, 'grass', [(-4, 5, -7, 5), (4, 5, -7, 5.2), (0, 8, -9, 5.4)])


@obj(1, 1, 8, 3)
def banksia(s):
    blob(s, 'gum', [(-4, 5, -7, 5), (4, 5, -7, 5.2), (0, 8, -9, 5.4)])
    [s.cap('orange', (x, 8, z), (x, 13.5, z), 1.9, 1.5) for x, z in ((-4, -6), (4.5, -8), (0, -3.4))]


@obj(1, 1, 8, 3)
def fern(s):
    for a in range(0, 360, 40):
        q = math.radians(a)
        s.cap('jungle', (0, 2, -8), (8 * math.cos(q), 6.5, -8 + 6.5 * math.sin(q)), 1.9, 0.7)
    s.sph('jungle', 0, 4, -8, 3.4)


@obj(1, 1, 6, 2)
def spinifex(s):
    R = random.Random(8)
    for i in range(22):
        a = R.uniform(0, 6.28)
        l = R.uniform(4, 7.6)
        s.cap('dry', (0, 1, -7), (l * math.cos(a), R.uniform(4, 9), -7 + l * 0.7 * math.sin(a)), 1.1, 0.35)


@obj(1, 1, 8, 3)
def rock(s):
    s.ell('rock', -1, 4, -7, 7.4, 6.4, 6).ell('rock', 4.6, 2.6, -4.4, 3.8, 3.4, 3.4)


@obj(1, 1, 8, 3)
def redrock(s):
    s.ell('earth', -1, 4, -7, 7.4, 6.4, 6).ell('earth', 4.6, 2.6, -4.4, 3.8, 3.4, 3.4)


@obj(2, 2, 22, 4)
def boulder(s):
    s.ell('rock', -1, 9, -15, 15, 14, 13).ell('rock', 9, 5, -6, 7, 6, 5.6).ell('rock', -10, 4, -5, 5.6, 5, 4.6)


@obj(2, 2, 22, 4)
def redboulder(s):
    s.ell('earth', -1, 9, -15, 15, 14, 13).ell('earth', 9, 5, -6, 7, 6, 5.6).ell('earth', -10, 4, -5, 5.6, 5, 4.6)


@obj(1, 1, 24, 3)
def termite(s):
    s.cap('earth', (0, 1, -8), (1, 20, -8), 6.4, 2.6).cap('earth', (-4, 1, -6), (-4.6, 11, -7), 4, 1.8).cap(
        'earth', (4, 1, -6), (5.4, 8, -6), 3.6, 1.6
    )


@obj(1, 1, 8, 3)
def log(s):
    s.cyl('wood', (-9, 4, -8), (9, 4, -8), 4.4, rd=0.6).cyl('tan', (9, 4, -8), (9.8, 4, -8), 3.4, rd=0.1).ell(
        'grass', -3, 8, -8, 4, 1.4, 3
    )


@obj(1, 1, 10, 3)
def coral1(s):
    [
        s.cap('coral', (0, 0, -7), (x, y, -7 + z), 2, 1.3)
        for x, y, z in ((-7, 10, 0), (-2.4, 14, -2), (3, 13, 1), (7.4, 9, 0), (0, 8, 4))
    ]


@obj(1, 1, 10, 3)
def coral2(s):
    s.cyl('purple', (0, 0, -7), (0, 5, -7), 2, 3).ell('magenta', 0, 7, -7, 8, 3, 6.6).ell(
        'purple', 0, 9, -7, 5, 2.4, 4.4
    )


@obj(1, 1, 20, 3)
def kelp(s):
    [
        s.cap('jungle', (x, 0, -7), (x + 2, 12, -7), 1.6, 1.8).cap(
            'jungle', (x + 2, 12, -7), (x - 1, 24 - abs(x), -7), 1.8, 0.5
        )
        for x in (-5, 0, 5)
    ]


@obj(1, 1, 4, 2, solid=False)
def mushrooms(s):
    [
        s.cyl('cream', (x, 0, z), (x, 3, z), 1, rd=0.2).ell(c, x, 3.6, z, 2.8, 2, 2.6)
        for x, z, c in ((-4, -9, 'glowc'), (2, -5, 'glowc'), (5, -11, 'purple'))
    ]


# ---- small built things ----
@obj(1, 1, 8, 2)
def fence(s):
    s.box('wood', -5, 6, -8, 1.3, 6.5, 1.3, 0.4).box('wood', 5, 6, -8, 1.3, 6.5, 1.3, 0.4).box(
        'tan', 0, 9, -7, 9, 1.2, 0.7, 0.2
    ).box('tan', 0, 4.6, -7, 9, 1.2, 0.7, 0.2)


@obj(1, 1, 8, 2)
def fencev(s):
    s.box('wood', 0, 6, -3, 1.3, 6.5, 1.3, 0.4).box('wood', 0, 6, -12, 1.3, 6.5, 1.3, 0.4).box(
        'tan', 0, 9, -8, 0.8, 1.2, 9, 0.2
    ).box('tan', 0, 4.6, -8, 0.8, 1.2, 9, 0.2)


@obj(1, 1, 12, 2)
def sign(s):
    s.box('wood', 0, 5, -8, 1.3, 6, 1.2, 0.3).box('tan', 0, 13, -7, 7.4, 4.6, 1.2, 0.5).box(
        'wood', 0, 14.5, -5.8, 5, 0.6, 0.4, 0.1
    ).box('wood', -1, 12, -5.8, 4, 0.6, 0.4, 0.1)


@obj(1, 1, 30, 3)
def lamp(s):
    s.cyl('dark', (0, 0, -8), (0, 30, -8), 1.3, rd=0.3).cyl('dark', (0, 0, -8), (0, 3, -8), 2.8, 2, 0.5).sph(
        'yellow', 0, 33, -8, 3.6
    ).cyl('dark', (0, 36, -8), (0, 37.6, -8), 4, 1.6, 0.4)


@obj(1, 1, 8, 2)
def bin(s):
    s.cyl('green', (0, 0, -8), (0, 11, -8), 5, 5.6, 0.6).cyl('dark', (0, 11, -8), (0, 13, -8), 6.2, 5, 0.6)


@obj(2, 1, 8, 2)
def bench(s):
    s.box('wood', 0, 6, -7, 13, 1, 3.6, 0.3).box('wood', 0, 11, -11, 13, 2.6, 0.8, 0.3).both(lambda q: 0).box(
        'dark', -10, 3, -7, 1, 3, 3, 0.2
    ).box('dark', 10, 3, -7, 1, 3, 3, 0.2)


@obj(1, 1, 8, 2)
def barrel(s):
    s.cyl('wood', (0, 0, -8), (0, 13, -8), 5.6, rd=1).tor('steel', 0, 3.4, -8, 5.7, 0.7).tor(
        'steel', 0, 9.8, -8, 5.7, 0.7
    )


@obj(1, 1, 8, 2)
def crate(s):
    s.box('tan', 0, 6.5, -8, 6.9, 6.5, 6.6, 0.4).box('wood', 0, 6.5, -1.8, 6, 0.9, 0.8, 0.2, (0, 0, 42)).box(
        'wood', 0, 12.4, -1.8, 7, 0.9, 0.8, 0.2
    ).box('wood', 0, 1, -1.8, 7, 0.9, 0.8, 0.2)


@obj(1, 1, 8, 2)
def hay(s):
    s.box('dry', 0, 6, -8, 7.6, 6, 6.4, 1.6).box('rust', -3.4, 6, -8, 0.5, 6.3, 6.8, 0.3).box(
        'rust', 3.4, 6, -8, 0.5, 6.3, 6.8, 0.3
    )


@obj(1, 1, 10, 2)
def postbox(s):
    s.box('red', 0, 7, -8, 5, 7, 4.6, 1).ell('red', 0, 14, -8, 5.2, 3, 4.8).box(
        'black', 0, 11, -3.4, 3, 0.8, 0.5, 0.1
    ).box('white', 0, 6, -3.3, 2.6, 1.8, 0.4, 0.1)


@obj(1, 1, 24, 2)
def busstop(s):
    s.cyl('silver', (0, 0, -8), (0, 26, -8), 1.2, rd=0.3).cyl('blue', (0, 27, -9), (0, 27, -7), 6, rd=0.4).box(
        'white', 0, 27, -6.6, 3.4, 1.8, 0.4, 0.2
    ).box('yellow', 0, 16, -7, 3.6, 4, 0.6, 0.2)


@obj(2, 2, 34, 4)
def tank(s):
    s.cyl('silver', (0, 6, -16), (0, 34, -16), 13.4, rd=0.8).cyl('steel', (0, 34, -16), (0, 39, -16), 14.4, 2, 0.4)
    for y in (12, 19, 26):
        s.tor('steel', 0, y, -16, 13.4, 0.7)
    for x in (-9, 9):
        s.box('wood', x, 3, -5, 1.6, 4, 1.6, 0.3)


@obj(2, 2, 62, 6)
def windmill(s):
    for x, z in ((-9, -6), (9, -6), (-9, -24), (9, -24)):
        s.cap('steel', (x, 0, z), (x * 0.15, 54, -15), 1.1, 0.8)
    for y in (14, 28, 40):
        k = 1 - y / 62
        s.box('steel', 0, y, -15 + 9 * k, 9 * k, 0.6, 0.6, 0.1).box('steel', 0, y, -15 - 9 * k, 9 * k, 0.6, 0.6, 0.1)
    s.cyl('red', (0, 56, -14), (0, 56, -9), 2.4, rd=0.4)
    for a in range(0, 360, 30):
        q = math.radians(a)
        s.box('silver', 9 * math.cos(q), 56 + 9 * math.sin(q), -9, 5.6, 1.9, 0.5, 0.2, (0, 0, a))


@obj(2, 1, 20, 4)
def stall(s):
    s.box('wood', 0, 5.5, -6, 15, 5.5, 4, 0.5).box('cream', 0, 11.6, -6, 15.6, 0.8, 4.8, 0.3)
    for x in (-14, 14):
        s.cyl('wood', (x, 0, -10), (x, 27, -10), 1, rd=0.2)
    for i in range(8):
        s.box('red' if i % 2 else 'white', -14 + i * 4, 28, -7, 2, 1.1, 8, 0.4, (18, 0, 0))
    for i, c in enumerate(('red', 'yellow', 'green', 'orange')):
        s.sph(c, -10 + i * 6.6, 14, -6, 2.6)


@obj(2, 1, 20, 4)
def stall2(s):
    s.box('blue', 0, 5.5, -6, 15, 5.5, 4, 0.5).box('cream', 0, 11.6, -6, 15.6, 0.8, 4.8, 0.3)
    for x in (-14, 14):
        s.cyl('wood', (x, 0, -10), (x, 27, -10), 1, rd=0.2)
    for i in range(8):
        s.box('blue' if i % 2 else 'yellow', -14 + i * 4, 28, -7, 2, 1.1, 8, 0.4, (18, 0, 0))
    for i in range(4):
        s.box('silver', -10 + i * 6.6, 14, -6, 2.2, 2, 2, 0.5)


@obj(4, 3, 44, 6)
def bigtop(s):
    for i in range(12):
        a0, a1 = math.radians(i * 30), math.radians(i * 30 + 30)
        am = (a0 + a1) / 2
        c = 'red' if i % 2 else 'white'
        s.cap(c, (23 * math.cos(am), 24, -24 + 17 * math.sin(am)), (0, 46, -24), 6.4, 2).cap(
            c, (24 * math.cos(am), 3, -24 + 18 * math.sin(am)), (24 * math.cos(am), 23, -24 + 18 * math.sin(am)), 6.2
        )
    s.box('black', 0, 9, -2.6, 6, 10, 3, 1).cyl('gold', (0, 46, -24), (0, 58, -24), 0.9, rd=0.2).pri(
        'blue', [(0, 0), (10, -3), (0, -6)], 0.5, (0, 58, -24), rd=0.1
    )


@obj(2, 1, 16, 4, name='ute')
def ute(s):
    s.box('teal', 0, 7.4, -7, 15.4, 3.4, 5.8, 1.4).box('teal', -2, 12.6, -7, 5, 3.6, 5, 1.6).box(
        'sky', -2, 13, -2.4, 3.6, 2, 0.8, 0.4
    ).box('dark', 9.4, 10.4, -7, 5.6, 0.8, 4.8, 0.2)
    for x in (-9, 9.4):
        s.cyl('black', (x, 3.8, -3), (x, 3.8, -0.6), 3.9, rd=0.6).cyl(
            'silver', (x, 3.8, -1), (x, 3.8, -0.2), 1.9, rd=0.3
        )
    s.sph('yellow', -15, 7.6, -4, 1.3)


@obj(5, 2, 24, 4)
def roadtrain(s):
    s.box('red', -28, 14, -14, 9, 11, 9, 2).box('sky', -30, 18, -4.6, 5, 3.4, 0.8, 0.4).box(
        'red', -37, 8, -14, 3, 5.6, 8.4, 1.6
    ).cyl('silver', (-18, 8, -5), (-18, 34, -5), 1.4, rd=0.3)
    s.box('silver', 13, 15, -14, 25, 10, 10, 1)
    for i in range(7):
        s.box('steel', -8 + i * 7, 15, -3.8, 0.7, 9, 0.5, 0.2)
    s.box('gold', 13, 15, -3.4, 14, 3, 0.5, 0.2)
    for x in (-32, -22, -4, 4, 24, 32):
        s.cyl('black', (x, 4.4, -5), (x, 4.4, -2), 4.5, rd=0.7).cyl('silver', (x, 4.4, -3), (x, 4.4, -1.6), 2, rd=0.3)


@obj(3, 2, 20, 4)
def caravan(s):
    s.box('cream', 0, 14, -14, 20, 10, 10, 4).box('teal', 0, 10, -3.8, 20, 2.4, 0.8, 0.4)
    window(s, -10, 16, -4, 4.6, 3.4)
    window(s, 11, 16, -4, 4, 3.4)
    s.box('wood', 1, 11, -3.9, 3.8, 8, 0.8, 0.3).cyl('black', (-8, 4, -5), (-8, 4, -3), 4, rd=0.6)


@obj(4, 1, 24, 4)
def tram(s):
    s.box('green', 0, 9, -8, 30, 7, 7, 2).box('cream', 0, 19, -8, 30, 5, 7, 1.6).box(
        'green', 0, 25, -8, 28, 1.6, 6.4, 1
    )
    for i in range(6):
        s.box('sky', -24 + i * 9.6, 19, -1, 3.8, 3.4, 0.7, 0.3)
    for x in (-18, 18):
        s.cyl('black', (x, 3, -3), (x, 3, -1), 3.4, rd=0.5)
    s.cap('dark', (0, 27, -8), (6, 36, -8), 0.7)


@obj(2, 1, 8, 4, flat=True)
def boat(s):
    s.pri('red', [(-15, 8), (15, 8), (11, 0), (-10, 0)], 6, (0, 0, -8), rd=1).box(
        'tan', 0, 8, -8, 12.5, 1.4, 4.4, 0.3
    ).box('wood', -3, 9, -8, 1.6, 1, 5, 0.3).box('wood', 5, 9, -8, 1.6, 1, 5, 0.3).box(
        'dark', -15, 9, -8, 1.6, 3.4, 1.8, 0.5
    )


# ---- buildings ----
@obj(5, 3, 30, 6, door=2)
def house_red(s):
    house(s, 'cream', 'red', tank=True)


@obj(5, 3, 30, 6, door=2)
def house_blue(s):
    house(s, 'white', 'steel')


@obj(5, 3, 30, 6, door=1)
def house_green(s):
    house(s, 'sand', 'green', door=1, tank=True)


@obj(4, 3, 30, 6, door=1)
def shed(s):
    house(s, 'rust', 'silver', 4, 3, 1, ver=False)


@obj(6, 3, 34, 6, door=2)
def garage(s):
    house(s, 'silver', 'orange', 6, 3, 2, ver=False, hgt=28)
    s.box('dark', 24, 11, -5.6, 14, 11, 1, 0.3)
    for i in range(5):
        s.box('steel', 24, 3 + i * 4.4, -4.8, 13.4, 1.4, 0.7, 0.2)
    s.box('white', -20, 30, -2, 17, 5, 1, 0.6).tor('orange', -20, 30, -0.6, 3, 1.1, (90, 0, 0))


@obj(5, 3, 34, 6, door=2)
def shop(s):
    house(s, 'cream', 'green', 5, 3, 2, ver=False)
    for i in range(9):
        s.box('green' if i % 2 else 'white', -32 + i * 8, 21, -1.6, 4, 1.1, 5, 0.4, (16, 0, 0))
    s.box('wood', 0, 31, -2.6, 20, 4.4, 1, 0.6).cap('cream', (-12, 31, -1.6), (12, 31, -1.6), 1.1)


@obj(5, 3, 34, 6, door=2)
def hall(s):
    house(s, 'rust', 'dark', 5, 3, 2, ver=False, rise=20)
    s.cyl('white', (0, 32, -3.6), (0, 32, -2), 5, rd=0.3).box('black', 0, 33.6, -1.6, 0.6, 2, 0.3, 0.1).box(
        'black', 1.4, 32, -1.6, 1.6, 0.6, 0.3, 0.1
    )


@obj(3, 3, 120, 8, door=1)
def lighthouse(s):
    for i in range(5):
        s.cyl(
            'white' if i % 2 == 0 else 'red',
            (0, i * 18, -22),
            (0, i * 18 + 18, -22),
            21 - i * 2.3,
            21 - (i + 1) * 2.3,
            0.1,
        )
    s.cyl('dark', (0, 90, -22), (0, 93, -22), 13.6, rd=0.5).cyl('yellow', (0, 93, -22), (0, 105, -22), 7.4, rd=0.5).cyl(
        'red', (0, 105, -22), (0, 114, -22), 10.5, 1, 0.5
    )
    doorway(s, 0, -2.4)
    for i in range(8):
        q = math.radians(i * 45)
        s.cyl(
            'dark',
            (12.6 * math.cos(q), 93, -22 + 12.6 * math.sin(q)),
            (12.6 * math.cos(q), 99, -22 + 12.6 * math.sin(q)),
            0.6,
            rd=0.1,
        )
    window(s, 0, 46, -5.4, 2.6, 3.4)
    window(s, 0, 72, -8.6, 2.4, 3)


@obj(6, 3, 40, 6, door=2)
def servo(s):
    s.box('white', 0, 14, -26, 44, 14, 18, 0.8).box('red', 0, 29, -24, 46, 3, 21, 0.6)
    doorway(s, -8, -8, 'sky')
    window(s, -32, 14, -8, 8, 6)
    window(s, 14, 14, -8, 9, 6)
    window(s, 36, 14, -8, 7, 6)
    s.box('yellow', 0, 29.4, -2.8, 20, 2, 0.7, 0.3)


@obj(4, 3, 60, 4, door=1)
def flat_red(s):
    s.box('rust', 0, 36, -25, 30, 36, 21, 0.6).box('cream', 0, 73, -25, 31.5, 2, 22.4, 0.6)
    doorway(s, -8, -4)
    for r in range(3):
        for c in range(4):
            if r or c != 1:
                window(s, -24 + c * 16, 15 + r * 21, -4, 4, 5)


@obj(4, 3, 60, 4, door=2)
def flat_blue(s):
    s.box('steel', 0, 36, -25, 30, 36, 21, 0.6).box('white', 0, 73, -25, 31.5, 2, 22.4, 0.6)
    doorway(s, 8, -4, 'red')
    for r in range(3):
        for c in range(4):
            if r or c != 2:
                window(s, -24 + c * 16, 15 + r * 21, -4, 4, 5, gl='yellow' if (r * 5 + c) % 4 == 0 else 'sky')


@obj(6, 4, 130, 6, door=2)
def tower(s):
    s.box('steel', 0, 30, -33, 46, 30, 29, 1).box('white', 0, 88, -34, 33, 60, 22, 2)
    for i in range(9):
        s.box('cyan', 0, 44 + i * 11, -11.6, 29, 3.4, 0.8, 0.3)
    for x in (-15, 0, 15):
        s.box('white', x, 92, -11, 1, 54, 0.8, 0.2)
    s.box('navy', -8, 12, -4, 14, 12, 1, 0.4).box('sky', -8, 11, -3, 11, 10, 0.7, 0.3).tor(
        'cyan', 0, 50, -3, 7.4, 1.7, (90, 0, 0)
    ).sph('cyan', 0, 50, -3, 3.2)
    window(s, 26, 14, -4, 10, 6, 'silver')


@obj(7, 3, 48, 6, door=3)
def museum(s):
    s.box('sand', 0, 20, -27, 52, 20, 20, 0.5).box('cream', 0, 2, -6, 54, 2, 5, 0.3).pri(
        'cream', [(-56, 0), (0, 19), (56, 0)], 4, (0, 40, -6), rd=0.5
    ).box('sand', 0, 41, -24, 55, 2, 20, 0.4)
    for x in (-48, -32, -16, 16, 32, 48):
        s.cyl('cream', (x, 3, -4), (x, 39, -4), 3, 2.6, 0.3)
    doorway(s, 0, -6.4, 'wood', 28, 7.4)
    s.sph('glowc', 0, 47, -2, 3.6)


@obj(9, 4, 62, 6, door=4)
def arena(s):
    s.cyl('silver', (0, 0, -36), (0, 30, -36), 66, 69, 1).cyl('navy', (0, 30, -36), (0, 36, -36), 71, rd=1).cyl(
        'white', (0, 36, -36), (0, 48, -36), 69, 40, 2
    ).ell('navy', 0, 49, -36, 38, 3, 26)
    for i in range(-3, 4):
        if i:
            s.box(
                'blue' if i % 2 else 'red',
                i * 17,
                18,
                -36 + math.sqrt(max(0, 68 * 68 - (i * 17) ** 2)) * 0.52,
                5,
                9,
                3,
                0.5,
            )
    s.box('dark', 0, 12, -2, 11, 13, 4, 1).box('sky', 0, 11, 1.6, 8, 10, 1, 0.3).box(
        'gold', 0, 28, 0, 16, 3.6, 1.6, 0.8
    )


@obj(7, 4, 84, 6, door=3)
def mill(s):
    s.box('rust', 0, 22, -33, 54, 22, 29, 0.6)
    for i in range(4):
        s.pri('dark', [(-13.5, 0), (-13.5, 12), (13.5, 0)], 29, (-40.5 + i * 27, 44, -33), rd=0.3)
    for x in (-34, 30):
        s.cyl('silver', (x, 40, -44), (x, 92, -44), 6.4, 5.4, 0.6).tor('red', x, 86, -44, 5.8, 1.2)
    doorway(s, 0, -4, 'dark', 26, 9)
    for x in (-44, -26, 26, 44):
        window(s, x, 22, -4, 6, 7, 'dark', 'orange')


@obj(5, 4, 52, 8, door=2)
def treehouse(s):
    s.cap('wood', (0, 0, -34), (0, 44, -34), 15, 10)
    doorway(s, 0, -19, 'tan', 20, 6)
    s.cyl('tan', (0, 34, -30), (0, 37, -30), 31, rd=0.6).box('wood', 0, 46, -32, 19, 10, 13, 0.8)
    window(s, -9, 46, -18.6, 4, 4)
    window(s, 9, 46, -18.6, 4, 4)
    s.cyl('jungle', (0, 55, -32), (0, 72, -32), 29, 3, 2)
    for a in (200, 250, 290, 340):
        q = math.radians(-a)
        s.cap('wood', (0, 8, -34), (26 * math.cos(q), 0, -30 + 22 * math.sin(q)), 5, 2)


@obj(7, 5, 84, 10, door=3)
def giant(s):  # the Old Lady, four hundred years old
    s.cap('wood', (0, 0, -42), (0, 74, -42), 27, 19)
    for x, z, r in ((-46, -14, 7), (-30, -4, 8), (-16, -2, 7), (17, -2, 7), (32, -5, 8), (47, -16, 7)):
        s.cap('wood', (x * 0.42, 40, -38), (x, 0, z), r + 2, r - 2)
    s.ell('black', 0, 13, -17, 8, 15, 6).ell('glowc', 0, 8, -14, 4, 5, 3)
    [
        s.ell('grass', x, y, z, 5, 3, 4)
        for x, y, z in ((-20, 44, -20), (19, 30, -18), (-30, 14, -6), (30, 12, -8), (10, 58, -24))
    ]
    blob(
        s,
        'jungle',
        [
            (-44, 72, -42, 19),
            (44, 72, -42, 19),
            (-20, 82, -34, 20),
            (20, 82, -34, 20),
            (0, 78, -26, 17),
            (0, 90, -46, 20),
        ],
    )


@obj(5, 2, 104, 4)
def wheel(s):  # the big wheel at the Royal
    for x in (-16, 16):
        s.cap('steel', (x, 0, -4), (0, 52, -12), 2, 1.5).cap('steel', (x, 0, -26), (0, 52, -18), 2, 1.5)
    P = [(38 * math.cos(math.radians(a)), 52 + 38 * math.sin(math.radians(a))) for a in range(0, 360, 30)]
    for i, (x, y) in enumerate(P):
        q = P[(i + 1) % 12]
        s.cap('white', (x, y, -13), (q[0], q[1], -13), 1.3).cap('silver', (0, 52, -13), (x, y, -13), 0.7).box(
            ('red', 'yellow', 'teal', 'magenta', 'lime', 'orange')[i % 6], x, y - 7, -12, 5, 4.4, 4.4, 1.4
        ).box('black', x, y - 5, -7.4, 3.4, 1.6, 0.4, 0.2)
    s.cyl('gold', (0, 52, -18), (0, 52, -9), 5, rd=1).box('navy', 0, 3, -14, 20, 3, 12, 1)


@obj(1, 1, 64, 1)
def striker(s):
    s.box('red', 0, 4, -8, 7, 4, 6, 1).box('white', 0, 30, -11, 3, 24, 1.6, 0.5).box(
        'red', 0, 30, -9.2, 1, 22, 0.4, 0.2
    ).sph('gold', 0, 57, -10, 4.6).cyl('wood', (4, 8, -4), (7, 18, -2), 0.8).box('brown', 7, 19, -2, 3, 2, 2, 0.5)


def _crowd(s, k):
    import random

    R = random.Random(k)
    for z, y0, n in ((-11, 5, 4), (-5, 0, 3)):
        for i in range(n):
            x = -12 + i * 24 / (n - 1) + R.uniform(-1, 1)
            h = y0 + R.uniform(8, 11)
            c = R.choice(('red', 'blue', 'green', 'yellow', 'orange', 'magenta', 'white', 'teal', 'lime', 'purple'))
            s.cap(c, (x, y0, z), (x, h, z), 3.2).sph(
                R.choice(('skin', 'skin2', 'skin3', 'skin4')), x, h + 5, z, 3.3
            ).ell(R.choice(('brown', 'black', 'gold', 'rust', 'tan', 'grey', 'red')), x, h + 7, z - 0.8, 3.6, 2.4, 3.4)


for _k in (1, 2, 3):
    obj(2, 1, 24, 1, name='crowd%d' % _k)(lambda s, k=_k: _crowd(s, k))


@obj(5, 3, 52, 4, door=2)
def ghosthouse(s):  # the Haunted Mine ride
    s.box('purple', 0, 19, -24, 37, 19, 20, 0.6).box('dark', 0, 40, -24, 39, 2.4, 22, 0.6).box(
        'black', 0, 10, -3.6, 9, 11, 1.4, 1
    ).box('black', 0, 44, -4, 24, 7, 1.4, 1).box('lime', 0, 44, -2.4, 21, 1, 0.5, 0.2)
    for x in (-24, 24):
        s.ell('white', x, 24, -3, 7, 9, 2).ell('black', x - 2.4, 26, -1, 1.4, 2, 0.8).ell(
            'black', x + 2.4, 26, -1, 1.4, 2, 0.8
        ).ell('black', x, 20, -1, 1.6, 2.4, 0.8).box('white', x, 14, -3, 7, 3, 1.6, 1)
    for x in (-14, -5, 5, 14):
        s.cap('white', (x, 40, -2), (x, 33, -2), 2, 0.5)


@obj(2, 2, 66, 8)
def bigtap(s):  # the Big Tap, pride of nowhere in particular
    s.box('sand', 0, 2, -15, 15, 2, 13, 1).cyl('silver', (0, 3, -16), (0, 40, -16), 6.5, rd=1).cap(
        'silver', (0, 38, -16), (17, 38, -12), 6.4
    ).cap('silver', (17, 38, -12), (17, 26, -10), 6, 5.4).cyl('grey', (17, 23, -10), (17, 26, -10), 6.6, rd=0.6)
    s.cyl('silver', (0, 42, -16), (0, 52, -16), 3, rd=0.5).cap('red', (-11, 54, -16), (11, 54, -16), 3).cap(
        'red', (0, 54, -24), (0, 54, -8), 3
    ).sph('gold', 0, 56, -16, 3)


@obj(1, 1, 62, 8)
def pole(s):  # telegraph pole
    s.cyl('wood', (0, 0, -8), (0, 58, -8), 2, 1.5, 0.4).box('wood', 0, 50, -7.4, 11, 1.3, 1.3, 0.3).box(
        'wood', 0, 42, -7.4, 8, 1.1, 1.1, 0.3
    )
    [s.cyl('white', (x, 51, -7.4), (x, 55, -7.4), 1.3, rd=0.3) for x in (-9, -3.5, 3.5, 9)]


@obj(2, 1, 30, 4)
def well(s):
    s.cyl('rock', (0, 0, -9), (0, 11, -9), 12, 12, 1).cyl('black', (0, 10.4, -9), (0, 11.4, -9), 9, rd=0.1).cap(
        'wood', (-12, 0, -9), (-12, 27, -9), 1.4
    ).cap('wood', (12, 0, -9), (12, 27, -9), 1.4).pri(
        'rust', [(-9, 0), (0, 7), (9, 0)], 15, (0, 26, -9), (0, 90, 0), rd=0.4
    ).cap(
        'wood', (-12, 21, -9), (12, 21, -9), 1
    )


@obj(2, 2, 118, 2)
def mast(s):  # the nurse's old radio mast
    P = [(-9, -6), (9, -6), (0, -24)]
    for x, z in P:
        s.cap('red', (x, 0, z), (x * 0.1, 108, -13), 1.3, 0.8)
    for i, y in enumerate(range(8, 104, 12)):
        k = 1 - y / 118
        Q = [(x * k, z * k - 13 * (1 - k)) for x, z in P]
        for (a, b), (c, d) in zip(Q, Q[1:] + Q[:1]):
            s.cap('white' if i % 2 else 'red', (a, y, b), (c, y + 6, d), 0.8)
    s.sph('glowr', 0, 110, -13, 3).box('steel', 0, 5, -14, 6, 5, 4, 0.6)


def _gnome(s, hat, top):
    s.ell(top, 0, 5, -8, 4.6, 5.4, 4).sph('skin', 0, 11.4, -7.4, 3.1).ell('white', 0, 9, -5.6, 3.2, 3.6, 2).cyl(
        hat, (0, 12.6, -8), (0, 23, -9.5), 4, 0.4, 0.3
    ).box('dark', -2, 1, -6.4, 1.6, 1, 2, 0.3).box('dark', 2, 1, -6.4, 1.6, 1, 2, 0.3)
    return s


@obj(1, 1, 24, 2)
def gnome(s):
    _gnome(s, 'red', 'blue').cap('wood', (6, 1, -6), (6, 17, -6), 0.8).box('silver', 6, 2.4, -6, 2.4, 2, 0.8, 0.3)


@obj(1, 1, 24, 2)
def gnomeb(s):
    _gnome(s, 'teal', 'orange').cap('wood', (4, 7, -5), (8, 19, -4), 0.7)


@obj(1, 1, 24, 2)
def gnomes(s):
    _gnome(s, 'navy', 'dark').box('red', 0, 6.4, -3.7, 0.8, 2.6, 0.6, 0.2).box(
        'white', -5.4, 6, -4.4, 2.2, 2.8, 0.7, 0.2
    )


@obj(2, 2, 26, 3)
def mound(s):
    s.cyl('tan', (0, 0, -15), (0, 20, -16), 15.5, 1.5, 2).sph('cream', 5, 4, -5, 2.4).sph('sand', -8, 5, -5, 2.6).sph(
        'cream', -2, 11, -8, 2
    ).sph('tan', 9, 3, -9, 3)


@obj(1, 1, 26, 2)
def vent(s):
    s.cyl('silver', (0, 0, -8), (0, 17, -8), 3.2, rd=0.4).cap('silver', (0, 18, -8), (0, 18, -3), 3.3).sph(
        'black', 0, 18, -0.6, 2.2
    ).cyl('steel', (0, 0, -8), (0, 2, -8), 5, rd=0.5)


@obj(2, 1, 20, 2)
def cart(s):
    s.box('rust', 0, 8, -8, 12, 5, 6.4, 1).box('black', 0, 12.4, -8, 10.4, 1, 5, 0.2)
    [s.cyl('steel', (x, 3, -2), (x, 3, -0.8), 3, rd=0.3) for x in (-7, 7)]
    [
        s.sph(c, x, 13, z, r)
        for x, z, r, c in ((-6, -9, 3, 'sand'), (0, -7, 3.4, 'glowc'), (5, -9, 3, 'tan'), (8, -6, 2, 'magenta'))
    ]


@obj(2, 1, 32, 3)
def tagboard(s):
    s.cap('wood', (-13, 0, -7), (-13, 28, -7), 1.4).cap('wood', (13, 0, -7), (13, 28, -7), 1.4).box(
        'green', 0, 19, -6.4, 13, 9, 1, 0.4
    ).box('wood', 0, 29, -6.4, 14.4, 1.4, 2, 0.3)
    [
        s.sph('gold', -9 + i * 4.5, 23 - j * 5, -5, 1.35)
        for j in range(3)
        for i in range(5)
        if (i, j) not in ((1, 1), (3, 2), (4, 1))
    ]


@obj(3, 3, 44, 5)
def drillrig(s):
    s.box('white', 0, 20, -28, 17, 12, 14, 2).box('navy', 0, 10, -28, 19, 5, 16, 1.5).box(
        'cyan', 0, 27, -13.4, 10, 3.4, 1, 0.4
    )
    [s.box('dark', x, 5, -26, 5, 5, 18, 2) for x in (-17, 17)]
    s.cyl('steel', (0, 15, -14), (0, 11, 2), 11, 0.6, 0.4)
    [s.tor('silver', 0, 14.4 - i * 1.1, -12 + i * 4.4, 9 - i * 2.6, 1, (72, 0, 0)) for i in range(3)]
    s.sph('glowr', -12, 34, -22, 2).sph('glowr', 12, 34, -22, 2)


def _chime(s, c, h, r):
    s.cyl('rock', (0, 0, -8), (0, 3, -8), 7.5, 6, 1).cyl(c, (0, 2, -8), (0, h, -8), r, r * 0.35, 0.1)


@obj(1, 1, 42, 2)
def chime1(s):
    _chime(s, 'glowc', 38, 5.6)


@obj(1, 1, 34, 2)
def chime2(s):
    _chime(s, 'glowg', 29, 4.8)


@obj(1, 1, 26, 2)
def chime3(s):
    _chime(s, 'gold', 21, 4)


@obj(1, 1, 20, 2)
def chime4(s):
    _chime(s, 'magenta', 14, 3.2)


@obj(3, 2, 22, 4)
def hollow(s):  # where the Opalheart used to sit
    s.cyl('purple', (0, 0, -14), (0, 10, -14), 21, 17, 2).cyl('glowc', (0, 9.6, -14), (0, 10.6, -14), 13.5, rd=0.1).cyl(
        'black', (0, 10, -14), (0, 11, -14), 10, rd=0.1
    )
    [
        s.cyl(c, (x, 2, z), (x * 1.25, h, z + 1), 3, 0.5, 0.1)
        for x, z, h, c in (
            (-19, -8, 17, 'magenta'),
            (19, -9, 15, 'glowc'),
            (-15, -3, 11, 'glowc'),
            (15, -3, 12, 'purple'),
        )
    ]


FONT35 = {'S': '111100111001111', 'O': '111101101101111', 'R': '110101110101101', 'Y': '101101010010010'}


@obj(4, 3, 78, 8)
def bigduck(s):  # three metres of extinct bird
    for x in (-10, 10):
        s.cap('gold', (x, 2, -18), (x, 20, -22), 3.4, 4.2).box('gold', x, 1.6, -13, 5, 1.6, 7, 1)
    s.ell('brown', 0, 32, -24, 25, 17, 17).ell('tan', 0, 28, -13, 17, 12, 8)
    [s.ell('wood', x, 34, -20, 6, 13, 14) for x in (-22, 22)]
    [s.cap('tan', (i * 7 - 10, 44, -38), (i * 9 - 14, 54, -44), 3.4, 1.4) for i in range(4)]
    s.cap('brown', (0, 42, -18), (0, 62, -13), 8.4, 7).ell('brown', 0, 66, -12, 11, 9.6, 10).tor(
        'steel', 0, 48, -15, 8.6, 1.8, (76, 0, 0)
    ).ell('gold', 0, 62, -1, 8.4, 5, 9).box('orange', 0, 59, -1, 7.4, 1, 8, 0.8)
    for x in (-5.6, 5.6):
        s.sph('white', x, 70, -4, 3).sph('black', x, 70, -1.8, 1.7).cap(
            'wood', (x - 2.6 * (1 if x > 0 else -1), 72, -1.4), (x + 3 * (1 if x > 0 else -1), 75, -2.4), 1.2
        )


@obj(1, 1, 22, 2)
def campfire(s):
    for a in range(0, 360, 60):
        s.cap('wood', (7 * math.cos(math.radians(a)), 1.4, -8 + 6 * math.sin(math.radians(a))), (0, 4, -8), 1.5)
    s.cap('orange', (0, 3, -8), (0, 14, -8), 5, 1).cap('yellow', (0, 3, -6), (0, 10, -6), 3.2, 0.7).cap(
        'orange', (-4, 3, -8), (-5, 10, -8), 2.4, 0.5
    ).cap('orange', (4, 3, -8), (5.4, 11, -8), 2.4, 0.5)


@obj(2, 1, 12, 3)
def swag(s):
    s.box('green', 0, 3, -8, 14, 2.8, 6.4, 2).box('cream', -9, 5.6, -8, 4, 1.6, 5, 1.2).box(
        'sand', 3, 5.4, -8, 9.4, 1, 6.6, 0.8
    )


@obj(3, 2, 26, 4)
def dinghy(s):
    s.pri('coral', [(-22, 15), (23, 15), (17, 2), (-19, 2)], 9, (0, 0, -14), rd=1).box(
        'tan', 0, 14.6, -14, 19, 1.2, 7, 0.4
    ).box('wood', -7, 15.4, -14, 2, 1, 8, 0.3).box('wood', 7, 15.4, -14, 2, 1, 8, 0.3).cap(
        'tan', (-14, 16, -8), (15, 21, -6), 0.9
    ).box(
        'tan', 15, 21, -6, 4, 0.6, 1.6, 0.4
    )
    for x in (-15, 15):
        s.box('wood', x, 1.6, -14, 2, 1.6, 8, 0.3)
    for i, c in enumerate('SORRY'):
        for k, b in enumerate(FONT35[c]):
            if b == '1':
                s.box('yellow', -11 + i * 5 + k % 3 * 1.1, 11.4 - k // 3 * 1.25, -4.7, 0.62, 0.7, 0.5, 0.05)


@obj(6, 3, 44, 6, door=2)
def woolshed(s):
    house(s, 'silver', 'rust', 6, 3, 2, ver=False, rise=20, hgt=24)
    s.box('wood', 20, 9, -5.4, 12, 9, 1, 0.3)
    [s.box('tan', 10 + i * 4, 9, -4.6, 0.5, 8.6, 0.5, 0.1) for i in range(6)]


@obj(1, 1, 52, 3)
def searchlight(s):
    s.cyl('steel', (0, 0, -8), (0, 40, -8), 2, 1.2, 0.3)
    [s.cap('grey', (-4, 6 + i * 9, -8), (4, 11 + i * 9, -8), 0.6) for i in range(4)]
    s.cyl('dark', (0, 43, -10), (0, 43, -4), 6.4, rd=0.6).cyl('glowc', (0, 43, -4), (0, 43, -3), 5.2, rd=0.2)


@obj(1, 1, 18, 2)
def campchair(s):
    s.box('blue', 0, 8, -7, 6, 0.8, 5, 0.4).box('blue', 0, 13, -11, 6, 4.4, 0.8, 0.4)
    [s.cap('steel', (x, 0, z), (x, 9, z), 0.7) for x in (-6, 6) for z in (-3, -11)]


def speaker(s, lamp):
    s.box('dark', 0, 20, -8, 7.4, 20, 6, 1).cyl('black', (0, 10, -3), (0, 10, -1.4), 5.4, rd=0.4).cyl(
        'grey', (0, 10, -2), (0, 10, -1), 2.2, rd=0.3
    ).cyl('black', (0, 24, -3), (0, 24, -1.4), 5.4, rd=0.4).cyl('grey', (0, 24, -2), (0, 24, -1), 2.2, rd=0.3).box(
        'steel', 0, 35, -2, 4.6, 2.4, 0.8, 0.3
    ).sph(
        lamp, 0, 35, -1, 1.9
    )


for _n, _c in (('spk1', 'red'), ('spk2', 'yellow'), ('spk3', 'glowc'), ('spk4', 'lime')):
    obj(1, 1, 42, 2, name=_n)(lambda s, c=_c: speaker(s, c))


@obj(1, 1, 18, 2)
def bucket(s):
    s.cyl('steel', (0, 1, -8), (0, 12, -8), 4.6, 6.4, 0.5).cyl('dark', (0, 11, -8), (0, 12.6, -8), 5.4, rd=0.3).tor(
        'silver', 0, 12, -8, 6.3, 0.7
    ).tor('silver', 0, 13, -8, 6, 0.6, (60, 0, 0)).box('silver', 2, 6, -2.4, 1.6, 2.2, 0.7, 0.3)


@obj(2, 1, 40, 4)
def wheel_lock(s):
    s.box('steel', 0, 16, -9, 15, 16, 5, 1).box('navy', 0, 30, -4, 12, 1.6, 0.8, 0.3).tor(
        'red', 0, 16, -2, 10, 1.9, (90, 0, 0)
    ).cyl('gold', (0, 16, -4), (0, 16, 0), 3, rd=0.5)
    [
        s.cap('red', (-9 * math.cos(a), 16 - 9 * math.sin(a), -2), (9 * math.cos(a), 16 + 9 * math.sin(a), -2), 1.1)
        for a in (0, 1.05, 2.1)
    ]


@obj(5, 3, 96, 10, name='stillwater')
def stillwater(s):
    s.box('steel', 0, 6, -22, 38, 6, 20, 2).box('gold', 0, 12, -3.4, 36, 1, 1.4, 0.4).cyl(
        'steel', (0, 10, -22), (0, 54, -22), 21, rd=2
    ).cyl('navy', (0, 18, -22), (0, 24, -22), 21.8, rd=0.6).cyl('navy', (0, 44, -22), (0, 49, -22), 21.8, rd=0.6).ell(
        'steel', 0, 54, -22, 20, 10, 18
    )
    s.cyl('dark', (0, 35, -5), (0, 35, -0.6), 10.4, 9.4, 0.8).sph('glowr', 0, 35, -3, 7.2).cyl(
        'silver', (0, 62, -22), (0, 72, -22), 4.4, rd=0.6
    ).cap('red', (-14, 75, -22), (14, 75, -22), 3.6).cap('red', (0, 75, -32), (0, 75, -12), 3.6).sph(
        'gold', 0, 77, -21, 3.8
    )
    for x in (-30, 30):
        s.cyl('gold', (x, 10, -22), (x, 74, -26), 5, rd=0.6).tor('steel', x, 30, -23, 5.4, 1.5).tor(
            'steel', x, 54, -25, 5.4, 1.5
        ).cap('gold', (x, 24, -18), (x * 0.6, 24, -12), 3.4)
        s.cyl('dark', (x * 0.88, 4, -2.6), (x * 0.88, 4, -1), 3, rd=0.3)


@obj(1, 1, 30, 2)
def urn(s):
    s.cyl('silver', (0, 3, -8), (0, 20, -8), 7, rd=0.8).cyl('steel', (0, 0, -8), (0, 4, -8), 6, rd=0.5).cyl(
        'silver', (0, 20, -8), (0, 24, -8), 6, 2, 0.5
    ).sph('black', 0, 26, -8, 1.6).cap('gold', (0, 7, -1), (0, 7, 1.6), 1.2).box('red', 0, 13, -1, 3.4, 2.4, 0.6, 0.2)
    [s.cap('black', (x, 12, -8), (x * 1.3, 17, -8), 1) for x in (-7, 7)]


@obj(1, 1, 14, 2)
def eski(s):
    s.box('blue', 0, 4.4, -8, 7, 4.4, 5, 0.8).box('white', 0, 9.6, -8, 7.2, 1.4, 5.2, 0.6).cap(
        'white', (-5, 11, -3), (5, 11, -3), 0.6
    )


@obj(1, 1, 18, 2)
def egg(s):
    s.ell('cream', 0, 8, -8, 6.4, 8, 6.4)
    [s.sph('sand', x, y, -2.4 - abs(x) * 0.3, 1.1) for x, y in ((-3, 6), (2, 9), (3, 4), (-1, 12))]
    s.cyl('navy', (0, 14, -8), (0, 17, -8), 5, rd=0.6).box('navy', 0, 14.2, -3, 4, 0.5, 2.6, 0.3)


@obj(1, 1, 26, 1)
def iceblock(s):
    s.box('glowc', 0, 11, -8, 7.6, 11, 7.4, 1.6).box('white', -3, 15, -1, 1.2, 4, 0.8, 0.3).box(
        'white', 2.4, 8, -1, 0.9, 2.6, 0.8, 0.3
    )


@obj(1, 1, 30, 3)
def snowman(s):
    s.sph('snow', 0, 6, -8, 6.8).sph('snow', 0, 16, -8, 5).sph('snow', 0, 24, -8, 3.9).cap(
        'orange', (0, 24, -5), (0, 23.6, -0.6), 1, 0.3
    ).sph('black', -1.6, 25.6, -4.4, 0.8).sph('black', 1.6, 25.6, -4.4, 0.8).cap(
        'wood', (-4, 17, -8), (-10, 21, -7), 0.7
    ).cap(
        'wood', (4, 17, -8), (10, 20, -7), 0.7
    ).sph(
        'glowc', 0, 16, -3.4, 1.7
    ).cyl(
        'navy', (0, 27, -8), (0, 31, -8), 3, rd=0.3
    ).cyl(
        'navy', (0, 27, -8), (0, 27.8, -8), 4.8, rd=0.2
    )


@obj(2, 1, 44, 8)
def umbrella(s):
    s.cap('white', (0, 0, -8), (0, 34, -8), 0.9)
    for i in range(8):
        a = i * math.pi / 4
        s.pri(
            'red' if i % 2 else 'white', [(0, 0), (16, -6), (15, -5)], 11, (0, 39, -8), (0, math.degrees(a), 0), rd=0.2
        )
    s.cyl('red', (0, 31, -8), (0, 40, -8), 17, 1, 0.4).cyl('white', (0, 32.2, -8), (0, 40.4, -8), 11, 0.8, 0.4).cyl(
        'red', (0, 36, -8), (0, 41, -8), 5.6, 0.6, 0.3
    )


@obj(2, 1, 20, 2)
def ingots(s):
    s.box('steel', 0, 3, -8, 14, 1.4, 6, 0.5)
    [s.cyl('dark', (x, 1.6, -3), (x, 1.6, -2), 1.6, rd=0.2) for x in (-10, 10)]
    [
        s.box('glowc' if (i + j) % 3 else 'silver', -9 + i * 6 + j * 3, 6.4 + j * 4, -8, 2.7, 1.8, 4.6, 0.6)
        for j in range(3)
        for i in range(4 - j)
    ]


@obj(5, 2, 50, 6)
def gondola(s):  # a prop, from season four
    s.ell('black', 0, 7, -14, 37, 7, 9.5).ell('wood', 0, 12, -14, 31, 4, 7.4).cap(
        'black', (-34, 9, -14), (-41, 27, -14), 2.6, 1.6
    ).cap('gold', (-41, 27, -14), (-37, 34, -14), 1.8, 0.8).cap('black', (34, 9, -14), (39, 20, -14), 2.6, 1.8).box(
        'red', 8, 13, -14, 8, 2.4, 5, 0.8
    ).box(
        'red', 17, 17, -14, 1.6, 5, 5, 0.6
    ).sph(
        'gold', -39, 31, -12, 1.6
    ).cap(
        'wood', (26, 4, -4), (33, 46, -9), 0.9
    )


@obj(3, 2, 30, 4)
def snowcat(s):
    s.box('orange', 0, 15, -14, 18, 7, 11, 2).box('cyan', 9, 19, -14, 9.6, 4, 11.4, 0.6).box(
        'orange', 9, 24, -14, 10, 1.4, 11.6, 0.5
    ).box('dark', 0, 5, -5, 21, 5, 4, 3).box('dark', 0, 5, -23, 21, 5, 4, 3).sph('glowr', -17, 17, -5, 1.6)
    [s.cyl('grey', (x, 5, -1.4), (x, 5, -0.4), 3, rd=0.3) for x in (-14, -5, 4, 13)]


@obj(1, 1, 22, 2)
def valve(s):
    s.cyl('steel', (0, 0, -8), (0, 12, -8), 3, rd=0.5).cap('steel', (-8, 5, -8), (8, 5, -8), 2).tor(
        'red', 0, 14, -4, 5, 1.2, (0, 0, 0)
    ).cap('red', (-4, 14, -4), (4, 14, -4), 0.8).cap('red', (0, 10, -4), (0, 18, -4), 0.8)


@obj(4, 3, 40, 6)
def harvester(s):  # Halcyon's tree harvester
    s.box('dark', -15, 6, -22, 7, 6, 21, 3).box('dark', 15, 6, -22, 7, 6, 21, 3).box(
        'orange', 0, 18, -24, 20, 8, 17, 1.5
    ).box('white', 5, 32, -28, 10, 8, 10, 1).box('sky', 5, 33, -17.6, 8, 5, 0.8, 0.3).box(
        'black', 0, 13, -6.6, 19, 1.4, 0.8, 0.2
    )
    s.cap('steel', (-13, 24, -22), (-20, 46, -12), 3, 2.4).cap('steel', (-20, 46, -12), (-22, 20, 0), 2.4, 2).cyl(
        'silver', (-23.4, 16, 1), (-20.6, 16, 1), 9, rd=0.3
    ).sph('glowr', 5, 42, -28, 2)


@obj(5, 3, 46, 6, door=2)
def chalet(s):
    s.box('wood', 0, 13, -25, 36, 13, 19, 0.4)
    for i in range(5):
        s.cap('wood', (-37, 3 + i * 5.4, -6), (37, 3 + i * 5.4, -6), 1.9)
    window(s, -24, 14, -5, 5, 5)
    window(s, 24, 14, -5, 5, 5, gl='yellow')
    doorway(s, 0, -5)
    s.pri('snow', [(-46, 20), (0, 58), (46, 20), (46, 27), (0, 66), (-46, 27)], 24, (0, 0, -25), rd=1.4).pri(
        'tan', [(-34, 25), (0, 54), (34, 25)], 21, (0, 0, -26), rd=0.3
    )
    window(s, 0, 36, -4.6, 5, 5, gl='yellow')


@obj(3, 2, 16, 4, door=1)
def dugout(s):
    s.ell('earth', 0, 6, -15, 24, 20, 14).box('wood', 0, 13, -4, 11, 14, 5, 0.6, op=0).box(
        'black', 0, 11, 0.4, 7.6, 12, 1.6, 0.3
    ).box('tan', 0, 26, -1, 13, 2, 4, 0.5)


@obj(3, 3, 78, 6)
def headframe(s):
    for x, z in ((-19, -6), (19, -6), (-19, -40), (19, -40)):
        s.cap('wood', (x, 0, z), (x * 0.4, 64, -23), 2, 1.5)
    for y in (16, 34, 50):
        k = 1 - y / 106
        s.box('wood', 0, y, -23 + 17 * k, 19 * k, 1.2, 1.2, 0.2)
    s.tor('steel', 0, 70, -20, 9, 1.6, (90, 0, 0)).box('dark', 0, 8, -23, 10, 8, 10, 0.6).cap(
        'dark', (0, 64, -23), (0, 14, -23), 0.7
    )


@obj(7, 4, 118, 20, door=3, name='dish')
def dish(s):
    s.cyl('white', (0, 0, -32), (0, 34, -32), 27, 19, 1).cyl('silver', (0, 34, -32), (0, 44, -32), 13, 10, 0.5)
    with s.at(0, 74, -28, rx=-28):
        s.sph('white', 0, 40, 0, 62).sph('silver', 0, 45, 0, 62, op=2).box('silver', 0, 62, 0, 90, 50, 90, 0, op=2)
        [s.cap('steel', (34 * math.cos(a), 8, 34 * math.sin(a)), (0, 42, 0), 1, 0.8) for a in (0.5, 2.6, 4.7)]
        s.cyl('red', (0, 40, 0), (0, 47, 0), 4, rd=0.6)
    doorway(s, 0, -4.6, 'steel')


@obj(4, 3, 40, 6, door=1)
def igashed(s):
    house(s, 'steel', 'silver', 4, 3, 1, ver=False, rise=10)


@obj(4, 2, 30, 4)
def container(s):
    s.box('orange', 0, 12, -14, 30, 12, 12, 0.5)
    for i in range(11):
        s.box('orange', -27 + i * 5.4, 12, -1.8, 0.9, 11, 0.7, 0.2)


@obj(3, 3, 70, 4)
def silo(s):
    s.cyl('silver', (0, 0, -23), (0, 62, -23), 20, rd=0.5).ell('steel', 0, 62, -23, 20, 12, 20)
    [s.tor('steel', 0, y, -23, 20, 0.8) for y in range(8, 62, 9)]


@obj(3, 2, 40, 4)
def statue(s):
    s.box('sand', 0, 6, -15, 18, 6, 13, 1).box('sand', 0, 15, -15, 12, 4, 9, 0.8).cap(
        'copper', (-3, 19, -15), (-2, 34, -15), 4, 5
    ).cap('copper', (4, 19, -15), (2, 32, -15), 4).sph('copper', 0, 43, -15, 6.4).cap(
        'copper', (-4, 36, -14), (-12, 46, -12), 2.4, 2
    ).cyl(
        'copper', (-7.4, 46, -15), (7.4, 46, -15), 2, rd=0.4
    ).sph(
        'glowc', -13, 49, -12, 3
    )


@obj(3, 3, 18, 2)
def fountain(s):
    s.cyl('sand', (0, 0, -24), (0, 7, -24), 22, rd=1).cyl('water', (0, 5, -24), (0, 7.6, -24), 18.6, rd=0.2).cyl(
        'sand', (0, 4, -24), (0, 20, -24), 4, 3, 0.5
    ).ell('sand', 0, 20, -24, 9, 3, 9).ell('water', 0, 22, -24, 7, 2, 7).sph('water', 0, 26, -24, 3)


@obj(3, 2, 40, 6)
def stage(s):
    s.box('wood', 0, 4, -15, 23, 4, 14, 0.5).box('red', 0, 22, -27, 23, 18, 1.6, 0.4)
    for i in range(9):
        s.cap('red', (-22 + i * 5.5, 5, -25), (-22 + i * 5.5, 38, -25), 1.9)
    for x in (-22, 22):
        s.cyl('gold', (x, 6, -3), (x, 42, -3), 1.5, rd=0.3)
    s.box('gold', 0, 42, -3, 24, 2.6, 2, 0.8)


@obj(1, 1, 10, 2)
def sheep(s):
    s.ell('cream', 0, 8, -8, 6.6, 5, 5)
    blob(s, 'cream', [(-3, 9, -6, 4), (3, 10, -7, 4), (0, 11, -9, 4)], 1)
    s.ell('dark', 6, 9, -5, 3, 3, 2.6)
    [s.cyl('dark', (x, 0, -6), (x, 5, -6), 1, rd=0.2) for x in (-3.4, 3)]


# ---- interiors ----
@obj(2, 2, 10, 2)
def bed(s):
    s.box('wood', 0, 4, -15, 13, 4, 14.6, 0.6).box('blue', 0, 8.4, -10, 12.4, 2, 9.6, 1).box(
        'white', 0, 8.6, -24, 11, 2, 4.6, 1.4
    ).box('wood', 0, 8, -29, 13.4, 8, 1.2, 0.5)


@obj(2, 1, 10, 2)
def table(s):
    s.box('wood', 0, 9.6, -8, 14.6, 1.3, 7.4, 0.4)
    [s.cyl('wood', (x, 0, z), (x, 9, z), 1.3, rd=0.2) for x in (-12, 12) for z in (-3, -13)]
    s.cyl('white', (-5, 11, -8), (-5, 12, -8), 3.4, rd=0.3).sph('red', -5, 13, -8, 1.8).cyl(
        'cream', (6, 11, -7), (6, 14.5, -7), 1.7, rd=0.3
    )


@obj(1, 1, 8, 2)
def chair(s):
    s.box('tan', 0, 6, -7, 5, 1, 4.6, 0.4).box('tan', 0, 11, -11, 5, 4.6, 0.9, 0.4).box(
        'wood', -3.6, 3, -4, 0.8, 3, 0.8, 0.1
    ).box('wood', 3.6, 3, -4, 0.8, 3, 0.8, 0.1)


@obj(2, 1, 20, 2)
def shelf(s):
    s.box('wood', 0, 14, -9, 15, 14, 5.6, 0.4).box('dark', 0, 14, -3.8, 13.2, 12.4, 1, 0.1)
    R = random.Random(5)
    for r in range(3):
        s.box('wood', 0, 1.6 + r * 8.8, -3.4, 13.6, 0.7, 1.2, 0.1)
        x = -12.4
        while x < 11.6:
            w = R.uniform(0.9, 1.5)
            h = R.uniform(2.4, 3.3)
            s.box(
                R.choice(['red', 'blue', 'green', 'gold', 'purple', 'cream', 'teal']),
                x + w,
                2.6 + r * 8.8 + h,
                -3,
                w,
                h,
                0.9,
                0.2,
            )
            x += 2 * w + 0.2


@obj(1, 1, 20, 2)
def fridge(s):
    s.box('white', 0, 14, -8.5, 6.8, 14, 6.4, 1).box('silver', 0, 18, -1.9, 6, 0.4, 0.5, 0.1).box(
        'grey', 4.4, 22, -1.6, 0.6, 2.4, 0.6, 0.2
    ).box('grey', 4.4, 11, -1.6, 0.6, 4, 0.6, 0.2).box('red', -2, 23, -1.9, 1.2, 1.2, 0.4, 0.2)


@obj(2, 1, 12, 2)
def stove(s):
    s.box('silver', 0, 7.4, -8, 15, 7.4, 7, 0.5).box('dark', -7, 15, -8, 6, 0.5, 5, 0.2).tor(
        'red', -9.6, 15.6, -7, 1.6, 0.5
    ).tor('red', -4.6, 15.6, -9, 1.6, 0.5).box('black', -7, 6, -0.9, 5, 3.6, 0.5, 0.3).ell(
        'steel', 7, 15, -8, 5, 1.2, 4
    ).cap(
        'steel', (7, 15, -13), (7, 20, -11), 0.8
    )


@obj(2, 1, 10, 2)
def sofa(s):
    s.box('teal', 0, 5, -7, 15, 4.6, 6, 2).box('teal', 0, 11, -12, 15, 6, 2.8, 2).box(
        'teal', -13, 8, -7, 2.4, 4, 6, 1.8
    ).box('teal', 13, 8, -7, 2.4, 4, 6, 1.8).box('yellow', 6, 11, -8, 3, 3, 1.4, 1)


@obj(2, 1, 18, 2)
def tv(s):
    s.box('wood', 0, 4, -9, 14, 4, 5.4, 0.4).box('dark', 0, 16, -9, 12, 7.6, 1.6, 0.6).box(
        'sky', 0, 16, -7.4, 10.6, 6.2, 0.5, 0.2
    ).sph('yellow', -4, 18, -7.2, 1.8).box('grass', 0, 12, -7, 10.4, 1.8, 0.4, 0.1)


@obj(1, 1, 16, 4)
def plant(s):
    s.cyl('rust', (0, 0, -8), (0, 7, -8), 3.6, 5, 0.5)
    [
        s.cap(
            'green',
            (0, 7, -8),
            (8 * math.cos(math.radians(a)), 17 + 3 * math.sin(a), -8 + 6 * math.sin(math.radians(a))),
            1.4,
            1.1,
        )
        for a in range(0, 360, 45)
    ]
    s.sph('green', 0, 13, -8, 4)


@obj(1, 1, 10, 0)
def counter(s):
    s.box('wood', 0, 6, -8, 8, 6, 7, 0.1).box('cream', 0, 12.4, -8, 8.2, 1, 7.8, 0.2)


@obj(2, 1, 16, 2)
def desk(s):
    s.box('tan', 0, 9, -8, 15, 1.1, 7.4, 0.3).box('wood', -11, 4, -8, 3.6, 4.4, 6.6, 0.3).box(
        'wood', 11, 4, -8, 3.6, 4.4, 6.6, 0.3
    ).box('dark', 0, 17, -10, 7.6, 5.4, 1.2, 0.6).box('glowc', 0, 17, -8.8, 6.4, 4.2, 0.4, 0.2).box(
        'silver', 0, 10.6, -4, 6, 0.6, 2, 0.2
    )


@obj(2, 1, 30, 2)
def rack(s):
    s.box('dark', 0, 18, -8, 14.6, 18, 6.4, 0.6)
    for r in range(6):
        s.box('black', 0, 5 + r * 5.6, -1.6, 13, 2, 0.6, 0.2)
        for c in range(6):
            s.sph(('glowg', 'glowc', 'glowr')[(r * 7 + c * 5) % 3], -10 + c * 4, 5 + r * 5.6, -0.9, 0.85)


@obj(1, 1, 32, 2)
def tube(s):
    s.cyl('steel', (0, 0, -8), (0, 5, -8), 7.4, 6.6, 0.6).cyl('cyan', (0, 5, -8), (0, 30, -8), 5.8, rd=0.5).cyl(
        'steel', (0, 30, -8), (0, 35, -8), 6.6, 7.2, 0.6
    ).sph('glowc', 0, 17, -3.4, 3)


@obj(2, 2, 30, 2)
def machine(s):
    s.box('steel', 0, 14, -15, 14.6, 14, 13, 1).cyl('silver', (-7, 28, -16), (-7, 40, -16), 4, rd=0.6).box(
        'dark', 3, 17, -1.6, 9, 6, 0.8, 0.4
    ).box('glowg', 3, 18.6, -0.8, 7.4, 3, 0.4, 0.2).cyl('red', (-9, 9, -2), (-9, 9, -0.4), 2.6, rd=0.4).cyl(
        'yellow', (-2, 7, -2), (-2, 7, -0.4), 2, rd=0.4
    ).cap(
        'copper', (8, 28, -12), (13, 22, -3), 1.6
    )


@obj(1, 1, 14, 2)
def lever(s):
    s.box('steel', 0, 4, -8, 5, 4, 4.4, 0.8).cap('silver', (0, 7, -8), (-5, 17, -7), 1.1).sph('red', -5, 18, -7, 2.6)


@obj(1, 1, 14, 2)
def lever_on(s):
    s.box('steel', 0, 4, -8, 5, 4, 4.4, 0.8).cap('silver', (0, 7, -8), (5, 17, -7), 1.1).sph('glowg', 5, 18, -7, 2.6)


@obj(2, 1, 20, 2)
def workbench(s):
    s.box('wood', 0, 9, -8, 15, 1.4, 7.4, 0.3).box('wood', -12, 4, -8, 1.6, 4.4, 6, 0.2).box(
        'wood', 12, 4, -8, 1.6, 4.4, 6, 0.2
    ).box('tan', 0, 22, -14, 15, 8, 0.8, 0.2).cap('steel', (-9, 18, -12.6), (-9, 27, -12.6), 1, 1.4).cap(
        'red', (-2, 18, -12.6), (-2, 23, -12.6), 1.2
    ).cap(
        'silver', (-2, 23, -12.6), (-2, 28, -12.6), 0.7
    ).tor(
        'steel', 7, 23, -12.6, 3, 0.9, (90, 0, 0)
    ).box(
        'teal', 6, 13, -7, 4, 2.6, 3, 0.8
    )


@obj(1, 1, 16, 2)
def display(s):
    s.box('wood', 0, 5, -8, 7, 5, 6.6, 0.4).box('sky', 0, 14, -8, 6.4, 4.4, 6, 0.4).box(
        'sky', 0, 14, -8, 5.8, 3.8, 9, 0.3, op=2
    ).sph('magenta', 0, 13, -5, 2.8)


@obj(3, 2, 34, 4)
def opalcase(s):
    s.box('dark', 0, 5, -15, 21, 5, 13, 1).ell('steel', 0, 20, -15, 13, 13, 9).ell('glowc', -3, 22, -9, 8, 8, 5).ell(
        'pink', 5, 17, -8, 5, 6, 4
    ).ell('glowg', -6, 15, -8, 3.4, 3.4, 3).box('gold', 0, 6, -1.6, 9, 2, 0.6, 0.2)


@obj(1, 1, 0, 0, solid=False, flat=True)
def mat(s):
    s.box('wood', 0, 0.6, -7, 7.6, 0.6, 5.6, 0.5).box('sand', 0, 1, -7, 6, 0.4, 4.2, 0.3)


@obj(2, 2, 24, 2, door=0)
def stairs(s):
    [s.box('tan' if i % 2 else 'wood', 0, 2 + i * 2.2, -3 - i * 3.9, 14, 2 + i * 2.2, 2, 0.2) for i in range(7)]
    s.box('wood', -15, 12, -15, 1, 12, 14, 0.3).box('wood', 15, 12, -15, 1, 12, 14, 0.3)


@obj(1, 1, 22, 2)
def arcade(s):
    s.box('purple', 0, 15, -9, 6.6, 15, 6, 0.8).box('black', 0, 20, -2.8, 5, 4.4, 0.7, 0.3).box(
        'glowc', 0, 20, -2.2, 4, 3.4, 0.4, 0.1
    ).box('magenta', 0, 27.6, -2.6, 5.6, 1.8, 0.8, 0.3).box('dark', 0, 13, -1.4, 5.6, 1, 2.4, 0.3).sph(
        'red', -2, 14.6, -1, 1
    )


@obj(1, 1, 20, 1, name='stool')
def stool(s):
    s.cyl('red', (0, 8, -8), (0, 10, -8), 4.6, rd=0.6).cyl('silver', (0, 0, -8), (0, 8, -8), 1.1, rd=0.2).cyl(
        'silver', (0, 0, -8), (0, 1.2, -8), 3.4, rd=0.3
    )


@obj(3, 3, 60, 4)
def engine(s):
    s.cyl('dark', (0, 0, -24), (0, 9, -24), 23, 21, 1).cyl('steel', (0, 9, -24), (0, 54, -24), 15, 13, 1).sph(
        'glowc', 0, 34, -14, 9
    ).tor('gold', 0, 34, -13, 10.6, 1.8, (90, 0, 0)).cyl('dark', (0, 54, -24), (0, 62, -24), 17, 12, 1)
    for a in (30, 150, 210, 330):
        q = math.radians(a)
        s.cap(
            'copper', (20 * math.cos(q), 6, -24 + 18 * math.sin(q)), (13 * math.cos(q), 50, -24 + 12 * math.sin(q)), 2.6
        )


@obj(1, 1, 18, 1)
def bollard(s):
    s.cyl('dark', (0, 0, -8), (0, 14, -8), 3, rd=0.6).cyl('glowc', (0, 11, -8), (0, 13, -8), 3.3, rd=0.3)


@obj(1, 1, 26, 1)
def gate(s):
    [s.cyl('glowr', (x, 0, -8), (x, 24, -8), 1.1, rd=0.3) for x in (-5, 0, 5)]
    s.box('dark', 0, 25, -8, 8, 2, 3, 0.6).box('dark', 0, 1, -8, 8, 1.4, 3, 0.4)


@obj(1, 1, 18, 1)
def stalag(s):
    s.cyl('rock', (-1, 0, -8), (-1, 22, -8), 5.6, 0.4, 0.1).cyl('rock', (4, 0, -6), (4, 11, -6), 3.4, 0.3, 0.1)


@obj(1, 1, 16, 2)
def crystal(s):
    [
        s.cyl(c, (x, 0, z), (x * 1.9, h, z), r, 0.5, 0.1)
        for x, z, h, r, c in ((0, -8, 21, 4, 'glowc'), (-4, -6, 13, 3, 'magenta'), (4, -6, 14, 3, 'purple'))
    ]


@obj(3, 2, 24, 4)
def skeleton(s):
    for i in range(8):
        s.sph('cream', -18 + i * 4.6, 11 + 3 * math.sin(i * 0.5), -14, 2.4)
    for i in range(5):
        s.tor('cream', -12 + i * 5, 7, -14, 7.4 - abs(i - 2) * 0.8, 1, (0, 0, 90))
    s.ell('cream', 20, 9, -13, 6.4, 5, 5).sph('black', 21, 11, -8.6, 1.9)


# ---- landmarks and street furniture added for the later chapters ----
@obj(1, 1, 30, 3)
def phone(s):
    s.box('red', 0, 14, -8, 6.6, 14, 6, 0.8).box('red', 0, 29.5, -8, 7.6, 1.8, 7, 0.8).box(
        'sky', 0, 16, -2, 4.6, 8.4, 0.6, 0.2
    ).box('red', 0, 16, -1.3, 0.5, 8.4, 0.4, 0.1).box('red', 0, 18.5, -1.3, 4.6, 0.5, 0.4, 0.1).box(
        'white', 0, 29.6, -0.8, 5, 1, 0.4, 0.1
    )


@obj(3, 2, 44, 4)
def pelican(s):  # the Big Pelican, pride of Pelican Point
    s.box('sand', 0, 4, -15, 20, 4, 13, 1).cyl('yellow', (-5, 6, -15), (-5, 18, -15), 2).cyl(
        'yellow', (5, 6, -15), (5, 18, -15), 2
    )
    s.ell('white', 0, 27, -15, 14, 11, 10).ell('black', 11, 28, -15, 8, 5, 9).cap(
        'white', (-7, 32, -14), (-9, 48, -14), 4.4, 3.6
    ).sph('white', -9, 51, -14, 6)
    s.cap('yellow', (-12, 50, -12), (-27, 41, -10), 2.6, 1.4).ell('red', -18, 42, -11, 8, 5, 3.6).sph(
        'black', -11, 53, -8.6, 1.4
    ).sph('black', -6, 53, -8.6, 1.4)


@obj(3, 1, 30, 4)
def billboard(s):
    s.cyl('steel', (-15, 0, -8), (-15, 18, -8), 1.3).cyl('steel', (15, 0, -8), (15, 18, -8), 1.3).box(
        'white', 0, 26, -8, 22, 10, 1.2, 0.5
    ).box('navy', 0, 26, -6.6, 20, 8.4, 0.5, 0.2).box('glowc', -11, 26, -6, 4, 4, 0.4, 0.2).box(
        'white', 5, 29, -6, 11, 1.1, 0.4, 0.1
    ).box(
        'white', 3, 25.5, -6, 9, 1.1, 0.4, 0.1
    ).box(
        'red', 4, 21.5, -6, 10, 1.1, 0.4, 0.1
    )


@obj(5, 2, 34, 6)
def ferry(s):
    s.pri('navy', [(-39, 12), (39, 12), (33, 0), (-31, 0)], 13, (0, 0, -15), rd=1.5).box(
        'white', 0, 13.4, -15, 36, 1.4, 12, 0.4
    ).box('white', -2, 21, -16, 25, 7, 9, 1).box('cream', 6, 32, -16, 10, 5, 7, 1).cyl(
        'red', (-12, 27, -16), (-12, 41, -16), 4, rd=0.6
    ).cyl(
        'black', (-12, 41, -16), (-12, 44, -16), 4.2, rd=0.5
    )
    for i in range(6):
        s.box('sky', -22 + i * 8, 22, -6.8, 2.6, 2.6, 0.6, 0.3)
    s.box('sky', 6, 33, -8.8, 8, 2.4, 0.6, 0.2)


# ---- the Royal Special, and the river ----
@obj(2, 1, 16, 2)
def seat(s):
    s.box('green', 0, 6, -7, 14, 2, 5.4, 1.4).box('green', 0, 14, -12, 14, 8, 2, 1.6).box(
        'wood', -14.4, 8, -8, 1.2, 8, 6, 0.6
    ).box('wood', 14.4, 8, -8, 1.2, 8, 6, 0.6).box('wood', 0, 2, -7, 14, 2, 5, 0.4)
    [s.cap('teal', (x, 9, -9.9), (x, 20, -9.9), 0.5) for x in (-7, 0, 7)]


@obj(2, 1, 12, 2)
def seatb(s):
    s.box('green', 0, 10, -5, 14, 9, 2.2, 1.6).box('wood', 0, 19, -5, 14.6, 1.2, 2.8, 0.6).box(
        'wood', -14.4, 9, -6, 1.2, 9, 4, 0.5
    ).box('wood', 14.4, 9, -6, 1.2, 9, 4, 0.5).box('wood', 0, 2, -4, 14, 2, 2.6, 0.4)


@obj(2, 1, 16, 2)
def dtable(s):
    s.box('white', 0, 8, -8, 14.6, 6, 7, 1).box('cream', 0, 13.6, -8, 14.8, 0.8, 7.4, 0.5).cyl(
        'gold', (0, 14, -9), (0, 19, -9), 0.8, rd=0.2
    ).cyl('yellow', (0, 18, -9), (0, 23, -9), 3.4, 1.8, 0.4).cyl('sky', (-9, 14.4, -7), (-9, 15, -7), 3.2, rd=0.3).cyl(
        'sky', (9, 14.4, -7), (9, 15, -7), 3.2, rd=0.3
    ).ell('rust', -9, 15.6, -7, 1.8, 1.2, 1.6).sph('red', 9, 16, -7, 1.5)


@obj(2, 2, 26, 2)
def bunk(s):
    for y in (4, 25):
        s.box('wood', 0, y, -15, 14, 1.6, 14, 0.4).box('white', 0, y + 3, -15, 13, 1.8, 13, 1).box(
            'red', 0, y + 4, -11, 13.2, 1.8, 9.4, 1
        ).box('cream', 0, y + 5, -25, 9, 1.8, 3.6, 1.2)
    for x in (-14, 14):
        s.cap('gold', (x, 0, -2), (x, 36, -2), 1)
    for y in (8, 14, 20):
        s.cap('wood', (8, y, -1), (13, y, -1), 0.7)


@obj(1, 1, 12, 2)
def trunk(s):
    s.box('rust', 0, 5, -8, 7, 5, 5.6, 0.8).box('gold', 0, 7.4, -2.2, 1.6, 1.4, 0.6, 0.2).box(
        'tan', -4, 5, -8, 0.8, 5.3, 5.9, 0.2
    ).box('tan', 4, 5, -8, 0.8, 5.3, 5.9, 0.2).box('blue', -1, 12.4, -8, 5, 2.4, 4, 0.7).cap(
        'dark', (-2.6, 15.6, -8), (0.6, 15.6, -8), 0.6
    )


@obj(1, 1, 12, 2)
def mailbag(s):
    blob(s, 'sand', [(0, 5, -8, 6.4), (-2, 9, -8, 4), (1, 12, -8, 2.6)], 3)
    s.tor('wood', 0.6, 13, -8, 2.2, 0.7).box('white', 0, 6, -1.8, 3, 2, 0.5, 0.3).box('red', 2, 7, -1.3, 0.7, 0.7, 0.3, 0.1)


@obj(1, 1, 18, 4)
def tuba(s):
    s.cyl('gold', (1, 13, -8), (2, 25, -7), 3, 8.4, 0.4).cyl('copper', (2, 24.6, -7), (2, 25.4, -7), 6.6, 7.4, 0.2).tor(
        'gold', -1, 8, -8, 6, 2, (90, 0, 0)
    ).cap('gold', (-7, 8, -7), (-5, 19, -6), 1).sph('silver', -5, 20, -6, 1.4)
    [s.cyl('silver', (x, 7, -5), (x, 12, -5), 1, rd=0.2) for x in (-3, 0, 3)]


@obj(1, 1, 14, 4)
def pav(s):
    s.cyl('silver', (0, 0, -8), (0, 8, -8), 2, 1.2, 0.4).cyl('silver', (0, 8, -8), (0, 9, -8), 7.4, rd=0.4)
    blob(s, 'cream', [(0, 11, -8, 5), (-4, 11, -8, 3.4), (4, 11, -8, 3.4)], 2)
    s.ell('white', 0, 15, -8, 5.4, 2, 4.4)
    [s.sph('red', x, 17, z, 1.3) for x, z in ((-3, -7), (0, -6), (3, -8), (0, -10))]
    s.sph('lime', 1.6, 17.6, -7.4, 0.9)


@obj(3, 1, 12, 4)
def marrow(s):
    s.ell('green', 0, 8, -8, 22, 7.4, 6.6)
    for i in range(-2, 3):
        s.ell('lime', 0, 8 + i * 2.8, -2.2 - abs(i) * 0.9, 20 - abs(i) * 3, 0.9, 0.9)
    s.cap('wood', (21, 9, -8), (25, 12, -8), 1.6, 1).cyl('navy', (-6, 9, -1.4), (-6, 9, -0.6), 3, rd=0.3).cyl(
        'gold', (-6, 9, -0.8), (-6, 9, 0), 1.6, rd=0.2
    ).box('wood', -12, 1, -7, 2, 1.4, 6, 0.3).box('wood', 12, 1, -7, 2, 1.4, 6, 0.3)


def railwheels(s, xs, r, z=-2.4):
    for x in xs:
        s.cyl('dark', (x, r, z), (x, r, z + 2), r, rd=0.4).cyl('silver', (x, r, z + 1.6), (x, r, z + 2.4), r * 0.3, rd=0.2)
        for a in (0, 60, 120):
            c, q = r * 0.74 * math.cos(math.radians(a)), r * 0.74 * math.sin(math.radians(a))
            s.cap('red', (x - c, r - q, z + 2), (x + c, r + q, z + 2), 0.6)


@obj(6, 2, 40, 6)
def loco(s):  # the engine of the Royal Special
    s.box('dark', 0, 9, -14, 46, 2, 10, 0.6).cyl('blue', (-14, 23, -14), (42, 23, -14), 11, rd=1).cyl(
        'dark', (38, 23, -14), (46, 23, -14), 11.6, rd=1
    ).cyl('black', (46, 23, -14), (47, 23, -14), 8, rd=0.3)
    for x in (-6, 10, 26):
        s.cyl('gold', (x, 23, -14), (x + 1.4, 23, -14), 11.4, rd=0.2)
    s.cyl('black', (36, 33, -14), (36, 47, -14), 3.4, 5, 0.6).ell('gold', 18, 35, -14, 5, 6, 5).cyl(
        'gold', (2, 33, -14), (2, 39, -14), 2, 1.4, 0.4
    ).box('blue', -29, 28, -14, 15, 19, 11, 1).box('dark', -29, 48, -14, 17, 1.6, 12.6, 0.8).box(
        'yellow', -29, 36, -3, 8, 6, 0.8, 0.5
    ).box('gold', -29, 21, -2.8, 13, 0.8, 0.5, 0.1).sph('glowg', 47, 35, -14, 2.4)
    railwheels(s, (-32, -14, 4), 7.6)
    railwheels(s, (22, 36), 5)
    s.cap('silver', (-32, 6, 0.6), (4, 6, 0.6), 1.1).box('red', 48, 5, -14, 1, 4, 10, 0.4)


@obj(6, 2, 30, 6)
def carriage(s):
    s.box('dark', 0, 6, -14, 46, 2, 9, 0.5).box('blue', 0, 20, -14, 47, 13, 11, 1).box(
        'gold', 0, 12, -2.8, 46, 0.8, 0.5, 0.1
    ).box('gold', 0, 32, -2.8, 46, 0.8, 0.5, 0.1).ell('silver', 0, 33, -14, 48, 6, 12)
    for i in range(6):
        s.box('gold', -37 + i * 14.8, 23, -2.9, 5.4, 6, 0.6, 0.4).box('yellow', -37 + i * 14.8, 23, -2.3, 4.4, 5, 0.5, 0.3)
    railwheels(s, (-36, -24, 24, 36), 4.4)


@obj(3, 2, 34, 4)
def boiler(s):  # the hot end
    s.cyl('dark', (0, 20, -24), (0, 20, -6), 19, rd=2).cyl('copper', (0, 20, -7), (0, 20, -5.6), 19.4, rd=0.4).box(
        'black', 0, 9, -4.6, 8, 6, 1.6, 0.8
    ).box('glowr', 0, 9, -3.2, 6, 4, 0.8, 0.5).sph('yellow', 0, 7.6, -2.8, 2.4)
    for x, y in ((-10, 27), (0, 31), (10, 27)):
        s.cyl('gold', (x, y, -5), (x, y, -3.4), 3.8, rd=0.3).cyl('white', (x, y, -3.6), (x, y, -3), 2.9, rd=0.2).cap(
            'red', (x, y, -2.8), (x + 1.6, y + 1.6, -2.8), 0.5
        )
    s.cap('copper', (-17, 8, -5), (-17, 34, -5), 1.6).cap('copper', (17, 8, -5), (17, 34, -5), 1.6).cap(
        'red', (-12, 17, -3), (-4, 20, -2), 1.1
    ).tor('red', 11, 18, -3.4, 3.2, 0.9, (90, 0, 0))


@obj(1, 1, 8, 2)
def coal(s):
    R = random.Random(8)
    for _ in range(14):
        s.sph('black', R.uniform(-6, 6), R.uniform(1, 7), -8 + R.uniform(-4, 4), R.uniform(2, 3))
    s.sph('dark', -2, 8, -6, 2.2).sph('dark', 3, 6, -4, 1.8)


@obj(1, 1, 8, 2)
def rvent(s):
    s.cyl('steel', (0, 0, -8), (0, 6, -8), 4, rd=0.4).ell('silver', 0, 8, -8, 7, 3, 6)


@obj(2, 1, 6, 2)
def skylt(s):
    s.box('gold', 0, 2.6, -8, 14.6, 2.6, 7, 0.6).box('yellow', 0, 4.8, -8, 12.6, 1, 5, 0.3)
    [s.box('gold', x, 5.4, -8, 0.7, 0.8, 5.4, 0.1) for x in (-6, 0, 6)]


@obj(1, 1, 30, 4)
def funnelr(s):  # a tall black funnel
    s.cyl('black', (0, 0, -8), (0, 34, -8), 5, 5.6, 0.5).cyl('red', (0, 22, -8), (0, 27, -8), 5.8, rd=0.3).cyl(
        'gold', (0, 33, -8), (0, 35, -8), 6.8, rd=0.4
    )


@obj(1, 1, 16, 2)
def shipwheel(s):
    s.cap('wood', (0, 0, -8), (0, 12, -8), 2)
    s.tor('wood', 0, 15, -4, 7, 1.3, (90, 0, 0)).cyl('gold', (0, 15, -5), (0, 15, -2.6), 2.2, rd=0.4)
    for a in range(0, 180, 45):
        c, q = 9 * math.cos(math.radians(a)), 9 * math.sin(math.radians(a))
        s.cap('wood', (-c, 15 - q, -3.6), (c, 15 + q, -3.6), 0.8)


@obj(1, 1, 6, 0)
def rail(s):
    s.box('white', 0, 11, -8, 8, 0.9, 0.9, 0.2).box('white', 0, 6, -8, 8, 0.6, 0.6, 0.2)
    [s.cap('white', (x, 0, -8), (x, 11, -8), 0.9) for x in (-5, 3)]


@obj(1, 1, 6, 0)
def railv(s):
    s.box('white', 0, 11, -8, 0.9, 0.9, 8, 0.2).box('white', 0, 6, -8, 0.6, 0.6, 8, 0.2)
    [s.cap('white', (0, 0, z), (0, 11, z), 0.9) for z in (-13, -4)]


@obj(2, 3, 30, 2)
def paddle(s):  # one paddle box, seen from its own deck
    s.cyl('red', (-10, 16, -24), (10, 16, -24), 20, rd=1).box('red', 0, 4, -24, 10, 6, 20, 1).cyl(
        'white', (-10.6, 16, -24), (10.6, 16, -24), 16, rd=0.6
    ).cyl('gold', (-11, 16, -24), (11, 16, -24), 5, rd=0.5)


@obj(10, 3, 62, 8)
def steamer(s):  # P.S. Patience
    s.pri('white', [(-76, 15), (78, 15), (70, 2), (-66, 2)], 18, (0, 0, -24), rd=1).box(
        'red', 0, 3, -24, 68, 2.4, 17.6, 1
    ).box('wood', 0, 16, -24, 74, 1.2, 17.4, 0.4)
    s.box('cream', -2, 24, -24, 54, 8, 13, 0.6).box('white', -2, 33, -24, 62, 1.2, 17, 0.4)
    s.box('cream', -6, 40, -25, 34, 6, 10, 0.6).box('white', -6, 47, -25, 40, 1.2, 13, 0.4)
    for i in range(7):
        window(s, -46 + i * 13, 25, -10.6, 3, 3.4, gl='yellow')
    for i in range(5):
        window(s, -32 + i * 13, 41, -14.6, 2.8, 2.6, gl='yellow')
    for x in range(-72, 76, 9):
        s.cap('white', (x, 16, -7), (x, 22, -7), 0.6)
    s.box('white', 0, 22, -7, 74, 0.6, 0.6, 0.1)
    for x in range(-60, 60, 9):
        s.cap('white', (x, 34, -8), (x, 39, -8), 0.6)
    s.box('white', -1, 39, -8, 60, 0.6, 0.6, 0.1)
    s.box('white', 26, 53, -24, 9, 6, 7, 0.6).box('sky', 26, 54, -16.6, 7, 3.4, 0.8, 0.3).box(
        'red', 26, 60, -24, 11, 1.2, 9, 0.6
    )
    s.cyl('black', (-8, 47, -24), (-8, 74, -24), 4.4, 5, 0.6).cyl('red', (-8, 62, -24), (-8, 67, -24), 5.2, rd=0.3).cyl(
        'gold', (-8, 73, -24), (-8, 75, -24), 6.2, rd=0.4
    )
    s.cyl('red', (-22, 14, -8), (-22, 14, -2), 17, rd=0.8).cyl('white', (-22, 14, -3), (-22, 14, -1.4), 13.6, rd=0.3)
    for a in range(0, 181, 30):
        c, q = 13 * math.cos(math.radians(a)), 13 * math.sin(math.radians(a))
        s.cap('red', (-22, 14, -1), (-22 + c, 14 + q, -1), 0.9)
    s.cyl('gold', (-22, 14, -2), (-22, 14, 0), 3.4, rd=0.4)


@obj(3, 1, 34, 2)
def sluice(s):  # one shut gate of the weir
    s.box('steel', -21, 20, -8, 3, 20, 6, 0.6).box('steel', 21, 20, -8, 3, 20, 6, 0.6).box(
        'yellow', 0, 40, -8, 24, 2.4, 7, 0.6
    ).box('rust', 0, 16, -7, 18, 15, 2.4, 0.4)
    for y in (6, 16, 26):
        s.box('dark', 0, y, -4.2, 18, 1.1, 0.8, 0.2)
    s.cap('silver', (0, 30, -7), (0, 40, -7), 1.4).tor('red', 0, 45, -7, 4.4, 1, (90, 0, 0))


@obj(3, 1, 34, 2, name='sluice_up')
def sluice_up(s):
    s.box('steel', -21, 20, -8, 3, 20, 6, 0.6).box('steel', 21, 20, -8, 3, 20, 6, 0.6).box(
        'yellow', 0, 40, -8, 24, 2.4, 7, 0.6
    ).box('rust', 0, 36, -7, 18, 6, 2.4, 0.4).box('water', 0, 9, -8, 18, 9, 3, 1)
    [s.cap('white', (x, 17, -5), (x + 1, 1, -4), 1) for x in range(-15, 16, 6)]
    s.box('white', 0, 1.6, -4, 18, 1.8, 2, 0.9)


@obj(1, 1, 36, 2)
def gauge(s):  # how high the river got
    s.box('white', 0, 21, -8, 3.4, 21, 1.4, 0.3)
    for i in range(7):
        s.box('red' if i % 2 else 'black', -1.2, 4 + i * 5.6, -6.6, 1.8, 1, 0.5, 0.1)
    s.box('sky', 0, 40, -6.8, 3.4, 1.4, 0.6, 0.2)


@obj(1, 2, 12, 0)
def divider(s):  # between two sleeping compartments
    s.box('wood', 0, 10, -16, 1.6, 10, 15, 0.3).box('rust', 0, 20, -16, 2.2, 0.8, 15.4, 0.3).box(
        'gold', 0, 10, -0.8, 0.8, 7, 0.4, 0.2
    )


@obj(1, 1, 34, 2)
def ladder(s):  # up to a hatch in the roof
    for x in (-5, 5):
        s.cap('gold', (x, 0, -10), (x, 44, -10), 1.1)
    for i in range(7):
        s.cap('wood', (-5, 4 + i * 6, -9.6), (5, 4 + i * 6, -9.6), 1)
    s.box('steel', 0, 46, -10, 8, 2.4, 2, 0.5)


@obj(3, 1, 46, 2)
def bigwheel(s):  # a paddle wheel, off its boat and propped up for painting, with a nest on top
    s.cyl('red', (0, 20, -11), (0, 20, -5), 20, rd=0.8).cyl('white', (0, 20, -6), (0, 20, -4.4), 16.4, rd=0.3)
    for a in range(0, 180, 30):
        q = math.radians(a)
        x, y = math.cos(q) * 17, math.sin(q) * 17
        s.cap('red', (-x, 20 - y, -4), (x, 20 + y, -4), 1.3)
    s.cyl('gold', (0, 20, -5), (0, 20, -2.6), 4, rd=0.4)
    for x in (-13, 13):
        s.box('wood', x, 2.4, -6, 4, 2.4, 6, 0.4)
    s.cyl('tan', (0, 39.5, -8), (0, 43.5, -8), 6.4, 7.6, 0.8).cyl('brown', (0, 42.6, -8), (0, 44, -8), 5.4, rd=0.3)
    s.ell('white', 0.6, 44.4, -7.6, 2.3, 2.3, 2.3)


# ---- the mates' own stories ----
def _cow(s, body, patch, k=1.0, hat=False):
    """side-on, looking left"""
    w = lambda *a: [v * k for v in a]
    s.ell(body, *w(2, 13, -8), *w(11.5, 7, 6))
    for x, y, z, r in ((7, 15, -4.6, 4.6), (-2, 12, -3.8, 3.4), (11, 11, -6, 3.6)):
        s.ell(patch, *w(x, y, z), *w(r, r * 0.9, 2.6))
    for x, z in ((-6, -4.4), (-5, -11.6), (9, -4.4), (10, -11.6)):
        s.cyl(body, w(x, 0, z), w(x, 9, z), 1.9 * k, rd=0.3).cyl('dark', w(x, 0, z), w(x, 1.8, z), 2.1 * k, rd=0.2)
    s.cap(body, w(-8, 15, -7.6), w(-12, 19, -7), 4 * k).ell(body, *w(-13.6, 20, -6.4), *w(4.4, 4, 3.8))
    s.ell('pink', *w(-17.4, 18.4, -5.8), *w(2.8, 2.4, 2.8)).sph('black', *w(-14.2, 21.6, -2.9), 0.9 * k)
    s.ell(patch, *w(-10.2, 21.8, -3), *w(2.6, 1.3, 1.5)).cap('cream', w(-12, 23.6, -7.6), w(-11.4, 27, -8.4), 1 * k)
    s.cap(body, w(13, 15, -8), w(16, 6, -6.4), 0.9 * k).sph(patch, *w(16.2, 4.8, -6.2), 1.7 * k)
    s.sph('gold', *w(-9.6, 10.6, -3.6), 1.9 * k)
    if hat:
        s.ell('tan', *w(-19, 15.4, -4.2), *w(5, 1, 3.6)).ell('tan', *w(-19, 17, -4.4), *w(2.6, 2.2, 2.2))


@obj(2, 1, 26, 8)
def cow(s):
    _cow(s, 'white', 'dark')


@obj(2, 1, 30, 10)
def friday(s):
    _cow(s, 'rust', 'cream', 1.18, True)


@obj(1, 1, 18, 6)
def calf(s):
    _cow(s, 'rust', 'cream', 0.62)


@obj(1, 1, 24, 2)
def canbox(s):  # a farm letterbox: an old milk can on a post
    s.box('wood', 0, 6, -8, 1.6, 6, 1.6, 0.2).cyl('silver', (0, 16, -14), (0, 16, -3), 5, rd=0.8).cyl(
        'dark', (0, 16, -3.2), (0, 16, -2.6), 3.8, rd=0.2
    ).box('red', 6, 20, -10, 0.7, 3.6, 2.2, 0.2)


@obj(1, 1, 40, 4)
def bflag(s):  # the flag you swim between
    s.cyl('sand', (0, 0, -8), (0, 2, -8), 4, 3, 0.5).cyl('white', (0, 1, -8), (0, 42, -8), 1.1, rd=0.3)
    s.box('red', 6.2, 37, -8, 5.4, 3.4, 0.7, 0.2, (-38, 0, 0)).box('yellow', 6.2, 31.4, -4.6, 5.4, 3.4, 0.7, 0.2, (-38, 0, 0))


@obj(1, 1, 24, 2)
def wireless(s):
    s.box('wood', 0, 5, -8, 6, 0.8, 5, 0.2)
    [s.cyl('wood', (x, 0, z), (x, 5, z), 0.8, rd=0.1) for x in (-4.6, 4.6) for z in (-4.4, -11.6)]
    s.box('rust', 0, 11.4, -8, 6.4, 5.6, 4, 2.6).box('cream', 0, 13.4, -3.9, 4.4, 2.6, 0.5, 0.6).box(
        'glowc', 0, 8.6, -3.8, 4.2, 0.8, 0.5, 0.2
    ).sph('gold', -3.4, 6.8, -3.6, 1).sph('gold', 3.4, 6.8, -3.6, 1)


@obj(2, 1, 30, 2)
def bigemu(s):  # every town's got a big one of something
    s.box('sand', 0, 4, -8, 13, 4, 6, 0.8).box('gold', 0, 4, -1.8, 6, 1.8, 0.4, 0.2)
    [s.cap('grey', (x, 8, -8), (x + 1, 21, -8), 1) for x in (-1.6, 4)]
    blob(s, 'brown', [(2, 27, -8, 7), (7, 26, -8, 5), (-2, 28, -8, 5), (10, 23, -8, 3)], 2)
    s.cap('dark', (-5, 30, -8), (-7, 43, -7), 2, 1.5).ell('dark', -8, 45, -7, 3, 2.6, 2.6).cap(
        'black', (-10, 45, -6.4), (-14, 44, -6), 1, 0.5
    ).sph('gold', -8.6, 45.8, -4.6, 0.9)


@obj(9, 4, 66, 6, door=4)
def mansion(s):  # forty rooms
    s.box('cream', 0, 24, -36, 66, 24, 24, 0.6).box('silver', 0, 49, -36, 69, 2, 27, 0.6).box(
        'steel', 0, 54, -38, 58, 4, 20, 1.6
    )
    for r, y in enumerate((11, 26, 40)):
        for i in range(-4, 5):
            if i == 0 and r == 0 or abs(i) == 1 and r < 2:
                continue
            x = i * 14.6
            s.box('white', x, y, -12, 4.6, 5.2, 0.9, 0.2).box('sky' if (i * 3 + r) % 4 else 'glowc', x, y, -11.2, 3.4, 4, 0.6, 0.1)
    for x in (-21, -11, 11, 21):
        s.cyl('white', (x, 0, -5), (x, 33, -5), 2.3, 1.9, 0.3).box('white', x, 33.6, -5, 3, 1, 3, 0.2)
    s.pri('white', [(-27, 0), (0, 12), (27, 0)], 4, (0, 35, -7), rd=0.5).box('silver', 0, 1, -5, 27, 1, 6, 0.3)
    doorway(s, 0, -11.6, 'navy', 25, 7.4)
    s.sph('glowc', 0, 41, -2.6, 2.4)


@obj(2, 1, 22, 2)
def piano(s):
    s.box('black', 0, 9, -10, 14, 9, 4, 0.8).box('black', 0, 9, -5, 14, 1.4, 3.4, 0.4).box(
        'white', 0, 10.8, -4.6, 12.6, 0.5, 2.4, 0.1
    ).box('white', 0, 14.6, -5.8, 4, 2.6, 0.4, 0.1)
    [s.box('dark', -11 + i * 2, 11.5, -5.6, 0.6, 0.4, 1.2, 0.1) for i in range(12) if i % 7 not in (2, 6)]


@obj(1, 1, 24, 2)
def trophy(s):
    s.box('wood', 0, 5, -8, 6, 5, 5, 0.4).cyl('gold', (0, 10, -8), (0, 13, -8), 2.6, 1.4, 0.3).cyl(
        'gold', (0, 13, -8), (0, 20, -8), 2, 4.4, 0.4
    ).tor('gold', -4.4, 17, -8, 2.2, 0.7, (90, 0, 0)).tor('gold', 4.4, 17, -8, 2.2, 0.7, (90, 0, 0))


@obj(2, 1, 32, 1)
def drawings(s):  # pinned up on a board
    s.box('tan', 0, 18, -12, 15, 13, 1, 0.3)
    c = ('sky', 'yellow', 'pink', 'lime', 'orange', 'red', 'mint', 'purple')
    for i in range(6):
        x, y, a = -9.6 + i % 3 * 9.6, 24.4 - i // 3 * 12, (-5, 4, 7, 3, -6, 2)[i]
        s.box('white', x, y, -10.6, 4.1, 4.9, 0.4, 0.1, (0, 0, a)).sph(c[i], x - 1, y + 1, -10.2, 1.9).box(
            c[i + 2], x + 0.6, y - 2, -10.1, 2.4, 0.9, 0.3, 0.1
        )


@obj(2, 2, 24, 2)
def tent(s):
    s.pri('yellow', [(-14, 0), (0, 25), (14, 0)], 12, (0, 0, -15), rd=0.5).pri(
        'dark', [(-5.4, 0), (0, 18), (5.4, 0)], 0.6, (0, 0, -2.6), rd=0.2
    ).cap('white', (0, 25.4, -27), (0, 25.4, -3), 1)


def _cowf(s, body, patch, lie=False, bow=False):  # facing you; one cell wide, so that she can stand in a gateway
    y = -6 if lie else 0
    s.ell(body, 0, 14 + y, -11, 6.8, 6.6, 7).ell(patch, 4, 17 + y, -8, 3.4, 3.4, 4).ell(patch, -5, 13 + y, -9, 2.6, 3.6, 4)
    for x in (-4, 4):
        s.cyl(body, (x, 0, -6 if not lie else -3), (x, 9 + y, -7), 1.8, rd=0.3).cyl(
            'dark', (x, 0, -6 if not lie else -3), (x, 1.8, -6 if not lie else -3), 2, rd=0.2
        )
    h = 19 + y
    s.ell(body, 0, h, -3.4, 4.2, 4.6, 3.6).ell('pink' if not lie else 'silver', 0, h - 3.4, -0.6, 3.2, 2.2, 2.2)
    s.sph('black', -2, h + 1.4, 0, 0.9).sph('black', 2, h + 1.4, 0, 0.9).ell(patch, 2.6, h + 2.4, -2, 2, 2.4, 2)
    s.ell(body, -5.6, h + 2.6, -4, 2.2, 1.2, 1).ell(patch, 5.6, h + 2.6, -4, 2.2, 1.2, 1)
    s.cap('cream', (-2.4, h + 4, -4), (-3.4, h + 7.4, -4.4), 0.9).cap('cream', (2.4, h + 4, -4), (3.4, h + 7.4, -4.4), 0.9)
    if bow:
        s.ell('red', -2.6, h - 7, 0.6, 2.4, 1.5, 0.9).ell('red', 2.6, h - 7, 0.6, 2.4, 1.5, 0.9).sph('red', 0, h - 7, 1, 1.1)
    else:
        s.sph('gold', 0, h - 7, 0.4, 1.7)


@obj(1, 1, 16, 0)
def cowf(s):
    _cowf(s, 'white', 'dark')


@obj(1, 1, 16, 0)
def buttons(s):
    _cowf(s, 'silver', 'grey', True, True)


@obj(1, 1, 30, 0)
def idoor(s):  # a door along a hall
    s.box('white', 0, 15, -13, 7.6, 15, 1.4, 0.3).box('wood', 0, 14, -12, 6, 13.4, 1, 0.3).box(
        'brown', 0, 20, -11, 3.8, 4.6, 0.5, 0.2
    ).box('brown', 0, 8, -11, 3.8, 4.6, 0.5, 0.2).sph('gold', 4.2, 13.4, -10.4, 1)
    s.box('gold', 0, 26.4, -11, 2.2, 1, 0.5, 0.2)


@obj(1, 1, 30, 0)
def parcel(s):  # landed, not delivered
    s.box('tan', 0, 5, -8, 6, 4.6, 5, 0.4, (0, 12, 8)).box('red', 0, 5.4, -8, 1, 5, 5.3, 0.2, (0, 12, 8))
    s.cap('white', (-3, 9, -8), (-6, 20, -9), 0.4).cap('white', (3, 9, -8), (6, 20, -9), 0.4)
    s.ell('orange', 0, 21, -9, 7.4, 4.4, 5).ell('white', 0, 21.4, -8.6, 2.4, 4.6, 5)


@obj(1, 1, 20, 0)
def fgate(s):  # a farm gate
    for y in (3, 7, 11, 15):
        s.cap('silver', (-7, y, -8), (7, y, -8), 0.8)
    s.cap('silver', (-7, 2, -8), (-7, 17, -8), 1.1).cap('silver', (7, 2, -8), (7, 17, -8), 1.1).cap(
        'steel', (-6.6, 3, -7.4), (6.6, 15, -7.4), 0.7
    )


@obj(1, 1, 30, 0)
def tent1(s):  # pitched indoors
    s.pri('yellow', [(-7.6, 0), (0, 21), (7.6, 0)], 7, (0, 0, -8), rd=0.4).pri(
        'dark', [(-3.4, 0), (0, 13), (3.4, 0)], 0.5, (0, 0, -0.6), rd=0.2
    ).cap('white', (0, 21.4, -15), (0, 21.4, -1), 0.8)


@obj(4, 1, 34, 2)
def banner(s):  # hand painted, every year, by the same hand
    s.cyl('wood', (-29, 0, -8), (-29, 31, -8), 1.3).cyl('wood', (29, 0, -8), (29, 31, -8), 1.3)
    s.box('white', 0, 21, -8, 28, 6.4, 0.7, 0.2).box('red', 0, 26.6, -7.6, 28, 0.9, 0.7, 0.1).box('red', 0, 15.4, -7.6, 28, 0.9, 0.7, 0.1)
    for i in range(9):
        x = -23 + i * 5.7
        s.box('navy', x, 22.8, -7.1, 1.7 + (i % 3) * 0.3, 1.5, 0.4, 0.1)
        if i not in (0, 8):
            s.box('navy', x, 18.8, -7.1, 1.5 + (i * 2 % 3) * 0.3, 1.2, 0.4, 0.1)
