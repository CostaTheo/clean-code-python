"""The 52 original Cobber models: heads, colours, weapons, moves and stats."""

import math
from sdf import Scene, pixelize, np, rot, RID, RNAMES, GLOW
from parts import *


def beak(s, c, x, y, l, r, dr=1.5, c2=None):
    s.cyl(c, (x, y, 0), (x + l, y - dr, 0), r, 0.4, 0.3)
    if c2:
        s.cap(c2, (x, y - r * 0.5, 0), (x + l * 0.7, y - dr - r * 0.35, 0), r * 0.5, 0.4)


def ears(s, c, c2, x, y, z, h, w, lean=0):
    s.both(
        lambda q: q.ell(c, x, y, z, w * 0.6, h, w, (0, 0, lean)).ell(
            c2, x + w * 0.45, y - 0.3, z, w * 0.4, h * 0.7, w * 0.62, (0, 0, lean)
        )
    )


def skull(s, c, x=1.5, y=44.5, r=(7.6, 7.2, 7)):
    s.ell(c, x, y, 0, *r)


def snout(s, c, x, y, l, r1, r2, d=1, nose='black'):
    s.cap(c, (x, y, 0), (x + l, y - d, 0), r1, r2)
    s.sph(nose, x + l + r2 * 0.7, y - d + r2 * 0.45, 0, r2 * 0.5)


def horn(s, c, a, b, r=1.4):
    s.both(lambda q: q.cap(c, a, b, r, 0.4))


def neck(s, c, r=3.4, h=40):
    s.cap(c, (0, 34, 0), (1, h, 0), r, r)


def h_cassius(s):
    neck(s, 'blue', 4, 42)
    skull(s, 'blue', 2, 45, (7.6, 7, 6.6))
    s.pri('tan', [(-6, 0), (-7, 7), (-3, 12.5), (2, 12), (5, 6), (6, -1)], 2, (1, 49, 0), rd=1.2, bevel=2)
    beak(s, 'grey', 8, 44.5, 7.5, 3.2, 2, 'silver')
    s.both(lambda q: q.cap('red', (5.5, 39, 1.8), (7, 33.5, 2.4), 1.4, 1.9))
    slit(s, 'glowr', 6.4, 47, 4.6, 1.4, 1, 1.8, 16)


def h_ruffian(s):
    for i in range(7):
        with s.at(-1.5, 43, 0, rx=-75 + i * 25):
            s.cap('brown', (0, 4, 0), (-1.5, 17, 0), 0.9, 0.6)
    s.pri('orange', fan(6, 4, 17, -12, 192, 2.2), 1, (-1.8, 42, 0), (0, 90, 0), rd=0.3).pri(
        'yellow', fan(6, 4, 11, -8, 188, 1.5), 1.5, (-1.6, 42, 0), (0, 90, 0), rd=0.3
    )
    skull(s, 'lime', 2, 44.5, (7, 6.2, 6.2))
    s.cap('lime', (5, 43.2, 0), (11, 42, 0), 4.6, 3).cap('sand', (4, 40, 0), (10.6, 39.8, 0), 3.2, 2.2)
    horn(s, 'green', (1, 49.5, 3.4), (7, 48, 3.4))
    eye(s, 'glowr', 6.2, 46.8, 4, 1.8)


def h_digby(s):
    skull(s, 'brown', 1, 44, (9, 8.2, 8.8))
    s.ell('tan', 7.5, 41, 0, 4.6, 4, 5.4).box('black', 11.2, 43.2, 0, 1.6, 1.7, 2.8, 1)
    ears(s, 'brown', 'tan', -2, 51.5, 5.6, 3.4, 2.8)
    s.box('steel', 1.5, 51, 0, 5.5, 1.6, 3, 1).box('steel', 7.4, 48.2, 0, 1.6, 1.3, 7, 0.7)
    eye(s, 'glowg', 8.2, 45.6, 4.4, 1.7)


def h_tinnie(s):
    s.cyl('silver', (1, 37, 0), (1, 51, 0), 7.6, rd=1.2).cyl('red', (1, 40.5, 0), (1, 46, 0), 7.9, rd=0.3).cyl(
        'grey', (1, 51, 0), (1, 53, 0), 6.4, 5.4, 0.5
    ).tor('steel', 1, 54, 0, 4, 0.7, (90, 0, 0))
    eye(s, 'glowc', 7, 48.3, 3.2, 1.7)
    s.box('dark', 8.2, 41, 0, 0.8, 0.8, 3, 0.3)


def h_gulp(s):
    neck(s, 'white', 3.4, 42)
    skull(s, 'white', 0, 47, (6, 5.8, 5.6))
    s.cap('orange', (5, 46.6, 0), (19, 43, 0), 2.4, 1.1).ell('coral', 10, 41.4, 0, 7.4, 4, 3.4, (0, 0, -12))
    eye(s, 'glowc', 3.2, 48.4, 3.6, 1.7)
    s.cap('black', (-4, 50, 0), (-9, 53, 0), 1.7, 0.5)


def h_encore(s):
    neck(s, 'brown')
    skull(s, 'brown', 1.5, 44.5, (6.4, 6, 5.8))
    beak(s, 'dark', 7, 44, 6, 2, 1.4)
    eye(s, 'glowc', 5, 46, 3.6, 1.6)
    for a in (-52, 52):
        with s.at(-5, 41, 0, rx=a):
            s.cap('rust', (0, 2, 0), (-3, 15, 0), 1.3, 1.5).cap(
                'gold', (-3, 15, 0), (-1, 20.5, 3 if a > 0 else -3), 1.5, 0.8
            )
    for a in (-28, -9, 9, 28):
        with s.at(-5, 42, 0, rx=a):
            s.cap('silver', (0, 2, 0), (-3, 18, 0), 0.7, 0.4)


def h_stripe(s):
    skull(s, 'tan', 1, 44.5, (7.4, 6.8, 6.4))
    snout(s, 'tan', 5, 42.6, 8, 4, 2.6, 1)
    ears(s, 'tan', 'pink', -2, 51.6, 4.4, 4.4, 2.6)
    [s.tor('brown', -3.4 + i * 2.6, 46.5, 0, 5.6, 0.9, (0, 0, 90)) for i in range(2)]
    slit(s, 'glowr', 6.8, 46.2, 3.8, 1.2, 0.8, 1.7, 22)


def h_swoop(s):
    skull(s, 'black', 1.5, 45, (7.2, 6.8, 6.4))
    s.ell('white', -3.6, 43, 0, 4.6, 5.6, 6.6)
    beak(s, 'silver', 7.4, 45, 9, 2.6, 2.4)
    slit(s, 'glowr', 6, 47.2, 4, 1.2, 0.9, 1.6, 20)
    s.pri('black', [(0, 0), (-8, 6), (-4, -1)], 1, (-2, 50, 0), rd=0.4)


def h_chippa(s):
    skull(s, 'white', 1.5, 44.5, (7.2, 7, 6.6))
    beak(s, 'red', 7.6, 43.6, 7, 2.3, 1.2)
    eye(s, 'glowr', 6, 46.6, 3.9, 1.9)
    s.box('blue', 0, 51.4, 0, 5.4, 1.2, 5.4, 0.8).pri('white', [(0, 0), (-3, 7), (3, 7)], 1, (0, 51, 0), rd=0.3)


def h_nippa(s):
    s.ell('orange', 1, 42.5, 0, 9, 5.6, 11)
    [
        s.both(
            lambda q, z=z: q.cap('orange', (4, 46, z), (6, 52, z + 1), 1.2)
            .sph('black', 6.4, 53, z + 1, 2.5)
            .sph('glowg', 7.4, 53.2, z + 1.4, 1.8)
        )
        for z in (3.4,)
    ]
    s.box('dark', 9.4, 41, 0, 1, 1.2, 3.6, 0.4).both(lambda q: q.cap('rust', (-2, 46, 8), (0, 49.5, 11), 1.6, 0.4))


def h_binny(s):
    neck(s, 'black', 3, 41)
    skull(s, 'black', 1.5, 45.5, (6.4, 6, 5.6))
    s.cap('dark', (6.5, 45, 0), (13.5, 42.5, 0), 2.3, 1.5).cap('dark', (13.5, 42.5, 0), (16.5, 35, 0), 1.5, 0.5)
    eye(s, 'glowr', 5, 47, 3.5, 1.5)
    s.cyl('green', (-0.5, 50.6, 0), (-0.5, 53, 0), 6, 5, 0.5).cyl('grey', (-0.5, 53, 0), (-0.5, 54.4, 0), 2, rd=0.3)


def h_jacko(s):
    skull(s, 'cream', 1.5, 45, (8, 7.2, 7.2))
    s.ell('brown', -1.5, 49, 0, 6.6, 4, 5.6).box('brown', 3, 45.4, 0, 6, 1.4, 7.6, 0.8)
    s.cap('dark', (7, 46, 0), (17, 45, 0), 3, 1).cap('tan', (7, 42.6, 0), (15.6, 42.6, 0), 2.4, 0.8)
    eye(s, 'glowc', 5.6, 47.4, 4.4, 1.6)


def h_hopkins(s):
    skull(s, 'rust', 1.5, 43.5, (6.8, 6.4, 6))
    snout(s, 'rust', 5, 41.6, 6.4, 4, 2.9, 0.6)
    s.both(
        lambda q: q.cap('rust', (-1.6, 47, 3), (-4, 58.5, 5), 2.4, 1.3).cap(
            'pink', (-0.4, 48.5, 3.4), (-2.8, 57, 5.2), 1.3, 0.7
        )
    )
    s.tor('red', 1, 47.6, 0, 6, 1.5)
    slit(s, 'glowg', 6, 45, 3.6, 1.1, 0.8, 1.5, 14)


def h_quilla(s):
    for a in range(-80, 81, 20):
        for b in (100, 130, 160):
            q, t = math.radians(b), math.radians(a)
            s.cap(
                'cream' if (a // 20 + b // 30) % 2 else 'dark',
                (0, 43, 0),
                (15 * math.cos(q) * math.cos(t) - 1, 43 + 15 * math.sin(q) * math.cos(t) + 1, 14 * math.sin(t)),
                1.7,
                0.3,
            )
    skull(s, 'brown', 1.6, 43, (6.8, 6.6, 7))
    s.cap('dark', (6, 42, 0), (16, 40, 0), 2.1, 0.9)
    eye(s, 'glowr', 6, 45, 3.6, 1.6)


def h_spurlok(s):
    skull(s, 'brown', 0, 45, (8, 6.6, 7.4))
    s.ell('dark', 11, 42.6, 0, 7.4, 1.9, 5.6).ell('grey', 10.6, 41, 0, 6.4, 1.4, 4.8).both(
        lambda q: q.sph('glowc', 16, 43.6, 2, 1)
    )
    eye(s, 'glowg', 5, 48, 4.2, 1.6)


def h_snappa(s):
    s.box('green', -1, 45, 0, 6, 5, 6.6, 2.4).box('green', 10, 44, 0, 10, 2.5, 4.8, 1.6).box(
        'teal', 9, 39.4, 0, 9.6, 1.9, 4.6, 1.2
    )
    [s.both(lambda q, x=x: q.cyl('white', (x, 42, 4.4), (x, 39.6, 4.5), 1, 0.1, 0.1)) for x in range(3, 20, 3)]
    s.both(lambda q: q.sph('green', 3, 49.6, 4, 2.9))
    slit(s, 'glowr', 5, 50, 4, 1, 0.8, 1.5, 12)
    s.both(lambda q: q.sph('dark', 18.4, 46.4, 1.9, 1.1))


def h_slinka(s):
    neck(s, 'dark', 4.4, 41)
    s.cap('dark', (-2, 44, 0), (12, 42, 0), 5.6, 3).cap('yellow', (0, 40.6, 0), (11, 40, 0), 3.6, 2)
    [s.tor('yellow', -3 + i * 4, 44.5, 0, 5 - i * 0.6, 0.7, (0, 0, 90)) for i in range(3)]
    eye(s, 'glowg', 5, 46, 3.9, 1.5)
    s.cap('red', (14, 41, 0), (19, 40.4, 0), 0.7)


def h_redda(s):
    s.sph('black', -2, 46, 0, 9).ell('red', -3, 54, 0, 2.4, 2, 1.6).cap('red', (-6, 53, 0), (-10, 47, 0), 1.8).ell(
        'dark', 6, 42, 0, 5.4, 4.6, 5
    )
    [s.both(lambda q, y=y, z=z, r=r: q.sph('glowr', 10, y, z, r)) for y, z, r in ((43, 1.7, 1.5), (45.6, 3.2, 1))]
    horn(s, 'dark', (9, 39.6, 1.8), (12, 36, 1.2))


def h_huntsa(s):
    s.ell('tan', -1, 44.5, 0, 8.6, 5.6, 8.4)
    s.ell('brown', -4, 47, 0, 5, 4, 5)
    [
        s.both(lambda q, y=y, z=z, r=r: q.sph('glowg', 7, y, z, r))
        for y, z, r in ((44, 1.9, 1.7), (47, 3.6, 1.2), (43, 5.2, 1.1))
    ]
    horn(s, 'rust', (7, 40.6, 2), (11, 36.6, 2), 1.9)


def h_galahad(s):
    s.sph('silver', 1.5, 44.5, 0, 8).box('steel', 7, 44.5, 0, 2.6, 2, 6.4, 0.8).box(
        'black', 9.2, 45, 0, 0.8, 0.9, 5.4, 0.2
    ).box('glowr', 9.7, 45, 0, 0.6, 0.5, 4.4, 0.2)
    beak(s, 'cream', 8, 42, 4.6, 2.3, 2.4)
    [s.cap('pink', (-1 - i, 51.5, 0), (-3 - i * 3.6, 60.5 - i * 2.2, 0), 2.2, 0.9) for i in range(4)]


def h_cresta(s):
    skull(s, 'white', 1.5, 44.5, (7.4, 7, 6.8))
    beak(s, 'dark', 7, 44, 5, 3.2, 3.6)
    [s.cap('yellow', (1 - i * 1.5, 50, 0), (-2 - i * 3.4, 61 - i * 2.4, 0), 1.8, 0.6) for i in range(4)]
    eye(s, 'glowr', 5.4, 46, 4.2, 1.6)


def h_major(s):
    s.cap('dark', (0, 33, 0), (2, 45, 0), 2.6, 2.9).ell('blue', 2, 41, 0, 3, 3, 2.9)
    skull(s, 'brown', 3, 48, (5.8, 5, 4.8))
    beak(s, 'dark', 8, 47.4, 6, 2.4, 0.8)
    eye(s, 'glowr', 6, 49.4, 3, 1.5)
    s.ell('green', 1.6, 53, 0, 5.8, 2.6, 5.6).box('green', 7, 51.4, 0, 2.6, 0.6, 3.8, 0.3).sph(
        'gold', 6.9, 53.4, 0, 1.3
    )


def h_doza(s):
    skull(s, 'grey', 1, 44, (8.6, 8, 8.2))
    ears(s, 'grey', 'white', -1, 49.6, 8.8, 5, 4.6)
    s.ell('black', 9.4, 43.6, 0, 1.9, 3.6, 2.2)
    s.both(lambda q: q.box('black', 8.2, 46, 4.2, 0.8, 1.3, 2, 0.4).box('glowc', 8.9, 45.4, 4.2, 0.5, 0.5, 1.6, 0.2))


def h_selfie(s):
    skull(s, 'tan', 1.2, 44, (8, 7.6, 7.8))
    ears(s, 'tan', 'brown', -2, 51, 5.4, 2.8, 2.8)
    snout(s, 'sand', 6, 42.4, 3.4, 4, 3, 0.6)
    eye(s, 'glowg', 7, 46.6, 4, 1.8)
    s.cap('brown', (9, 39.9, -3), (10.3, 39.2, 0), 0.7).cap('brown', (10.3, 39.2, 0), (9, 39.9, 3), 0.7).box(
        'pink', 2, 52.3, 0, 2.5, 1.3, 4, 0.7
    )


def h_whiska(s):
    skull(s, 'silver', 1.5, 43, (6.4, 6, 5.8))
    s.cap('pink', (6, 42, 0), (14, 40, 0), 3, 1.1)
    s.both(
        lambda q: q.ell('silver', -4, 53.5, 5, 1.8, 9, 3.6, (18, 0, 18)).ell(
            'pink', -3, 53.5, 5.2, 1.5, 7, 2.4, (18, 0, 18)
        )
    )
    eye(s, 'glowr', 5.6, 44.8, 3.7, 1.4)


def h_howla(s):
    skull(s, 'orange', 1, 44, (7.2, 6.6, 6.6))
    snout(s, 'cream', 5, 42, 8, 3.5, 2.2, 0.8)
    s.both(lambda q: q.cyl('orange', (-1.4, 47, 4.4), (-2, 56.5, 5.4), 3.2, 0.4, 0.2))
    slit(s, 'glowc', 6.6, 46, 3.8, 1.2, 0.8, 1.6, 20)
    s.ell('cream', 2, 39.6, 0, 5, 3.4, 5.4)


def h_gnasha(s):
    skull(s, 'black', 0.6, 44, (8.4, 7.4, 7.8))
    snout(s, 'black', 5, 42.6, 5.4, 4.7, 3.6, 1)
    ears(s, 'black', 'red', -2, 51, 5.8, 3.4, 3)
    s.box('white', 9.6, 39.8, 0, 2.6, 1, 3.5, 0.2).box('red', 9, 38.8, 0, 2.6, 0.8, 3, 0.2)
    slit(s, 'glowr', 6.9, 46.6, 4, 1.2, 1, 1.9, 24)
    s.tor('white', 0, 38, 0, 5.4, 1.4)


def h_dangles(s):
    skull(s, 'rust', 1.5, 43.6, (6.6, 6.2, 6))
    snout(s, 'brown', 6, 42, 5, 3, 1.9, 0.4)
    s.both(lambda q: q.pri('dark', [(-3, 0), (-1.6, 13), (4, 2)], 1, (-1, 46, 4.6), (16, 30, 0), rd=0.4, bevel=1))
    eye(s, 'glowr', 6, 45.6, 3.6, 1.8)
    s.tor('orange', 0, 38, 0, 5.4, 2)


def h_noah(s):
    s.cap('steel', (-4, 45, 0), (13, 44, 0), 7.2, 2.3).cap('white', (-2, 41.6, 0), (9, 41.4, 0), 4.4, 1.7).pri(
        'steel', [(3, 0), (-3, 12), (-6, 0)], 1.2, (-2, 50, 0), rd=0.5, bevel=1.4
    )
    [
        s.both(lambda q, x=x: q.cyl('white', (x, 41.5, 3.4 - x * 0.14), (x + 0.4, 39.4, 3.3 - x * 0.14), 0.9, 0.1, 0.1))
        for x in (4, 6.4, 8.8)
    ]
    eye(s, 'glowr', 5, 46.6, 4.3, 1.3)
    s.both(lambda q: [q.box('dark', -4 - i * 2, 44, 6.2, 0.4, 2.4, 0.8, 0.1) for i in range(3)])


def h_stinga(s):
    s.ell('sky', 1, 47, 0, 9.4, 8.4, 9.4).box('sky', 1, 36.6, 0, 12, 5, 12, 0, op=2).tor('blue', 1, 42, 0, 8.6, 1.5)
    [
        s.cap(
            'glowc', (1 + 7 * math.cos(a), 41.6, 7 * math.sin(a)), (1 + 8 * math.cos(a), 34.6, 8 * math.sin(a)), 1, 0.5
        )
        for a in [i * 0.785 for i in range(8)]
    ]
    s.both(lambda q: q.sph('glowr', 8.6, 46.6, 3.4, 1.7))
    s.sph('glowc', 2, 50, 0, 4.4)


def h_eightball(s):
    skull(s, 'yellow', 0, 47, (8.4, 9.4, 8.2))
    [
        s.both(lambda q, x=x, y=y, z=z: q.tor('blue', x, y, z, 1.9, 0.8, (90, 30, 0)))
        for x, y, z in ((2, 52, 7), (-5, 48, 6.8), (5.4, 45.4, 6.4))
    ]
    eye(s, 'glowr', 7, 43, 3.6, 1.9)
    s.cyl('dark', (8, 39.8, 0), (11.4, 38.8, 0), 2, 1.4, 0.3)


def h_glida(s):
    s.pri(
        'navy', [(11, 0), (2, 15), (-7, 17), (-4, 0), (-7, -17), (2, -15)], 2.6, (0, 45, 0), (90, 0, 0), rd=0.8, bevel=3
    ).ell('sky', 1.6, 42.9, 0, 8, 1.7, 7)
    horn(s, 'navy', (9, 44.4, 3), (14, 43, 3.6), 1.7)
    eye(s, 'glowc', 7, 46.4, 4, 1.4)


def h_sheldon(s):
    neck(s, 'green', 4, 42)
    skull(s, 'green', 3, 44.6, (7.4, 6, 6.2))
    beak(s, 'tan', 9, 43.6, 4, 3, 2.6)
    s.ell('wood', -3, 47.6, 0, 7.6, 6.6, 9).tor('sand', -3, 46, 0, 8.4, 1.2, (0, 0, 14))
    eye(s, 'glowg', 7, 46.4, 4, 1.6)


def h_leafy(s):
    skull(s, 'orange', 0, 44.6, (5.4, 5.4, 4.6))
    s.cap('orange', (4, 43.6, 0), (16, 42, 0), 1.9, 1.3)
    [
        s.ell('grass', *p, 4.4, 1.5, 2.6, (0, 0, a))
        for p, a in (((-5, 53, 0), 130), ((0, 55.5, 0), 95), ((5, 52, 0), 50), ((-9, 46, 0), 175))
    ]
    [s.cap('gold', (-1, 47, 0), p, 0.8) for p in ((-5, 52, 0), (0, 54, 0), (4, 51, 0), (-8, 46, 0))]
    eye(s, 'glowr', 3.4, 46, 3, 1.5)


def h_croaka(s):
    s.ell('lime', 1, 42.6, 0, 9.4, 6, 9.8).ell('cream', 2.6, 39.8, 0, 8.4, 3.6, 8.6).both(
        lambda q: q.sph('lime', 3, 48.4, 5.8, 3.9)
        .sph('glowr', 4.9, 49, 6.6, 2.9)
        .box('black', 7.2, 49, 7.2, 0.7, 0.7, 1.7, 0.2)
    ).cap('green', (9, 41, -5), (9, 41, 5), 0.6)


def h_coila(s):
    neck(s, 'tan', 3.6, 41)
    s.ell('tan', 2, 45, 0, 8.4, 4, 5.6).ell('brown', -1, 46.6, 0, 6, 3.4, 4.8).ell('cream', 4, 42.4, 0, 6.4, 1.9, 4.4)
    s.both(lambda q: q.cyl('white', (8, 42, 1.9), (8.8, 37, 1.9), 0.9, 0.1, 0.1))
    slit(s, 'glowr', 6.4, 46.4, 3.6, 1.3, 0.7, 1.6, 26)


def h_jumpa(s):
    skull(s, 'rust', 1, 44.5, (7.2, 7, 7))
    horn(s, 'black', (7, 41, 3.4), (14, 39, 0.8), 1.9)
    s.both(
        lambda q: q.cap('black', (4, 50, 2), (9, 56, 4), 0.8)
        .cap('black', (9, 56, 4), (14, 54, 6), 0.8, 0.5)
        .ell('black', 5.4, 46, 4.9, 2.8, 3.2, 2)
        .ell('glowg', 6.6, 46.2, 5.4, 2, 2.3, 1.6)
    )


def h_flutta(s):
    skull(s, 'brown', 1.2, 44.4, (6.6, 6.4, 6.4))
    s.tor('cream', 0, 38.4, 0, 5.2, 2.6)
    s.both(lambda q: [q.cap('tan', (3, 49, 2.6), (8, 57, 7), 0.8).ell('tan', 7, 55.5, 6, 3.4, 1.9, 0.8, (0, 0, 50))])
    eye(s, 'glowc', 6, 45.4, 3.6, 2.3)


def h_spitta(s):
    s.cap('tan', (0, 33, 0), (1, 44, 0), 3.6, 3.4)
    skull(s, 'tan', 1, 47, (6, 5.4, 5.4))
    s.cap('tan', (5, 45.4, 0), (12, 43, 0), 3.8, 3.3).cyl('dark', (12, 43.2, 0), (17, 43, 0), 2.1, 2.5, 0.3).cyl(
        'black', (16, 43, 0), (17.3, 43, 0), 1.6, rd=0.1
    )
    ears(s, 'tan', 'pink', -2.6, 52, 4, 2.5, 1.8)
    s.ell('wood', -1, 52, 0, 4, 2.5, 3.6)
    s.both(lambda q: q.box('black', 5, 48.4, 4.4, 1.4, 0.9, 1.2, 0.3).box('glowr', 5.8, 48, 4.8, 0.9, 0.6, 1, 0.2))


def h_jumbuck(s):
    skull(s, 'dark', 3, 43, (6.4, 6, 5.4))
    snout(s, 'dark', 7, 41.4, 4, 3.3, 2.6, 0.5)
    [
        s.sph('cream', x, y, z, r)
        for x, y, z, r in (
            (-2, 49, 0, 5.6),
            (1, 51, 3.4, 4),
            (1, 51, -3.4, 4),
            (-5, 46, 4, 4.6),
            (-5, 46, -4, 4.6),
            (-3, 42, 5, 4),
            (-3, 42, -5, 4),
            (4, 50, 0, 3.4),
        )
    ]
    s.both(lambda q: [q.tor('sand', 0, 45.4, 8.6, 3.4, 1.7, (72, 0, 0))])
    eye(s, 'glowc', 7.8, 44.8, 3.1, 1.5)


def h_kelpa(s):
    skull(s, 'rust', 1, 44, (7.2, 6.7, 6.4))
    snout(s, 'tan', 5.4, 42.2, 6.6, 3.4, 2.4, 0.6, 'dark')
    s.both(lambda q: q.cyl('rust', (-1.4, 48, 4), (-3.2, 57, 5.4), 3.1, 0.5, 0.2).sph('tan', 7, 48.3, 2.8, 1.3))
    s.tor('blue', 0, 37.4, 0, 5, 1.6).sph('gold', 5.6, 36.8, 0, 1.6)
    eye(s, 'glowg', 6.6, 45.8, 3.5, 1.6)


def h_pip(s):
    skull(s, 'navy', 0.6, 45, (7.8, 7.6, 7.4))
    s.ell('white', 3.4, 42.6, 0, 6, 5.6, 5.9)
    beak(s, 'dark', 8.4, 43.8, 4.6, 2, 0.7)
    eye(s, 'glowc', 6.8, 46.2, 3.8, 1.7)
    s.both(lambda q: q.cyl('red', (0, 45, 6.6), (0, 45, 9.4), 3.4, rd=0.8)).tor('red', 0, 45, 0, 8.6, 1, (90, 0, 0))


def h_nubbin(s):
    skull(s, 'pink', 1.4, 43.6, (6.8, 6.6, 6.6))
    s.cap('silver', (5.6, 42.4, 0), (11, 41, 0), 3.2, 1.3).sph('coral', 12, 41, 0, 1.2)
    ears(s, 'silver', 'pink', -1, 50.6, 5.6, 4.6, 4)
    s.both(lambda q: q.sph('black', 5.6, 45.4, 3.7, 3).sph('glowg', 6.9, 45.8, 4.2, 2.2))


def h_kettle(s):
    s.ell('copper', 0, 44.5, 0, 8.4, 7.4, 8.2).cyl('copper', (0, 50, 0), (0, 53, 0), 4.4, 3.4, 0.5).sph(
        'dark', 0, 54.6, 0, 1.7
    ).cap('copper', (6.4, 43, 0), (13, 47, 0), 2.3, 1.6).cyl('copper', (12.6, 46.4, 0), (15.4, 49.4, 0), 1.7, 2.1, 0.2)
    s.tor('dark', -1, 51.6, 0, 6.6, 1, (90, 0, 0))
    eye(s, 'glowg', 6, 45.4, 4.3, 1.5)


def h_sentry(s):
    s.box('white', 1.4, 44.5, 0, 7.4, 6.6, 6.8, 3).box('black', 7.6, 45.4, 0, 1.6, 2, 6, 0.8).box(
        'glowr', 8.9, 45.4, 0, 0.6, 0.6, 4.8, 0.2
    ).cyl('steel', (-1, 50, 0), (-1, 57, 0), 0.9, rd=0.2).sph('glowr', -1, 58, 0, 1.5)
    s.both(lambda q: q.cyl('steel', (0, 44.5, 6), (0, 44.5, 8.6), 3, rd=0.5))


def h_warden(s):
    s.cyl('navy', (1, 38, 0), (1, 52, 0), 8, 6.6, 1.6).pri(
        'gold', [(0, -2), (3, 7), (-3, 7)], 1, (7, 50, 0), (0, 90, 0), rd=0.3
    )
    s.both(
        lambda q: q.pri('navy', [(-2, 0), (-6, 12), (4, 2)], 1.2, (0, 48, 6.4), (20, 0, 0), rd=0.4).sph(
            'glowr', 8, 44.6, 2.9, 1.9
        )
    ).box('silver', 7, 40.5, 0, 2, 1.3, 4.4, 0.4)


def h_dippa(s):
    skull(s, 'rock', 0, 44, (9, 8.4, 8.6))
    s.cap('rock', (6, 42, 0), (13, 40, 0), 5.9, 4.6).box('black', 17, 41.4, 0, 1.4, 1.7, 2.9, 0.8).both(
        lambda q: q.cyl('cream', (14, 37.4, 1.7), (17, 33.6, 1.7), 1.6, 0.8, 0.2)
    )
    ears(s, 'rock', 'tan', -4, 51, 6.4, 3.2, 2.8)
    slit(s, 'glowc', 8, 46.8, 5, 1.3, 0.9, 1.7, 14)
    s.box('gold', 2, 52, 0, 5, 1.2, 1.5, 0.5)


def h_thyleo(s):
    skull(s, 'gold', 0.6, 44.5, (8.2, 7.4, 7.4))
    snout(s, 'sand', 6, 42.4, 4, 4.6, 3.6, 0.6)
    s.both(lambda q: q.cyl('white', (9.6, 40, 1.9), (10.6, 34.4, 1.9), 1.4, 0.2, 0.1))
    ears(s, 'gold', 'brown', -2, 51.4, 5, 3.4, 2.8)
    slit(s, 'glowr', 7.2, 46.8, 4, 1.3, 0.9, 1.8, 24)
    [
        s.cap('rust', (-3, 44, 0), (-9, 44 + 13 * math.sin(a), 12 * math.cos(a)), 3.4, 0.8)
        for a in (-0.3, 0.5, 1.2, 1.9, 2.6, 3.4)
    ]


def h_doomduck(s):
    neck(s, 'plum', 4.6, 42)
    skull(s, 'plum', 0, 47, (7, 6.6, 6.2))
    s.pri('gold', [(0, 7), (9, 6), (17, 1), (18, -5), (14, -3), (0, -5)], 3.4, (4, 45, 0), rd=1, bevel=2).cap(
        'tan', (4, 40, 0), (15, 40.4, 0), 2.2, 1
    )
    slit(s, 'glowr', 4, 49.6, 4.2, 1.5, 1.1, 1.8, 26)
    [s.cap('plum', (-4, 50, 0), (-9 - i * 2, 58 - i * 4, 0), 1.9, 0.5) for i in range(3)]


def h_dropbear(s):
    skull(s, 'dark', 0.6, 44.5, (9.4, 8.6, 8.8))
    ears(s, 'dark', 'red', -1, 51, 9, 5.6, 5)
    s.ell('black', 9.7, 44.8, 0, 2, 3.6, 2.5).box('red', 8.6, 38.8, 0, 2, 1.9, 4.2, 0.4)
    [s.both(lambda q, z=z: q.cyl('white', (10, 40.7, z), (10.4, 36.8, z), 1, 0.1, 0.1)) for z in (1.2, 3.4)]
    slit(s, 'glowr', 7.8, 48, 4.6, 1.5, 1.1, 2, 26)


def h_stillform(s):
    s.ell('white', 1, 46, 0, 7, 9, 6.8).ell('black', 5, 45.6, 0, 4, 6.6, 5).sph('glowc', 7.4, 47, 0, 2.6)
    s.tor('silver', -1, 49, 0, 12.5, 0.9, (0, 0, 62))
    horn(s, 'silver', (-2, 51, 4.6), (-8, 61, 6.6), 1.5)


# kind: (power, accuracy, wind-up, recover, uses, skill 0 strike 1 shoot 2 tech 3 help, effect, target, name, description)
ACT = [
    ('NONE', 0, 0, 0, 0, 0, 0, 0, 0, '-', '-'),
    ('JAB', 13, 90, 1, 2, 0, 0, 0, 0, 'Jab', 'Quick hit. Ready again in no time.'),
    ('SLASH', 19, 82, 3, 3, 0, 0, 1, 0, 'Slash', 'A solid close-range cut.'),
    ('SMASH', 33, 72, 5, 5, 0, 0, 2, 0, 'Smash', 'Huge hit, but leaves you wide open after.'),
    ('DRILL', 21, 76, 4, 4, 0, 0, 1, 0, 'Drill', 'Ignores armour. Extra damage goes through.'),
    ('RIFLE', 17, 86, 3, 3, 0, 1, 4, 0, 'Rifle', 'Accurate single shot.'),
    ('BURST', 23, 74, 3, 4, 0, 1, 3, 0, 'Burst', 'Three light shots. They land anywhere.'),
    ('CANNON', 36, 74, 6, 5, 0, 1, 4, 0, 'Cannon', 'Massive shot. Wide open while aiming.'),
    ('MISSILE', 24, 100, 4, 4, 4, 1, 5, 0, 'Missile', 'Never misses, but it picks its own spot.'),
    ('LASER', 24, 80, 5, 4, 0, 1, 8, 0, 'Laser', 'Ignores armour. Extra damage goes through.'),
    ('RUST', 11, 84, 2, 3, 0, 2, 6, 0, 'Rust', 'Light hit that rusts the target over time.'),
    ('SHOCK', 12, 80, 3, 4, 0, 2, 6, 0, 'Shock', 'Light hit that stuns for a moment.'),
    ('NET', 8, 86, 2, 3, 0, 2, 7, 0, 'Net', 'Tangles the target: slow and easy to hit.'),
    ('DRAIN', 15, 82, 3, 4, 0, 2, 6, 0, 'Drain', 'Hits and patches up your own worst part.'),
    ('BLAST', 15, 100, 5, 5, 3, 1, 5, 3, 'Blast', 'Hits every foe, and never misses.'),
    ('MEND', 22, 0, 3, 3, 0, 3, 9, 1, 'Mend', 'Repairs a mate\'s two most damaged parts.'),
    ('REBUILD', 42, 0, 5, 5, 3, 3, 9, 1, 'Rebuild', 'Brings a mate\'s broken part back.'),
    ('SHIELD', 0, 0, 3, 4, 4, 3, 9, 2, 'Shield', 'Halves damage to the whole team for a while.'),
    ('SCAN', 0, 0, 2, 2, 6, 3, 9, 3, 'Scan', 'Marks every foe: +20% to hit them for a while.'),
    ('BOOST', 0, 0, 2, 3, 5, 3, 9, 2, 'Boost', 'Speeds up the whole team for a while.'),
    ('TRAP', 0, 0, 2, 3, 0, 3, 9, 2, 'Trap', 'The next foe to strike a mate gets hurt.'),
    ('COVER', 0, 0, 1, 2, 0, 3, 9, 2, 'Cover', 'Draws every attack and toughens up.'),
    ('MIMIC', 0, 86, 3, 3, 0, 2, 6, 0, 'Mimic', 'Copies the last move anyone used.'),
]
AK = {a[0]: i for i, a in enumerate(ACT)}
LEGT = ['Biped', 'Four-legs', 'Wheels', 'Treads', 'Hover', 'Wings', 'Fins', 'Crawler']
LEGD = [
    'All-rounder. No bad ground.',
    'Great on grass and rock.',
    'Flies on roads, bogs in sand.',
    'Slow but very tough.',
    'Smooth almost anywhere.',
    'Hard to hit. Hates thick forest.',
    'Unbeatable in water.',
    'Loves sand, rock and forest.',
]
TERR = ['Grass', 'Sand', 'Hard floor', 'Rock', 'Shallows', 'Forest', 'Snow', 'Salt flat']
FIT = [
    [1, 0, 1, 0, -1, 1, 0, 0],
    [2, 1, 0, 2, -1, 1, 1, 0],
    [0, -2, 3, -2, -3, -2, -2, 3],
    [0, 1, 1, 1, -2, -1, 1, 1],
    [1, 1, 1, 0, 1, -1, 1, 1],
    [1, 1, -1, 1, 1, -2, 0, 1],
    [-1, 0, -1, -2, 3, -1, 0, -2],
    [1, 2, 0, 2, -1, 2, 0, 1],
]
LT = {
    'biped': (0, 26, 16, 6),
    'raptor': (0, 32, 20, 2),
    'quad': (1, 26, 14, 10),
    'wheel': (2, 30, 14, 6),
    'tread': (3, 14, 5, 22),
    'hover': (4, 27, 18, 4),
    'flyer': (5, 30, 24, 0),
    'swim': (6, 25, 17, 6),
    'spider': (7, 25, 17, 8),
    'serpent': (7, 28, 19, 4),
}
TM = [0, 1.0, 1.24, 1.52, 1.84, 2.2]
MODELS = []


def M(name, animal, tier, head, r, l, legs, names, acts, blurb, hp=1.0, kw=None):
    MODELS.append(
        dict(
            name=name,
            animal=animal,
            tier=tier,
            head=head,
            r=r,
            l=l,
            legs=legs,
            names=names,
            acts=acts,
            blurb=blurb,
            hp=hp,
        )
    )


G_ = globals()


def h_stillwater(s):  # one red light, a tap on top, and a pipe for every town
    s.cyl('steel', (0, 36, 0), (0, 49, 0), 11, rd=1.6).cyl('navy', (0, 37.5, 0), (0, 41, 0), 11.5, rd=0.5).ell(
        'steel', 0, 49, 0, 10.4, 5, 10.4
    ).cyl('dark', (8, 44.5, 0), (12.4, 44.5, 0), 5.2, 4.6, 0.6).sph('glowr', 11.4, 44.5, 0, 3.7)
    s.cyl('silver', (0, 52, 0), (0, 57, 0), 2.4, rd=0.4).cap('red', (-7, 58.5, 0), (7, 58.5, 0), 1.9).cap(
        'red', (0, 58.5, -7), (0, 58.5, 7), 1.9
    ).sph('gold', 0, 59.6, 0, 2)
    s.both(
        lambda q: q.cap('gold', (-4, 40, 10), (-9, 54, 11), 2)
        .cap('gold', (-9, 54, 11), (-15, 50, 11), 2)
        .cyl('dark', (-15, 51, 11), (-16.4, 48.6, 11), 2.6, rd=0.3)
    )


ROWS = [
    (
        'CASSIUS',
        'Cassowary',
        1,
        ('blade', 'blue', 'silver'),
        ('claw', 'blue', 'cream'),
        ('raptor', 'black', 'steel', dict(claw='cream', tail='black')),
        'Casque Ram|Dagger Claw|Talon Jab|Striders',
        'SMASH SLASH JAB',
        'Struts like a champion. Usually is one.',
        1.05,
    ),
    (
        'RUFFIAN',
        'Frill-neck',
        1,
        ('rifle', 'orange', 'grey'),
        ('gatling', 'lime', 'dark'),
        ('biped', 'lime', 'green', dict(foot='brown')),
        'Frill Array|Sun Rifle|Spitfire|Dash Boots',
        'SCAN RIFLE BURST',
        'All frill, all skill.',
        1.0,
    ),
    (
        'DIGBY',
        'Wombat',
        1,
        ('hammer', 'steel', 'brown'),
        ('shield', 'steel', 'gold'),
        ('tread', 'brown', 'gold', {}),
        'Brick Skull|Dig Hammer|Burrow Guard|Dozer Treads',
        'COVER SMASH SHIELD',
        'Built like a brick dunny.',
        1.25,
    ),
    (
        'TINNIE',
        'Billy can',
        1,
        ('fist', 'silver', 'red'),
        ('rifle', 'silver', 'grey', dict(l=8)),
        ('biped', 'grey', 'dark', dict(foot='red')),
        'Billy Lid|Tin Knuckle|Pop Gun|Plain Pegs',
        'JAB JAB RIFLE',
        'Everyone\'s first frame. Humble and handy.',
        1.0,
    ),
    (
        'GULP',
        'Pelican',
        1,
        ('pod', 'white', 'orange', dict(tip='orange')),
        ('net', 'white', 'orange'),
        ('flyer', 'white', 'silver', dict(feather='black')),
        'Big Bill|Fish Launcher|Scoop Net|Coast Wings',
        'DRAIN MISSILE NET',
        'Will eat anything. Has eaten everything.',
        1.0,
    ),
    (
        'ENCORE',
        'Lyrebird',
        2,
        ('horn', 'brown', 'gold'),
        ('dish', 'brown', 'silver'),
        ('raptor', 'brown', 'tan', dict(claw='dark', tail='rust')),
        'Mimic Crest|Chorus Horn|Echo Dish|Stage Steps',
        'MIMIC SHOCK SCAN',
        'Heard it once? Can sing it forever.',
        0.95,
    ),
    (
        'STRIPE',
        'Thylacine',
        2,
        ('claw', 'tan', 'dark'),
        ('blade', 'brown', 'silver', dict(L=14)),
        ('quad', 'tan', 'brown', dict(tail='brown')),
        'Last Howl|Dusk Claw|Ghost Fang|Long Lope',
        'SHOCK SLASH JAB',
        'The last of its line, and it knows it.',
        1.05,
    ),
    (
        'SWOOP',
        'Magpie',
        1,
        ('blade', 'black', 'white', dict(L=13)),
        ('wing', 'black', 'white'),
        ('flyer', 'black', 'silver', dict(feather='white')),
        'Peck Spike|Swoop Blade|Wing Clip|Spring Wings',
        'DRILL SLASH JAB',
        'In spring, wear a helmet.',
        0.9,
    ),
    (
        'CHIPPA',
        'Seagull',
        1,
        ('fist', 'white', 'red', dict(sz=0.8)),
        ('wing', 'white', 'silver'),
        ('flyer', 'white', 'silver', dict(feather='grey', span=14)),
        'Squawk Box|Chip Snatch|Salt Wing|Jetty Wings',
        'NET DRAIN JAB',
        'Mine? Mine. Mine!',
        0.85,
    ),
    (
        'NIPPA',
        'Mud crab',
        1,
        ('pincer', 'orange', 'rust'),
        ('pincer', 'orange', 'rust', dict(sz=0.8)),
        ('spider', 'orange', 'rust', dict(n=3)),
        'Shell Cap|Big Nipper|Little Nipper|Side Scuttle',
        'COVER SMASH JAB',
        'Walks sideways at every problem.',
        1.15,
    ),
    (
        'BINNY',
        'Ibis',
        1,
        ('bag', 'dark', 'green'),
        ('needle', 'black', 'silver', dict(glow='glowg')),
        ('raptor', 'black', 'dark', dict(claw='red')),
        'Bin Diver|Trash Toss|Grot Spike|Alley Stilts',
        'DRAIN RUST RUST',
        'Lord of the wheelie bins.',
        0.95,
    ),
    (
        'JACKO',
        'Kookaburra',
        2,
        ('rifle', 'brown', 'dark', dict(l=17)),
        ('horn', 'brown', 'gold'),
        ('flyer', 'brown', 'tan', dict(feather='sky')),
        'Hawk Eye|Long Laugh|Dawn Horn|Gum Wings',
        'SCAN RIFLE BOOST',
        'Laughs first. Laughs last, too.',
        0.95,
    ),
    (
        'HOPKINS',
        'Kangaroo',
        2,
        ('fist', 'red', 'red', dict(sz=1.15)),
        ('fist', 'red', 'red', dict(sz=1.15)),
        ('biped', 'rust', 'brown', dict(chunky=1.2, foot='rust')),
        'Headbutt|Right Cross|Left Hook|Big Hops',
        'SMASH SLASH JAB',
        'Golden gloves, golden heart.',
        1.1,
    ),
    (
        'QUILLA',
        'Echidna',
        2,
        ('pod', 'brown', 'dark', dict(tip='cream')),
        ('drill', 'brown', 'cream'),
        ('quad', 'brown', 'dark', {}),
        'Spine Barrage|Quill Pod|Ant Drill|Waddlers',
        'BLAST MISSILE DRILL',
        'Hugs by appointment only.',
        1.05,
    ),
    (
        'SPURLOK',
        'Platypus',
        2,
        ('needle', 'brown', 'silver', dict(glow='glowc')),
        ('tent', 'dark', 'glowc', dict(n=2)),
        ('swim', 'brown', 'dark', dict(fin='dark')),
        'Volt Bill|Venom Spur|River Arc|Paddle Tail',
        'SHOCK RUST SHOCK',
        'Nature\'s leftovers, and lethal.',
        1.0,
    ),
    (
        'SNAPPA',
        'Saltie',
        3,
        ('claw', 'green', 'cream', dict(L=9)),
        ('hammer', 'green', 'teal'),
        ('quad', 'green', 'teal', dict(tail='green')),
        'Death Roll|Mud Claw|Tail Maul|Bank Crawl',
        'SMASH SLASH SMASH',
        'Never smile at one.',
        1.25,
    ),
    (
        'SLINKA',
        'Goanna',
        2,
        ('claw', 'dark', 'yellow'),
        ('needle', 'dark', 'yellow', dict(glow='glowg')),
        ('quad', 'dark', 'yellow', dict(tail='dark')),
        'Tongue Lash|Tree Claw|Rot Bite|Scamper',
        'NET SLASH RUST',
        'Steals the snags off your barbie.',
        1.0,
    ),
    (
        'REDDA',
        'Redback',
        3,
        ('net', 'black', 'red', dict(glow='silver')),
        ('needle', 'black', 'red', dict(glow='glowr')),
        ('spider', 'black', 'dark', dict(tip='red')),
        'Web Mind|Silk Shot|Red Kiss|Dunny Legs',
        'TRAP NET RUST',
        'Check under the seat.',
        0.95,
    ),
    (
        'HUNTSA',
        'Huntsman',
        2,
        ('blade', 'tan', 'brown', dict(L=15)),
        ('claw', 'tan', 'brown'),
        ('spider', 'tan', 'brown', dict(tip='rust')),
        'Many Eyes|Wall Dash|Visor Drop|Long Legs',
        'SCAN SLASH JAB',
        'Lives behind your sun visor.',
        0.95,
    ),
    (
        'GALAHAD',
        'Galah',
        3,
        ('drill', 'pink', 'silver', dict(L=16)),
        ('shield', 'silver', 'pink'),
        ('flyer', 'silver', 'pink', dict(feather='pink')),
        'Gallant Crest|Pink Lance|Roost Shield|Parade Wings',
        'BOOST DRILL SHIELD',
        'A noble bird. A bit of a galah.',
        1.1,
    ),
    (
        'CRESTA',
        'Cockatoo',
        2,
        ('horn', 'white', 'yellow'),
        ('claw', 'white', 'dark'),
        ('flyer', 'white', 'silver', dict(feather='yellow')),
        'Screech|Shriek Horn|Seed Cracker|Gale Wings',
        'SHOCK SHOCK SLASH',
        'The 5 am alarm you never set.',
        0.95,
    ),
    (
        'MAJOR',
        'Emu',
        3,
        ('gatling', 'green', 'dark'),
        ('cannon', 'green', 'brown'),
        ('raptor', 'brown', 'grey', dict(claw='dark', tail='brown')),
        'War Brain|Mob Gatling|Field Gun|Quick March',
        'BOOST BURST CANNON',
        'Undefeated since 1932.',
        1.1,
    ),
    (
        'DOZA',
        'Koala',
        2,
        ('claw', 'grey', 'dark'),
        ('tent', 'grey', 'glowg', dict(tip='glowg')),
        ('biped', 'grey', 'silver', dict(chunky=1.25, foot='dark')),
        'Nap Time|Gum Grip|Leaf Sap|Slow Shuffle',
        'DRAIN SLASH DRAIN',
        'Awake four hours a day. Make them count.',
        1.15,
    ),
    (
        'SELFIE',
        'Quokka',
        2,
        ('wrench', 'tan', 'silver'),
        ('dish', 'tan', 'pink', dict(glow='glowr')),
        ('biped', 'tan', 'brown', {}),
        'Big Smile|Patch Paw|Flash Pic|Happy Feet',
        'REBUILD MEND SHOCK',
        'The happiest mechanic alive.',
        1.0,
    ),
    (
        'WHISKA',
        'Bilby',
        2,
        ('drill', 'silver', 'pink'),
        ('net', 'silver', 'pink'),
        ('hover', 'silver', 'pink', dict(glow='glowr')),
        'Night Ears|Burrow Bit|Snare Paw|Moon Skimmer',
        'TRAP DRILL NET',
        'Hears you coming next Tuesday.',
        0.9,
    ),
    (
        'HOWLA',
        'Dingo',
        3,
        ('claw', 'orange', 'dark', dict(L=9)),
        ('claw', 'orange', 'dark', dict(L=9)),
        ('quad', 'orange', 'cream', dict(tail='orange')),
        'Pack Call|Scrub Rip|Dust Bite|Tireless Trot',
        'BOOST SLASH JAB',
        'Never hunts alone.',
        1.05,
    ),
    (
        'GNASHA',
        'Tassie devil',
        3,
        ('saw', 'black', 'silver'),
        ('fist', 'black', 'red', dict(sz=1.1)),
        ('quad', 'black', 'dark', {}),
        'Bone Cruncher|Spin Saw|Grump Fist|Fury Feet',
        'DRILL SMASH JAB',
        'Small. Angry. Loud. Hungry.',
        1.1,
    ),
    (
        'DANGLES',
        'Flying fox',
        3,
        ('horn', 'dark', 'rust', dict(glow='glowr')),
        ('wing', 'dark', 'rust'),
        ('flyer', 'dark', 'rust', dict(feather='orange', span=19)),
        'Sonar|Night Chorus|Nectar Wing|Dusk Wings',
        'SCAN SHOCK DRAIN',
        'Hangs about. Upside down.',
        0.95,
    ),
    (
        'NOAH',
        'White pointer',
        3,
        ('blade', 'steel', 'white'),
        ('pod', 'steel', 'white', dict(tip='red')),
        ('swim', 'steel', 'white', dict(fin='steel')),
        'Jaws of Duty|Fin Cutter|Flare Pod|Patrol Tail',
        'SMASH SLASH MISSILE',
        'Swim between the flags. Or else.',
        1.15,
    ),
    (
        'STINGA',
        'Box jelly',
        3,
        ('tent', 'sky', 'glowc'),
        ('tent', 'sky', 'glowc', dict(n=4)),
        ('hover', 'sky', 'blue', {}),
        'Bell Pulse|Long Sting|Wet Wires|Drift Bell',
        'BLAST SHOCK RUST',
        'Nearly invisible. Totally unfair.',
        0.9,
    ),
    (
        'EIGHTBALL',
        'Blue-ringed',
        3,
        ('tent', 'yellow', 'blue', dict(tip='blue')),
        ('needle', 'yellow', 'blue', dict(glow='glowc')),
        ('spider', 'yellow', 'blue', dict(n=4, tip='blue')),
        'Ring Flash|Tide Whip|Toxic Kiss|Reef Crawl',
        'SHIELD NET RUST',
        'Pretty rings. Do not touch.',
        1.0,
    ),
    (
        'GLIDA',
        'Manta ray',
        3,
        ('wing', 'navy', 'sky'),
        ('beam', 'navy', 'sky'),
        ('hover', 'navy', 'sky', {}),
        'Calm Sea|Ray Wing|Deep Light|Slow Glide',
        'MEND SLASH LASER',
        'Peaceful. Mostly.',
        1.05,
    ),
    (
        'SHELDON',
        'Sea turtle',
        2,
        ('shield', 'green', 'wood'),
        ('cannon', 'green', 'wood'),
        ('swim', 'green', 'wood', dict(fin='green')),
        'Tuck In|Reef Wall|Bubble Gun|Flippers',
        'COVER SHIELD CANNON',
        'In no rush. Never has been.',
        1.35,
    ),
    (
        'LEAFY',
        'Sea dragon',
        3,
        ('wrench', 'orange', 'grass'),
        ('beam', 'orange', 'grass', dict(glow='glowg')),
        ('swim', 'orange', 'grass', dict(fin='grass')),
        'Kelp Crown|Frond Fix|Drift Ray|Weed Sway',
        'REBUILD MEND LASER',
        'Is it a plant? Is it a dragon? Yes.',
        1.0,
    ),
    (
        'CROAKA',
        'Tree frog',
        1,
        ('tent', 'lime', 'red', dict(n=1, tip='red')),
        ('bag', 'lime', 'green'),
        ('biped', 'lime', 'green', dict(foot='orange', toe=1)),
        'Rain Song|Sticky Lick|Pond Lob|Spring Toes',
        'MEND NET SLASH',
        'Sings when it rains. Waiting nine years.',
        0.95,
    ),
    (
        'COILA',
        'Taipan',
        4,
        ('needle', 'tan', 'silver', dict(glow='glowg')),
        ('blade', 'tan', 'cream', dict(L=14)),
        ('serpent', 'tan', 'brown', {}),
        'Cold Stare|Fang Shot|Whip Strike|Sidewinder',
        'SHOCK RUST JAB',
        'Most dangerous thing in any room.',
        1.0,
    ),
    (
        'JUMPA',
        'Bull ant',
        1,
        ('pincer', 'rust', 'black', dict(sz=0.85)),
        ('needle', 'rust', 'black', dict(glow='glowg')),
        ('spider', 'rust', 'black', dict(n=3)),
        'Nest Order|Ant Nip|Acid Dab|Quick March',
        'BOOST SLASH RUST',
        'Small picnic. Big problem.',
        0.9,
    ),
    (
        'FLUTTA',
        'Bogong moth',
        2,
        ('dish', 'brown', 'tan'),
        ('beam', 'brown', 'tan', dict(glow='glowr')),
        ('flyer', 'brown', 'tan', dict(feather='cream')),
        'Lamp Seeker|Dust Cloud|Moon Ray|Dust Wings',
        'SCAN BOOST LASER',
        'Bumps into lights, on purpose.',
        0.85,
    ),
    (
        'SPITTA',
        'Camel',
        3,
        ('cannon', 'tan', 'wood', dict(glow='glowg')),
        ('bag', 'tan', 'red'),
        ('quad', 'tan', 'wood', dict(foot='wood', tail='tan')),
        'Gob Cannon|Dune Gun|Saddle Swing|Sand Ship',
        'CANNON CANNON SMASH',
        'Has never once apologised.',
        1.25,
    ),
    (
        'JUMBUCK',
        'Sheep',
        1,
        ('hammer', 'cream', 'dark'),
        ('shield', 'cream', 'dark'),
        ('quad', 'cream', 'dark', {}),
        'Wool Helm|Ram Maul|Fleece Guard|Trotters',
        'COVER SMASH SHIELD',
        'Fluffy. Unstoppable. Mostly fluffy.',
        1.2,
    ),
    (
        'KELPA',
        'Kelpie',
        2,
        ('wrench', 'rust', 'blue'),
        ('claw', 'rust', 'tan'),
        ('quad', 'rust', 'tan', dict(tail='rust')),
        'Good Dog|Fetch Kit|Round Up|Paddock Run',
        'BOOST MEND SLASH',
        'Will herd sheep, kids and boats.',
        1.0,
    ),
    (
        'PIP',
        'Little penguin',
        2,
        ('pod', 'navy', 'white', dict(tip='cyan')),
        ('wing', 'navy', 'white', dict(L=12)),
        ('swim', 'navy', 'white', dict(fin='orange')),
        'Huddle|Ice Lolly|Flipper Slap|Belly Slide',
        'SHIELD MISSILE JAB',
        'Commutes across the beach at dusk.',
        1.0,
    ),
    (
        'NUBBIN',
        'Pygmy possum',
        3,
        ('wrench', 'silver', 'pink'),
        ('net', 'pink', 'silver'),
        ('wheel', 'pink', 'silver', dict(big=5.4)),
        'Tuck Away|Tiny Fix|Nut Snare|Zip Wheels',
        'REBUILD MEND NET',
        'Weighs less than a biscuit.',
        0.9,
    ),
    (
        'KETTLE',
        'House Cobber',
        3,
        ('wrench', 'copper', 'dark'),
        ('horn', 'copper', 'dark', dict(glow='glowr')),
        ('wheel', 'copper', 'dark', dict(hub='copper', big=5.6)),
        'Warm Welcome|Fix-It Hand|Whistle|Tea Trolley',
        'REBUILD MEND SHIELD',
        'Always has one on the boil.',
        1.1,
    ),
    (
        'SENTRY',
        'Halcyon drone',
        2,
        ('rifle', 'white', 'steel'),
        ('fist', 'white', 'steel'),
        ('hover', 'white', 'steel', dict(glow='glowr')),
        'Watch Unit|Patrol Rifle|Stop Hand|Hover Base',
        'SCAN RIFLE JAB',
        'No opal inside. Nobody home.',
        1.0,
    ),
    (
        'WARDEN',
        'Halcyon heavy',
        4,
        ('cannon', 'navy', 'gold'),
        ('shield', 'navy', 'gold'),
        ('tread', 'navy', 'gold', {}),
        'Lockdown|Order Cannon|Curfew Shield|Siege Treads',
        'BLAST CANNON SHIELD',
        'Says the same three things. Loudly.',
        1.3,
    ),
    (
        'DIPPA',
        'Diprotodon',
        4,
        ('hammer', 'rock', 'gold', dict(sz=1.15)),
        ('shield', 'rock', 'gold', dict(sz=1.1)),
        ('quad', 'rock', 'dark', dict(tail='rock')),
        'Ancient Brow|Boulder Fist|Ice Age Wall|Thunder Feet',
        'COVER SMASH SHIELD',
        'A wombat the size of a ute.',
        1.5,
    ),
    (
        'THYLEO',
        'Marsupial lion',
        4,
        ('claw', 'gold', 'cream', dict(L=11)),
        ('saw', 'gold', 'cream'),
        ('quad', 'gold', 'brown', dict(tail='brown')),
        'Old Roar|Thumb Claw|Bolt Jaw|Ambush Paws',
        'SHOCK SLASH DRILL',
        'King of the trees, long ago.',
        1.15,
    ),
    (
        'DOOMDUCK',
        'Thunder bird',
        5,
        ('beam', 'plum', 'gold', dict(glow='glowr')),
        ('wing', 'plum', 'gold'),
        ('raptor', 'plum', 'gold', dict(claw='gold', tail='plum')),
        'Quack of Doom|Demon Ray|Dread Wing|Doom Stompers',
        'BLAST LASER SLASH',
        'Scientists really call it the Demon Duck.',
        1.25,
    ),
    (
        'DROPBEAR',
        'Drop bear',
        5,
        ('claw', 'dark', 'red', dict(L=12)),
        ('claw', 'dark', 'red', dict(L=12)),
        ('biped', 'dark', 'black', dict(chunky=1.35, foot='black')),
        'Look Up|Plummet Claw|Bark Ripper|Tree Grip',
        'SMASH SLASH DRAIN',
        'Totally real. Ask any local.',
        1.35,
    ),
    (
        'STILLFORM',
        'Blank vessel',
        5,
        ('beam', 'white', 'silver'),
        ('tent', 'white', 'silver', dict(tip='glowc')),
        ('hover', 'white', 'silver', {}),
        'Still Mind|Null Beam|Hush Coil|Quiet Ring',
        'BLAST LASER DRAIN',
        'Perfect. Silent. Lonely.',
        1.3,
    ),
    (
        'STILLWATER',
        'The Engine',
        5,
        ('cannon', 'steel', 'gold'),
        ('tent', 'steel', 'gold', dict(tip='glowr')),
        ('tread', 'steel', 'gold', {}),
        'Not Required|Main Valve|Intake Hose|Foundations',
        'BLAST CANNON DRAIN',
        'A very small one. It only does the garden.',
        1.4,
    ),
]
HPB = (31, 25, 25, 29)


def build_table():
    out = []
    for n, an, tier, r, l, lg, names, acts, blurb, hp in ROWS:
        ps = []
        nm = names.split('|')
        ac = acts.split()
        t = TM[tier]
        for i in range(3):
            a = ACT[AK[ac[i]]]
            pw = a[1] * t if ac[i] != 'REBUILD' else a[1] + tier * 4
            acc = a[2] + (3 if i == 1 else 0) + (tier - 1)
            acc = min(acc, 100)
            ps.append(
                dict(
                    name=nm[i],
                    hp=round(HPB[i] * hp * t),
                    act=AK[ac[i]],
                    pow=round(pw),
                    acc=acc if a[2] else 0,
                    wind=a[3],
                    rec=a[4],
                    uses=(a[5] or (5 if a[1] else 0)) if i == 0 and not a[5] and a[1] else (a[5] if i == 0 else 0),
                )
            )
        # arms never run dry; heads hit a little harder but tire
        if ps[0]['pow'] and ac[0] not in ('REBUILD', 'MEND'):
            ps[0]['pow'] = round(ps[0]['pow'] * 1.12)
        for i in (1, 2):
            if ac[i] == 'MISSILE':
                ps[i]['pow'] = round(ps[i]['pow'] * 0.78)
            if ac[i] in ('SHIELD', 'BOOST', 'SCAN'):
                ps[i]['rec'] += 1
        ty, sp, ev, gu = LT[lg[0]]
        ps.append(
            dict(
                name=nm[3],
                hp=round(HPB[3] * hp * t * (1.2 if ty == 3 else 1)),
                act=ty,
                pow=round(sp + (tier - 1) * 3),
                acc=round(ev + (tier - 1) * 1.5),
                wind=gu,
                rec=0,
                uses=0,
            )
        )
        for p in ps:
            p['tier'] = tier
            p['price'] = [0, 120, 320, 760, 1500, 3200][tier] + (40 * tier if p is ps[0] else 0)
        out.append(dict(name=n, animal=an, tier=tier, parts=ps, blurb=blurb))
        for p in ps:
            assert len(p['name']) <= 15, p['name']
    return out


# ---------- rendering ----------
W = H = 64
PPU, CX, CY = 0.9, 31.5, 68.5
VIEW = (-38, 12)


def sc(f):
    s = Scene()
    f(s)
    return s


def arm_scene(spec, side, aim):
    w, c, c2 = spec[:3]
    kw = spec[3] if len(spec) > 3 else {}

    def f(s):
        with s.at(0, 29.5, 8.6 * side, mz=side < 0):
            arm(s, w, c, c2, aim=aim, **kw)

    return sc(f)


def legs_scene(spec, p):
    return sc(lambda s: LEGS[spec[0]](s, spec[1], spec[2], p=p, **(spec[3] if len(spec) > 3 else {})))


def part_img(s, ppu=PPU, w=W, h=H, cx=CX, cy=CY, view=VIEW, ss=4, **k):
    return pixelize(*s.gbuf(w, h, ppu, view[0], view[1], cx, cy, ss), ss=ss, **k)


def whole_scene(i, aim=0, p=0, gem='glowc', body=('grey', 'dark')):
    """a complete Cobber as one scene (map sprites, portraits, story pictures)"""
    n, an, tier, r, l, lg = ROWS[i][:6]
    s = Scene()
    LEGS[lg[0]](s, lg[1], lg[2], p=p, **(lg[3] if len(lg) > 3 else {}))
    torso(s, *body, gem=gem)
    G_['h_' + n.lower()](s)
    for spec, side in ((l, -1), (r, 1)):
        with s.at(0, 29.5, 8.6 * side, mz=side < 0):
            arm(s, spec[0], spec[1], spec[2], aim=aim, **(spec[3] if len(spec) > 3 else {}))
    return s


def model_images(i):
    """-> dict of 64x64 index images for one model"""
    n, an, tier, r, l, lg = ROWS[i][:6]
    hd = G_['h_' + n.lower()]
    o = {
        'head': part_img(sc(hd)),
        'arm00': part_img(arm_scene(r, 1, 0)),
        'arm01': part_img(arm_scene(r, 1, 1)),
        'arm10': part_img(arm_scene(l, -1, 0)),
        'arm11': part_img(arm_scene(l, -1, 1)),
        'legs0': part_img(legs_scene(lg, 0)),
        'legs1': part_img(legs_scene(lg, 0.8)),
    }
    o['icon'] = part_img(sc(hd), 0.6, 16, 16, 11.4, 58, (-38, 8), cover=0.4)
    whole = lambda *a: whole_scene(i, *a)
    for d, yaw in enumerate((-90, 90, 0)):
        for f, p in enumerate((0, 0.7, -0.7)):
            o['walk%d' % (d * 3 + f)] = part_img(
                whole(0, p), 0.47, 32, 32, 34, 64, (yaw if d < 2 else -12, 14), cover=0.45
            )
    o['face'] = part_img(whole(0, 0), 2.35, 64, 64, 11.6, 59.5, (-46, 6), 3)
    return o


GEMS = ['glowc', 'glowr', 'glowg', 'magenta', 'gold', 'white']


def torso_images():
    return [part_img(sc(lambda s, g=g: torso(s, gem=g))) for g in GEMS]


if __name__ == '__main__':
    import sys, time
    from PIL import Image
    from sdf import to_rgba
    from concurrent.futures import ProcessPoolExecutor

    t = time.time()
    N = len(ROWS)
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(model_images, range(N), chunksize=3))
    T = torso_images()
    print(N, 'models', round(time.time() - t, 1), 's')
    cols = 13
    bg = Image.new('RGBA', (cols * 64, ((N + cols - 1) // cols) * 64 + 110), (126, 160, 140, 255))
    for i, o in enumerate(R):
        im = np.zeros((64, 64), np.int16)
        a = '1' if i % 3 == 1 else '0'
        for k in (o['arm10'], o['legs0'], T[i % 6], o['head'], o['arm0' + a]):
            im = np.where(k > 0, k, im)
        bg.alpha_composite(Image.fromarray(to_rgba(im)), (i % cols * 64, i // cols * 64))
        y = ((N + cols - 1) // cols) * 64
        bg.alpha_composite(Image.fromarray(to_rgba(o['walk%d' % (i % 9)])), (i % 26 * 32, y + i // 26 * 32))
        bg.alpha_composite(Image.fromarray(to_rgba(o['icon'])), (i * 16, y + 70))
    bg.resize((bg.width * 2, bg.height * 2), 0).save(sys.argv[1])
