"""Original cast: one 3D description per person -> overworld walker frames and 64x64 portraits with expressions."""

import math, numpy as np
from sdf import *

HC = (0, 0, 0)  # head centre in head space; face looks to +X; skull radius about 10


def spikes(s, mat, lst):
    for a, b, r1, r2 in lst:
        s.cap(mat, a, b, r1, r2)


def hair_cap(s, c, back=0, low=0):
    """skull cap that leaves the face open"""
    s.ell(c, -1.2, 1.6, 0, 10.6, 10.4, 10.9).ell(c, 9.5, -5.5, 0, 9.5, 9.5, 9.6, op=2, k=0)
    if back:
        s.ell(c, -3.5, -3 - low, 0, 8, 9 + low, 10.2)


def fringe(s, c, n=5, sweep=0, l=6.5, r=2.9):
    for i in range(n):
        t = (i / (n - 1) - 0.5) * 2
        z = t * 7.8
        s.cap(
            c,
            (5.2 - abs(t) * 2, 8.2 - abs(t) * 1.5, z * 0.8),
            (9.6 - abs(t) * 3.2, 8.4 - l + abs(t) * 1.2, z + sweep),
            r,
            0.8,
        )


def H_short(s, c):
    hair_cap(s, c)
    fringe(s, c, 5, 1.5, 4.8)


def H_spiky(s, c):
    hair_cap(s, c)
    fringe(s, c, 4, 2, 5.5)
    for a, z in ((70, 0), (100, 4), (100, -4), (130, 0), (150, 5), (150, -5), (45, 3), (48, -3)):
        q = math.radians(a)
        s.cap(
            c,
            (6 * math.cos(q), 6 * math.sin(q) + 1, z),
            (14.5 * math.cos(q) - 1.5, 14.5 * math.sin(q) + 1, z * 1.7),
            3.6,
            0.5,
        )


def H_bob(s, c):
    hair_cap(s, c, 1, 1)
    fringe(s, c, 6, 0, 5)
    s.both(lambda q: q.cap(c, (1, 4, 9.2), (2.5, -7.5, 8.8), 3.2, 1.8))


def H_pony(s, c):
    hair_cap(s, c)
    fringe(s, c, 4, -2.5, 5)
    s.sph('red', -10.5, 5, 0, 2).cap(c, (-12, 5, 0), (-16, -2, 0), 3.4, 3.6).cap(
        c, (-16, -2, 0), (-14, -11, 0), 3.4, 0.8
    )


def H_long(s, c):
    hair_cap(s, c, 1, 4)
    fringe(s, c, 5, 2, 5.2)
    s.both(lambda q: q.cap(c, (0, 4, 9.4), (1, -14, 9), 3.3, 1.8)).cap(c, (-6, 0, 0), (-7, -16, 0), 8, 5)


def H_curly(s, c):
    import random

    R = random.Random(4)
    s.ell(c, -2.6, 3, 0, 10.5, 10, 11)
    for i in range(34):
        a, b = R.uniform(0, 6.28), R.uniform(-0.15, 1.4)
        x, y, z = math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)
        if x > 0.55 and y < 0.62:
            continue
        s.sph(c, -2 + x * 11, 2.5 + y * 10.5, z * 11.4, R.uniform(2.8, 3.8))
    fringe(s, c, 5, 0, 3.4, 3)


def H_bun(s, c):
    hair_cap(s, c)
    fringe(s, c, 5, 3, 4.2, 2.6)
    s.sph(c, -5, 12.5, 0, 5)


def H_braids(s, c):
    hair_cap(s, c)
    fringe(s, c, 6, 0, 4.6)

    def f(q):
        for i in range(4):
            q.sph(c, 1 - i * 0.4, -4.5 - i * 3.6, 10.4 + i * 0.3, 2.5 - i * 0.25)
        q.sph('yellow', -0.6, -18, 11.2, 1.5)

    s.both(f)


def H_bald(s, c):
    s.both(lambda q: q.ell(c, -3.5, -0.5, 8.2, 4.5, 4, 2.6))


def H_comb(s, c):
    hair_cap(s, c)
    s.cap(c, (4, 8.4, -7), (6.5, 8, 7), 3.2, 2.4).cap(c, (6, 8, 4), (8.5, 4.2, 8), 2.4, 1)


def H_mohawk(s, c):
    s.ell(c, -1.6, 1.2, 0, 10.2, 9.9, 10.4).ell(c, 9.5, -5, 0, 9.8, 9.8, 10.5, op=2)
    for a in range(35, 175, 20):
        q = math.radians(a)
        s.cap(
            'magenta' if c != 'magenta' else 'cyan',
            (8 * math.cos(q), 8 * math.sin(q) + 1, 0),
            (15.5 * math.cos(q), 15.5 * math.sin(q) + 1, 0),
            3,
            1,
        )


def H_wave(s, c):
    hair_cap(s, c, 1, 0)
    s.cap(c, (4, 9.5, -6), (8.4, 9, 3), 4, 3.4).cap(c, (8.4, 9, 3), (7, 3.5, 9), 3.4, 1.4).cap(
        c, (-6, 6, 6), (-9, -6, 8), 4, 2.4
    )


def H_akubra(s, c, hat='tan', band='brown'):
    hair_cap(s, c)
    s.both(lambda q: q.cap(c, (0, 1, 9), (1, -4, 9), 2.4, 1.4))
    s.cyl(hat, (-1.4, 7.6, 0), (-1.4, 8.8, 0), 16.4, 16, 0.6).cyl(hat, (-1.4, 8, 0), (-1.4, 16.5, 0), 10.2, 8, 2).cyl(
        band, (-1.4, 8.6, 0), (-1.4, 10.8, 0), 10.8, 10.3, 0.3
    ).ell(hat, -0.4, 17.6, 0, 6, 2, 2.2, op=2)


def H_cap(s, c, hat='red', peak='white'):
    hair_cap(s, c, 1, -2)
    s.both(lambda q: q.cap(c, (2, 2, 9), (3, -3, 8.8), 2.2, 1.2))
    s.ell(hat, -0.8, 5.4, 0, 11.2, 8.6, 11.3).box(hat, 0, -3.6, 0, 20, 7.4, 20, 0, op=2).pri(
        peak, [(6, 8.5), (12, 7.6), (18, 3.6), (18, -3.6), (12, -7.6), (6, -8.5)], 0.9, (0, 4.6, 0), (90, 0, 0), rd=0.5
    ).sph(peak, -1, 14, 0, 1.3)


def H_beanie(s, c, hat='teal', peak='yellow'):
    hair_cap(s, c, 1, -1)
    fringe(s, c, 5, 0, 4.4)
    s.ell(hat, -1.4, 5.6, 0, 11, 9.6, 11.2).box(hat, 0, -2.4, 0, 20, 7.4, 20, 0, op=2).tor(
        peak, -1.4, 5.8, 0, 10.2, 1.8
    ).sph(peak, -2, 15.6, 0, 3)


def H_hard(s, c, hat='yellow', peak='yellow'):
    hair_cap(s, c)
    s.ell(hat, -0.8, 5.6, 0, 11.6, 9.4, 11.6).box(hat, 0, -2.8, 0, 20, 7.8, 20, 0, op=2).cyl(
        peak, (0.8, 4.7, 0), (0.8, 5.7, 0), 13.6, 13, 0.4
    ).cap(peak, (-9, 12, 0), (7, 13, 0), 1.6)


def H_hood(s, c, hat='pink', peak='silver'):
    """Flock galah hoodie: pink hood, pale crest"""
    s.ell(hat, -1.6, 0.8, 0, 12, 12.6, 12.3).ell(hat, 9.6, -2, 0, 8.6, 9.6, 9.2, op=2)
    fringe(s, c, 4, 1, 4)
    for i in range(4):
        s.cap(peak, (1 - i * 3, 12.4 - i * 0.6, 0), (-2 - i * 4.4, 19.5 - i * 2.6, 0), 2, 0.6)
    s.both(lambda q: q.sph('black', 5.6, 9, 6, 1.5))


def H_scarf(s, c, hat='magenta', peak='gold'):
    s.ell(hat, -1.2, 1, 0, 11.2, 11.2, 11.3).ell(hat, 10, -3.4, 0, 9, 10, 9.6, op=2).cap(
        hat, (-7, -6, 0), (-8, -14, 0), 7, 5
    ).cap(hat, (2, -10.5, -6), (2, -10.5, 6), 3.4)
    fringe(s, c, 3, 2, 2.4, 2)


def H_visor(s, c, hat='steel', peak='glowc'):
    H_short(s, c)
    s.box(hat, 3, 1.6, 0, 7.4, 2.2, 10.4, 1).box(peak, 9.4, 1.6, 0, 1.6, 1.5, 8, 0.6)


HAIR = {k[2:]: v for k, v in list(globals().items()) if k.startswith('H_')}


def beard(s, c, kind):
    if kind == 'full':
        s.ell(c, 2.6, -7.6, 0, 7.6, 5.8, 7.9).ell(c, 11, -1.4, 0, 6, 4.2, 7.4, op=2).cap(
            c, (8.9, -3.6, -3.4), (8.9, -3.6, 3.4), 1.6
        )
    if kind == 'mo':
        s.both(lambda q: q.cap(c, (9.8, -3.3, 0.4), (8.2, -4.4, 4.8), 1.5, 0.7))
    if kind == 'goat':
        s.cap(c, (8.4, -7.8, 0), (8, -11, 0), 2, 0.9)


def head(s, p):
    k = p.get('skin', 'skin')
    s.ell(k, 0, 0, 0, 9.6, 9.8, 9.3).ell(k, 3.4, -4.4, 0, 6.6, 5.8, 6.8, op=1, k=3).sph(
        k, 10, -1.9, 0, 1.15, op=1, k=1.2
    )
    s.both(lambda q: q.ell(k, -0.4, -1, 9.2, 2, 2.7, 1.4))
    h = p.get('hair', 'short')
    a = [p['hat'], p.get('hat2', 'white')] if 'hat' in p else []
    HAIR[h](s, p.get('hc', 'brown'), *a)
    if p.get('beard'):
        beard(s, p.get('bc', p.get('hc', 'brown')), p['beard'])
    if p.get('glasses'):
        g = p['glasses']
        s.both(lambda q: q.tor(g, 9.4, 0.3, 4, 2.9, 0.55, (0, 18, 90)).cap(g, (8, 0.6, 6.6), (0, 0.6, 9.8), 0.5)).cap(
            g, (10.3, 0.6, -1.2), (10.3, 0.6, 1.2), 0.5
        )
    if p.get('phones'):
        s.both(lambda q: q.cyl(p['phones'], (-0.4, -0.6, 8.8), (-0.4, -0.6, 12), 3.8, 3.2, 1)).tor(
            p['phones'], -1.4, 0.6, 0, 11.6, 1.2, (0, 0, 90)
        )
    if p.get('earring'):
        s.both(lambda q: q.sph(p['earring'], 0, -4.6, 10.2, 1.3))


def bust(s, p):
    """shoulders for portraits, head space"""
    k = p.get('skin', 'skin')
    c, c2 = p.get('top', 'blue'), p.get('top2', 'white')
    w = p.get('w', 1.0)
    s.cap(k, (-1.5, -7, 0), (-2, -15, 0), 4.2, 4.6).ell(c, -3, -23, 0, 9.5 * w, 9, 15 * w).both(
        lambda q: q.sph(c, -3, -19.5, 12.5 * w, 6 * w)
    )
    o = p.get('coat')
    if o:
        s.both(
            lambda q: q.ell(o, -3.4, -23, 9 * w, 10.2 * w, 9.4, 9.2 * w)
            .sph(o, -3, -19.2, 13 * w, 6.5 * w)
            .cap(o, (-1, -12.6, 5.8), (7, -21, 4.4), 2, 1.6)
        )
    else:
        s.tor(c2, -1.6, -14.2, 0, 5.4, 1.5)
    if p.get('tie'):
        s.cap(p['tie'], (5.4, -16, 0), (8.2, -26, 0), 1.4, 2)
    if p.get('strap'):
        s.both(lambda q: q.cap(p['strap'], (-1, -12.6, 8 * w), (7, -25, 7 * w), 1.6))
    if p.get('scarfc'):
        s.tor(p['scarfc'], -1, -12.8, 0, 6, 2.8)


def body(s, p, ph=0, drop=0):
    """tiny overworld body, feet at y=0, head centre about y=27"""
    k = p.get('skin', 'skin')
    c, c2 = p.get('top', 'blue'), p.get('top2', 'white')
    b, sh = p.get('leg', 'navy'), p.get('shoe', 'brown')
    w = p.get('w', 1.0)
    o = p.get('coat')
    for z, q in ((3.3 * w, ph), (-3.3 * w, -ph)):
        lift = max(0, -q) * 2.2
        s.cap(b, (0, 9, z), (q * 4.6, 3.6 + lift, z), 3 * w, 2.5).ell(sh, q * 5 + 0.9, 1.9 + lift, z, 3.7, 2, 2.7)
    if p.get('skirt'):
        s.cyl(p['skirt'], (0, 5, 0), (0, 12, 0), 7.4 * w, 4.4 * w, 1)
    s.ell(o or c, 0, 13, 0, 5 * w, 6.4, 6.4 * w)
    if o:
        s.ell(c, 2.3 * w, 13, 0, 3.6 * w, 6, 2.6)
    for z, q in ((7.1 * w, -ph), (-7.1 * w, ph)):
        s.cap(o or c, (0, 16.4, z * 0.92), (q * 4, 11.2, z * 1.1), 2.6, 2.3).sph(k, q * 5.2, 9.2, z * 1.1, 2.1)
    if p.get('pack'):
        s.box(p['pack'], -5.6 * w, 13.4, 0, 2.8, 5, 5, 1.6)
    if p.get('scarfc'):
        s.tor(p['scarfc'], 0, 18, 0, 4, 2.2)


def walker(p, face, ph, W=16, H=32, ppu=None):
    """face: 0 down, 1 up, 2 right"""
    s = Scene()
    k = p.get('size', 1.0)
    ppu = ppu or 0.565 * k
    bob = -0.9 if ph else 0
    body(s, p, ph)
    s.at(0, 27.2 + bob, 0)
    head(s, p)
    s.pop()
    yaw = {0: -90, 1: 90, 2: 0}[face]
    g = s.gbuf(W, H, ppu, yaw, 14, W / 2 / ppu, (H - 2.2) / ppu, 4)
    im = pixelize(*g, cover=0.46, inner=3.4, prio=(p.get('skin', 'skin'),))
    R = (rot('x', 14) @ rot('y', yaw))[:3, :3]

    def px(x, y, z):
        v = R @ np.array([x, y + 27.2 + bob, z])
        return v[0] * ppu + W / 2, H - 2.2 - v[1] * ppu

    ink = 1 + RID['black'] * 6 + 1
    if face != 1 and not p.get('noeye'):
        for z in ((-4.3, 4.3) if face == 0 else (4.6,)):
            x, y = px(8.2, 0.2, z)
            x = int(math.floor(x)) if z < 0 or face == 2 else int(math.ceil(x)) - 1
            y = int(round(y)) - 1
            im[y, x] = ink
            im[y + 1, x] = ink
            if p.get('glasses') and face == 0:
                im[y, x + (1 if z < 0 else -1)] = 1 + RID[p['glasses']] * 6 + 2
    return im


# ---- portraits ----
EYE = {  # w sclera, i iris, d iris dark, l lash, h highlight, . skip
    'open': ["llllll", "lwiiwl", ".whdiw", ".widdw", ".wiiw.", "..ll.."],
    'happy': ["......", ".llll.", "llllll", "l....l", "......", "......"],
    'angry': ["l.....", "lllll.", ".wddwl", ".wihdw", "..wiw.", "......"],
    'sad': ["....ll", "..lll.", ".wiiwl", ".whddw", ".wiiw.", "..ll.."],
    'shock': [".llll.", "lwwwwl", "lwddwl", "lwhdwl", "lwwwwl", ".llll."],
}
MOUTH = {
    'open': ["m....m", ".mmmm."],
    'happy': ["mmmmmm", "mrrrrm", ".mrrm.", "..mm.."],
    'angry': [".mmmm.", "m....m"],
    'sad': ["..mmm.", ".m...m"],
    'shock': [".mmm.", "mrrrm", "mrrrm", ".mmm."],
}
BROW = {'open': (0, 0), 'happy': (1, 0), 'angry': (-1.6, 1), 'sad': (1.5, -1), 'shock': (2.4, 0)}


def portrait(p, ex='open', W=64, H=64, yaw=-62, ppu=1.72):
    s = Scene()
    head(s, p)
    bust(s, p)
    w = p.get('w', 1.0)
    cy = 21.4
    cx = W / 2 / ppu + 0.8
    g = s.gbuf(W, H, ppu, yaw, 4, cx, cy, 3)
    im = pixelize(*g, ss=3, inner=2.4)
    R = (rot('x', 4) @ rot('y', yaw))[:3, :3]

    def px(x, y, z):
        v = R @ np.array([x, y, z])
        return (v[0] + cx) * ppu, (cy - v[1]) * ppu

    def c(r, t):
        return 1 + RID[r] * 6 + t

    ic = p.get('eye', 'brown')
    hc = p.get('bc', p.get('hc', 'brown'))
    sk = p.get('skin', 'skin')
    blink = p.get('lash', 0)
    col = {
        'w': c('white', 5),
        'i': c(ic, 3),
        'd': c(ic, 1),
        'l': c('black', 0),
        'h': c('white', 5),
        'm': c(sk, 0),
        'r': c('red', 2),
    }

    def stamp(a, x, y, flip=False, cols=None):
        for j, r in enumerate(a):
            r = r[::-1] if flip else r
            for i, ch in enumerate(r):
                if ch != '.' and 0 <= y + j < H and 0 <= x + i < W:
                    im[y + j, x + i] = (cols or col)[ch]

    sets = EYE[ex]
    for z in (-4.1, 4.1):
        x, y = px(9, 0.3, z)
        a = sets
        far = z < 0
        if far:
            a = [r[0:2] + r[3:] for r in sets]  # narrower far eye
        if far and ex not in ('happy',):
            a = [r if 'h' in r or 'h' not in q else r for r, q in zip(a, sets)]
        fl = far
        X = int(round(x - len(a[0]) / 2))
        Y = int(round(y - 3))
        stamp(a, X, Y, fl)
        if blink:
            im[Y, X - 1 if not far else X + len(a[0])] = c('black', 0)
        dy, tl = BROW[ex]
        bw = len(a[0]) + 1
        for i in range(bw):
            t = (i / (bw - 1) - 0.5) * 2
            t = t if not far else -t
            by = int(round(Y - 3 - dy + tl * t * 1.3))
            bx = X + i - (0 if not far else 1)
            if 0 <= by < H and im[by, bx] and not p.get('nobrow'):
                im[by, bx] = c(hc, 1)
                if p.get('thick'):
                    im[by - 1, bx] = c(hc, 2)
    x, y = px(9.3, -5.1, 0.2)
    m = MOUTH[ex]
    if not p.get('nomouth'):
        stamp(m, int(round(x - len(m[0]) / 2)), int(round(y - len(m) / 2)))
    if p.get('freckle'):
        for z, yy in ((-5.6, -2.4), (-4.2, -3.2), (4.4, -2.4), (5.8, -3.1), (3.2, -3.2)):
            x, y = px(8.6, yy, z)
            im[int(y), int(x)] = c(sk, 1)
    return im


CAST = {
    'tully_a': dict(
        skin='skin',
        hair='spiky',
        hc='brown',
        eye='green',
        top='teal',
        top2='yellow',
        leg='tan',
        shoe='red',
        pack='red',
        strap='red',
        freckle=1,
    ),
    'tully_b': dict(
        skin='skin2',
        hair='pony',
        hc='black',
        eye='brown',
        top='orange',
        top2='white',
        leg='navy',
        shoe='white',
        pack='teal',
        strap='teal',
        lash=1,
    ),
    'pop': dict(
        skin='skin',
        hair='akubra',
        hc='white',
        hat='tan',
        hat2='brown',
        eye='blue',
        beard='full',
        bc='white',
        top='blue',
        coat='brown',
        leg='tan',
        thick=1,
    ),
    'mum': dict(skin='skin', hair='bun', hc='rust', eye='green', top='navy', top2='red', leg='navy', lash=1, freckle=1),
    'banjo': dict(
        skin='skin2',
        hair='cap',
        hc='black',
        hat='yellow',
        hat2='green',
        eye='brown',
        top='green',
        top2='yellow',
        leg='brown',
        w=1.1,
    ),
    'priya': dict(
        skin='skin3',
        hair='braids',
        hc='black',
        eye='brown',
        top='purple',
        top2='cyan',
        leg='dark',
        phones='cyan',
        lash=1,
    ),
    'mac': dict(
        skin='skin', hair='wave', hc='silver', eye='cyan', top='white', coat='navy', leg='dark', shoe='white', lash=1
    ),
    'sterling': dict(
        skin='skin',
        hair='comb',
        hc='grey',
        eye='steel',
        top='white',
        coat='dark',
        tie='cyan',
        leg='dark',
        beard='mo',
        size=1.08,
    ),
    'voss': dict(
        skin='skin', hair='bob', hc='black', eye='red', top='dark', coat='red', leg='black', lash=1, size=1.05
    ),
    'wren': dict(
        skin='skin4',
        hair='curly',
        hc='silver',
        eye='gold',
        top='lime',
        coat='white',
        leg='brown',
        glasses='gold',
        lash=1,
    ),
    'corella': dict(
        skin='skin',
        hair='hood',
        hc='yellow',
        hat='magenta',
        hat2='gold',
        eye='purple',
        top='pink',
        coat='magenta',
        leg='silver',
        lash=1,
        earring='gold',
    ),
    'squawk': dict(skin='skin2', hair='hood', hc='black', eye='brown', top='silver', coat='grey', leg='grey'),
    'crumbs': dict(skin='skin', hair='hood', hc='orange', eye='blue', top='silver', coat='grey', leg='grey', w=1.25),
    'sione': dict(
        skin='skin3',
        hair='hard',
        hc='black',
        eye='brown',
        top='orange',
        top2='silver',
        leg='navy',
        w=1.3,
        beard='goat',
        size=1.1,
    ),
}
CAST.update(
    {
        # show champions
        'nan': dict(
            skin='skin',
            hair='bun',
            hc='white',
            eye='blue',
            top='pink',
            top2='white',
            coat='mint',
            leg='plum',
            skirt='plum',
            glasses='silver',
            earring='white',
        ),
        'pearl': dict(
            skin='skin2',
            hair='cap',
            hc='white',
            hat='white',
            hat2='navy',
            eye='blue',
            top='white',
            coat='navy',
            tie='gold',
            leg='silver',
            skirt='navy',
            lash=1,
            earring='gold',
        ),
        'capjo': dict(
            skin='skin3', hair='cap', hc='silver', hat='red', hat2='yellow', eye='brown', top='yellow', top2='red', leg='red',
            lash=1, earring='gold',
        ),
        'boyd': dict(
            skin='skin', hair='comb', hc='brown', eye='blue', top='white', coat='mint', tie='magenta', leg='navy',
            glasses='black',
        ),
        'tess': dict(
            skin='skin2', hair='akubra', hc='orange', hat='sand', hat2='teal', eye='brown', top='sky', top2='white', leg='navy',
            size=0.92, freckle=1, lash=1,
        ),
        'prompt': dict(
            skin='skin2', hair='comb', hc='black', eye='grey', top='white', coat='red', tie='gold', leg='dark',
            glasses='silver', beard='mo', bc='black',
        ),
        'finch': dict(
            skin='skin', hair='bald', hc='white', eye='blue', top='cream', coat='plum', tie='green', leg='grey',
            glasses='gold',
        ),
        'colin': dict(
            skin='skin2', hair='akubra', hc='white', hat='tan', hat2='gum', eye='blue', top='tan', top2='gold', leg='tan',
            beard='mo', bc='white',
        ),
        'pike': dict(
            skin='skin',
            hair='long',
            hc='silver',
            eye='brown',
            top='gum',
            top2='tan',
            leg='brown',
            beard='full',
            glasses='steel',
        ),
        'voula': dict(
            skin='skin',
            hair='cap',
            hc='black',
            hat='navy',
            hat2='gold',
            eye='brown',
            top='white',
            coat='green',
            tie='gold',
            leg='navy',
            lash=1,
            earring='gold',
        ),
        'kai': dict(
            skin='skin3',
            hair='long',
            hc='black',
            eye='teal',
            top='teal',
            top2='coral',
            leg='navy',
            shoe='skin3',
            lash=1,
        ),
        'dot': dict(
            skin='skin4',
            hair='akubra',
            hc='black',
            hat='green',
            hat2='gold',
            eye='brown',
            top='tan',
            top2='green',
            leg='brown',
            scarfc='orange',
            lash=1,
        ),
        'shazza': dict(
            skin='skin',
            hair='mohawk',
            hc='rust',
            eye='green',
            top='black',
            top2='red',
            coat='navy',
            leg='navy',
            w=1.12,
            earring='silver',
            lash=1,
        ),
        'opie': dict(
            skin='skin',
            hair='hard',
            hc='orange',
            hat='orange',
            hat2='orange',
            eye='green',
            top='red',
            top2='white',
            leg='brown',
            glasses='dark',
            freckle=1,
        ),
        'dale': dict(
            skin='skin',
            hair='hard',
            hc='orange',
            hat='lime',
            hat2='lime',
            eye='green',
            top='blue',
            top2='white',
            leg='brown',
            glasses='dark',
            freckle=1,
        ),
        # story people
        'pruitt': dict(
            skin='skin2',
            hair='comb',
            hc='brown',
            eye='brown',
            top='white',
            coat='silver',
            tie='teal',
            leg='grey',
            glasses='dark',
        ),
        'thorne': dict(
            skin='skin',
            hair='beanie',
            hc='grey',
            hat='navy',
            hat2='white',
            eye='steel',
            top='navy',
            top2='white',
            leg='dark',
            beard='full',
            bc='grey',
        ),
        'edie': dict(
            skin='skin',
            hair='akubra',
            hc='gold',
            hat='white',
            hat2='sky',
            eye='cyan',
            top='sky',
            top2='white',
            leg='tan',
            skirt='white',
            lash=1,
        ),
        'mc': dict(
            skin='skin3',
            hair='comb',
            hc='black',
            eye='brown',
            top='white',
            coat='purple',
            tie='gold',
            leg='purple',
            beard='mo',
        ),
        'jules': dict(
            skin='skin2',
            hair='curly',
            hc='brown',
            eye='green',
            top='yellow',
            top2='white',
            coat='teal',
            leg='dark',
            glasses='red',
            lash=1,
        ),
        'guard': dict(
            skin='skin',
            hair='visor',
            hc='black',
            hat='white',
            hat2='glowc',
            eye='cyan',
            top='steel',
            top2='white',
            leg='navy',
            shoe='white',
            nobrow=1,
        ),
        # townsfolk
        'kid': dict(
            skin='skin', hair='short', hc='gold', eye='blue', top='red', top2='white', leg='blue', size=0.84, freckle=1
        ),
        'girl': dict(
            skin='skin3',
            hair='braids',
            hc='black',
            eye='brown',
            top='yellow',
            top2='white',
            leg='magenta',
            skirt='magenta',
            size=0.84,
            lash=1,
        ),
        'tot': dict(
            skin='skin4', hair='curly', hc='black', eye='brown', top='lime', top2='white', leg='orange', size=0.78
        ),
        'farmer': dict(
            skin='skin',
            hair='akubra',
            hc='brown',
            hat='wood',
            hat2='black',
            eye='brown',
            top='red',
            top2='white',
            leg='navy',
            beard='goat',
        ),
        'fisher': dict(
            skin='skin3',
            hair='beanie',
            hc='black',
            hat='orange',
            hat2='white',
            eye='brown',
            top='yellow',
            top2='yellow',
            leg='teal',
            beard='mo',
        ),
        'lady': dict(
            skin='skin2',
            hair='wave',
            hc='brown',
            eye='green',
            top='coral',
            top2='white',
            leg='cream',
            skirt='cream',
            lash=1,
            earring='gold',
        ),
        'gent': dict(
            skin='skin3',
            hair='bald',
            hc='grey',
            eye='brown',
            top='white',
            coat='tan',
            leg='brown',
            glasses='gold',
            beard='mo',
            bc='grey',
        ),
        'surfer': dict(
            skin='skin2', hair='long', hc='gold', eye='sky', top='cyan', top2='magenta', leg='magenta', shoe='skin2'
        ),
        'worker': dict(
            skin='skin2',
            hair='hard',
            hc='brown',
            hat='yellow',
            hat2='yellow',
            eye='brown',
            top='orange',
            top2='silver',
            leg='navy',
        ),
        'steelie': dict(
            skin='skin4',
            hair='hard',
            hc='black',
            hat='white',
            hat2='white',
            eye='brown',
            top='orange',
            top2='silver',
            leg='dark',
            lash=1,
        ),
        'boffin': dict(
            skin='skin',
            hair='pony',
            hc='rust',
            eye='green',
            top='sky',
            coat='white',
            leg='grey',
            glasses='blue',
            lash=1,
        ),
        'clerk': dict(
            skin='skin4', hair='short', hc='black', eye='brown', top='white', top2='white', coat='red', leg='dark'
        ),
        'tourist': dict(
            skin='skin',
            hair='cap',
            hc='brown',
            hat='white',
            hat2='sky',
            eye='blue',
            top='magenta',
            top2='yellow',
            leg='tan',
            glasses='black',
            w=1.1,
        ),
        'oldie': dict(
            skin='skin2',
            hair='bald',
            hc='white',
            eye='grey',
            top='green',
            top2='cream',
            leg='brown',
            beard='full',
            bc='white',
        ),
        'granny': dict(
            skin='skin4',
            hair='scarf',
            hc='silver',
            hat='orange',
            hat2='gold',
            eye='brown',
            top='purple',
            top2='gold',
            leg='brown',
            skirt='purple',
            lash=1,
        ),
        'punk': dict(skin='skin3', hair='mohawk', hc='black', eye='green', top='dark', top2='lime', leg='red'),
        'nurse': dict(skin='skin3', hair='bob', hc='black', eye='brown', top='white', top2='red', leg='white', lash=1),
        'snowie': dict(
            skin='skin2',
            hair='beanie',
            hc='black',
            hat='red',
            hat2='white',
            eye='brown',
            top='sky',
            top2='white',
            coat='blue',
            leg='dark',
            scarfc='red',
        ),
        'digger': dict(
            skin='skin2',
            hair='hard',
            hc='grey',
            hat='copper',
            hat2='copper',
            eye='blue',
            top='tan',
            top2='brown',
            leg='brown',
            beard='full',
            bc='grey',
        ),
        'drover': dict(
            skin='skin4',
            hair='akubra',
            hc='grey',
            hat='dark',
            hat2='red',
            eye='brown',
            top='sky',
            top2='white',
            leg='dark',
            beard='mo',
        ),
        'scarfy': dict(
            skin='skin2',
            hair='scarf',
            hc='black',
            hat='teal',
            hat2='gold',
            eye='brown',
            top='plum',
            top2='gold',
            leg='dark',
            lash=1,
        ),
    }
)
NAMES = dict(
    tully_a='Tully',
    tully_b='Tully',
    pop='Pop',
    mum='Mum',
    banjo='Banjo',
    priya='Priya',
    mac='Mac',
    sterling='Sterling',
    voss='Director Voss',
    wren='Dr Wren',
    corella='Boss Corella',
    squawk='Squawk',
    crumbs='Crumbs',
    sione='Big Sione',
    nan='Nan Beryl',
    voula='Voula',
    pearl='Captain Pearl',
    pike='Pike',
    capjo='Captain Jo',
    boyd='Mr Boyd',
    tess='Tess',
    prompt='Mr Prompt',
    finch='Mr Finch',
    colin='Colin',
    kai='Kai',
    dot='Ranger Dot',
    shazza='Shazza',
    opie='Opie',
    dale='Dale',
    pruitt='Pruitt',
    thorne='Keeper Thorne',
    edie='Edie',
    mc='Announcer',
    jules='Jules',
    guard='Halcyon Guard',
    kid='Kid',
    girl='Girl',
    tot='Littlie',
    farmer='Farmer',
    fisher='Fisher',
    lady='Local',
    gent='Gent',
    surfer='Surfer',
    worker='Worker',
    steelie='Steelworker',
    boffin='Boffin',
    clerk='Shopkeeper',
    tourist='Tourist',
    oldie='Old-timer',
    granny='Gran',
    punk='Punk',
    nurse='Nurse',
    snowie='Skier',
    digger='Miner',
    drover='Drover',
    scarfy='Traveller',
)
PITCH = dict(
    tully_a=118,
    tully_b=130,
    pop=66,
    mum=112,
    banjo=100,
    priya=140,
    mac=92,
    sterling=60,
    voss=88,
    wren=96,
    corella=120,
    squawk=150,
    crumbs=54,
    sione=50,
    nan=134,
    voula=116,
    pearl=90,
    pike=62,
    capjo=100,
    boyd=94,
    tess=146,
    prompt=102,
    finch=58,
    colin=54,
    kai=108,
    dot=104,
    shazza=86,
    opie=124,
    dale=124,
    pruitt=110,
    thorne=52,
    edie=120,
    mc=80,
    jules=128,
    guard=74,
    kid=150,
    girl=160,
    tot=170,
    farmer=70,
    fisher=64,
    lady=116,
    gent=68,
    surfer=90,
    worker=74,
    steelie=98,
    boffin=122,
    clerk=84,
    tourist=94,
    oldie=58,
    granny=126,
    punk=78,
    nurse=114,
    snowie=88,
    digger=56,
    drover=62,
    scarfy=118,
)
MAIN = [
    k
    for k in CAST
    if k
    not in (
        'kid',
        'girl',
        'tot',
        'farmer',
        'fisher',
        'lady',
        'gent',
        'surfer',
        'worker',
        'steelie',
        'boffin',
        'clerk',
        'tourist',
        'oldie',
        'granny',
        'punk',
        'nurse',
        'snowie',
        'digger',
        'drover',
        'scarfy',
        'guard',
        'mc',
    )
]
if __name__ == '__main__':
    import sys
    from PIL import Image

    n = len(CAST)
    cols = 7
    bg = Image.new('RGBA', (cols * 66, (n + cols - 1) // cols * 66 + 74), (96, 120, 150, 255))
    for i, (k, p) in enumerate(CAST.items()):
        bg.alpha_composite(
            Image.fromarray(to_rgba(portrait(p, ['open', 'happy', 'angry', 'sad', 'shock'][i % 5]))),
            (i % cols * 66 + 1, i // cols * 66 + 1),
        )
    y = (n + cols - 1) // cols * 66 + 4
    for i, (k, p) in enumerate(CAST.items()):
        for j, (f, ph) in enumerate(((0, 0), (2, 1))):
            bg.alpha_composite(Image.fromarray(to_rgba(walker(p, f, ph))), (i * 33 % 460 + j * 16, y))
        if i < 5:
            for j, (f, ph) in enumerate(((0, 1), (1, 0), (1, 1), (2, 0))):
                bg.alpha_composite(Image.fromarray(to_rgba(walker(p, f, ph))), (i * 70 + j * 16, y + 36))
    bg.resize((bg.width * 3, bg.height * 3), 0).save(sys.argv[1])
