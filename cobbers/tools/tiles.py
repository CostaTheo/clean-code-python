"""Terrain painter + GBA tile/palette packer. Everything is painted as palette indices (1 + ramp*6 + tone)."""

import random, numpy as np, os, hashlib
from sdf import RID, RNAMES, master_palette
import objs


def I(r, t):
    return 1 + RID[r] * 6 + t


ANIM0 = 1 + len(RNAMES) * 6  # 4 special cycling colours for water, 4 for glow, 4 for the night going past a train
MASTER = master_palette() + [
    (84, 160, 214),
    (104, 180, 224),
    (150, 214, 236),
    (104, 180, 224),
    (120, 255, 240),
    (60, 200, 220),
    (30, 130, 170),
    (60, 200, 220),
    (34, 42, 88),
    (54, 66, 126),
    (96, 116, 182),
    (54, 66, 126),
]
NBLACK = I('black', 0)
# ---------- textures: 32x32 periodic ----------
TEX = {}


def tex(f):
    TEX[f.__name__] = np.array(f(random.Random(f.__name__)), np.int16)
    return f


def flat(c):
    return [[c] * 32 for _ in range(32)]


def stamp(a, x, y, pts):
    for dx, dy, c in pts:
        a[(y + dy) % 32][(x + dx) % 32] = c


def scatter(R, a, n, shapes, grid=8, jit=3):
    cells = [(x, y) for x in range(0, 32, grid) for y in range(0, 32, grid)]
    R.shuffle(cells)
    for x, y in cells[:n]:
        stamp(a, x + R.randint(1, jit + 1), y + R.randint(1, jit + 1), R.choice(shapes))


def tuft(r, lo=2, hi=4):
    return [
        [(0, 0, I(r, lo)), (1, 1, I(r, lo)), (2, 0, I(r, lo)), (0, -1, I(r, hi)), (2, -1, I(r, hi))],
        [(0, 0, I(r, lo)), (1, 0, I(r, lo)), (1, -1, I(r, hi))],
        [(0, 0, I(r, hi)), (1, 1, I(r, lo)), (-1, 1, I(r, lo)), (0, 1, I(r, lo))],
    ]


def natural(r, n, base=3):
    def f(R):
        a = flat(I(r, base))
        scatter(R, a, n, tuft(r, base - 1, base + 1))
        return a

    return f


def speck(r, n, base=3, peb=True):
    def f(R):
        a = flat(I(r, base))
        sh = [[(0, 0, I(r, base - 1))], [(0, 0, I(r, base - 1)), (1, 0, I(r, base - 1))], [(0, 0, I(r, base + 1))]]
        if peb:
            sh.append([(0, 0, I(r, base + 1)), (1, 0, I(r, base + 1)), (0, 1, I(r, base - 1)), (1, 1, I(r, base - 1))])
        scatter(R, a, n, sh, 6, 3)
        return a

    return f


for nm, r, n in (('grass', 'grass', 11), ('dry', 'dry', 10), ('jungle', 'jungle', 13)):
    f = natural(r, n, 3)
    f.__name__ = nm
    tex(f)
for nm, r, n, b in (
    ('earth', 'earth', 16, 3),
    ('sand', 'sand', 13, 3),
    ('dirt', 'tan', 14, 3),
    ('cavef', 'rock', 15, 3),
    ('asphalt', 'grey', 20, 2),
    ('snow', 'snow', 8, 4),
    ('coralf', 'sand', 18, 2),
    ('redcave', 'earth', 16, 2),
    ('mud', 'wood', 14, 2),
):
    f = speck(r, n, b)
    f.__name__ = nm
    tex(f)


@tex
def litter(R):
    a = flat(I('jungle', 2))
    scatter(R, a, 12, tuft('jungle', 1, 3))
    scatter(
        R,
        a,
        9,
        [
            [(0, 0, I('rust', 3)), (1, 0, I('rust', 2))],
            [(0, 0, I('wood', 4))],
            [(0, 0, I('gold', 3)), (0, 1, I('rust', 2))],
        ],
        8,
        5,
    )
    return a


@tex
def paver(R):
    a = flat(I('silver', 3))
    for y in range(32):
        for x in range(32):
            if y % 8 == 7 or (x + (y // 8 % 2) * 8) % 16 == 15:
                a[y][x] = I('silver', 2)
            elif y % 8 == 0 or (x + (y // 8 % 2) * 8) % 16 == 0:
                a[y][x] = I('silver', 4)
    return a


@tex
def brick(R):
    a = flat(I('rust', 4))
    for y in range(32):
        for x in range(32):
            if y % 4 == 3 or (x + (y // 4 % 2) * 4) % 8 == 7:
                a[y][x] = I('rust', 3)
    return a


def planks(r, b=3, h=8):
    def f(R):
        a = flat(I(r, b))
        off = [R.randrange(0, 32, 4) for _ in range(32 // h)]
        for y in range(32):
            for x in range(32):
                if y % h == h - 1:
                    a[y][x] = I(r, b - 1)
                elif y % h == 0:
                    a[y][x] = I(r, b + 1)
                if x == off[y // h] and y % h != h - 1:
                    a[y][x] = I(r, b - 1)
        return a

    return f


f = planks('wood', 4)
f.__name__ = 'boards'
tex(f)
f = planks('tan', 3)
f.__name__ = 'woodf'
tex(f)


def check(r1, t1, r2, t2, n=16):
    def f(R):
        a = flat(I(r1, t1))
        for y in range(32):
            for x in range(32):
                r, t = (r1, t1) if (x // n + y // n) % 2 else (r2, t2)
                a[y][x] = I(r, t - 1) if x % n == n - 1 or y % n == n - 1 else I(r, t)
        return a

    return f


for nm, a in (
    ('tilef', ('white', 4, 'silver', 4)),
    ('labf', ('white', 4, 'white', 3)),
    ('kitchen', ('cream', 4, 'sky', 4, 8)),
    ('metal', ('steel', 3, 'steel', 3)),
    ('dmetal', ('dark', 4, 'dark', 3)),
    ('carpet', ('red', 2, 'red', 2)),
    ('bluec', ('navy', 3, 'navy', 3)),
    ('greenc', ('teal', 2, 'teal', 2)),
    ('marble', ('cream', 4, 'cream', 3)),
    ('purplec', ('plum', 3, 'plum', 3)),
    ('salt', ('white', 4, 'white', 4)),
    ('deepf', ('navy', 2, 'teal', 1)),
):
    f = check(*a)
    f.__name__ = nm
    tex(f)


@tex
def grate(R):
    return [[I('dark', 2) if x % 4 == 0 or y % 4 == 0 else I('black', 2) for x in range(32)] for y in range(32)]


@tex
def ice(R):
    return [
        [
            (
                I('sky', 5)
                if (x + y) % 16 in (0, 1) and x % 16 > 3
                else I('sky', 4) if (x + y) % 16 in (5,) and y % 16 > 6 else I('snow', 3)
            )
            for x in range(32)
        ]
        for y in range(32)
    ]


@tex
def water(R):
    a = flat(I('water', 2))
    for i, (x, y, l) in enumerate(
        [(2, 3, 6), (18, 7, 7), (9, 13, 5), (25, 17, 5), (3, 21, 7), (17, 26, 6), (11, 30, 4), (27, 1, 4)]
    ):
        for k in range(l):
            a[y][(x + k) % 32] = ANIM0 + (k // 2 + i) % 4
        for k in range(1, l - 1):
            a[(y + 1) % 32][(x + k) % 32] = I('water', 1)
    return a


@tex
def glow(R):
    return [
        [ANIM0 + 4 + ((x + y) // 4) % 4 if (x // 2 + y // 2) % 3 == 0 else I('teal', 2) for x in range(32)]
        for y in range(32)
    ]


def conv(dx, dy):
    def f(R):
        return [
            [
                (
                    I('yellow', 3)
                    if ((abs(y % 16 - 7.5) if dx else abs(x % 16 - 7.5)) + (x * dx + y * dy)) % 16 < 3
                    and 2 < (y if dx else x) % 16 < 13
                    else I('dark', 2)
                )
                for x in range(32)
            ]
            for y in range(32)
        ]

    return f


for nm, d in (('convr', (1, 0)), ('convl', (-1, 0)), ('convu', (0, -1)), ('convd', (0, 1))):
    f = conv(*d)
    f.__name__ = nm
    tex(f)


def current(ax, sg):  # undersea currents: cycling colours make the streaks flow
    def f(R):
        a = flat(I('water', 2))
        for y in range(32):
            for x in range(32):
                u, v = (x, y) if ax == 0 else (y, x)
                lane = v // 4
                if v % 4 < 2 and (u + lane * 5) % 16 < 11:
                    a[y][x] = ANIM0 + ((-sg * (u // 4) + lane) & 3)
                elif v % 8 == 6:
                    a[y][x] = I('water', 1)
        return a

    return f


for nm, d in (('currr', (0, 1)), ('currl', (0, -1)), ('currd', (1, 1)), ('curru', (1, -1))):
    f = current(*d)
    f.__name__ = nm
    tex(f)


def rushing(r, t, lanes, sg=-1):  # ground seen from a moving train: cycling colours on a plain ramp
    def f(R):
        a = flat(I(r, t))
        for y in range(32):
            k = (y * 7 + y // 5) % 11
            for x in range(32):
                if k < lanes and (x + y * 9) % 32 < 22 - k * 3:
                    a[y][x] = ANIM0 + 8 + ((-sg * (x // 4) + y // 3) & 3)
                elif k == 7:
                    a[y][x] = I(r, t - 1)
        return a

    return f


f = rushing('navy', 1, 3)
f.__name__ = 'rush'
tex(f)


@tex
def track(R):  # two rows of map make one railway line
    a = speck('grey', 2)(R)
    for y in range(32):
        for x in range(32):
            if 4 <= y < 28 and x % 8 in (1, 2, 3):
                a[y][x] = I('wood', 1 if x % 8 == 3 else 2)
            if y in (8, 22):
                a[y][x] = I('silver', 4)
            elif y in (9, 23):
                a[y][x] = I('steel', 2)
            elif y in (10, 24):
                a[y][x] = I('dark', 1)
    return a


@tex
def flow(R):  # a river with somewhere to be
    a = flat(I('water', 2))
    for y in range(32):
        for x in range(32):
            k = (y * 5 + y // 7) % 9
            if k < 2 and (x + y * 7) % 32 < 17 - k * 6:
                a[y][x] = ANIM0 + ((x // 4 + y // 2) & 3)
            elif k == 5 and (x + y * 11) % 32 < 12:
                a[y][x] = I('water', 1)
    return a


@tex
def roofm(R):  # painted iron, a seam every two paces and a row of rivets
    return [
        [
            I('blue', 1) if x == 0 else I('blue', 4) if x == 1 else I('silver', 2) if x in (4, 28) and y % 8 == 4 else I('blue', 2)
            for x in range(32)
        ]
        for y in range(32)
    ]


@tex
def gustl(R):  # the same roof with the wind going over it
    a = roofm(R)
    for y in range(32):
        if y % 8 in (2, 3, 5):
            for x in range(32):
                if (x + y * 5) % 16 < 9:
                    a[y][x] = ANIM0 + 8 + ((x // 4 + y) & 3)
    return a


# wall faces: 16 wide periodic x 32 tall (two cells), bottom row = floor line
def face_rock(r, lo=1):
    def f(R):
        a = flat(I(r, 2 + lo - 1))
        for y in range(32):
            for x in range(32):
                n = ((x * 7 + (y // 6) * 13) % 32 + (y % 6)) % 13
                a[y][x] = I(r, 3) if n < 4 else I(r, 2) if n < 9 else I(r, 1)
                if y % 6 == 5:
                    a[y][x] = I(r, 1)
        for x in range(32):
            a[0][x] = I(r, 5)
            a[1][x] = I(r, 4)
            a[31][x] = I(r, 0)
            a[30][x] = I(r, 1)
        return a

    return f


def face_panel(r, t, trim, stripe=0):
    def f(R):
        a = flat(I(r, t))
        for y in range(32):
            for x in range(32):
                if stripe and x % 8 < stripe:
                    a[y][x] = I(r, t - 1)
                if y < 3:
                    a[y][x] = I(trim, 4 - y)
                if y > 26:
                    a[y][x] = I(trim, 2 if y < 31 else 0)
                if y == 27:
                    a[y][x] = I(trim, 4)
                if y == 3:
                    a[y][x] = I(r, t - 1)
        return a

    return f


def face_tech(r):
    def f(R):
        a = flat(I(r, 3))
        for y in range(32):
            for x in range(32):
                if x % 16 == 0 or y in (10, 22):
                    a[y][x] = I(r, 1)
                elif x % 16 == 1 or y in (11, 23):
                    a[y][x] = I(r, 4)
                if y in (16, 17) and 4 <= x % 16 <= 11:
                    a[y][x] = I('glowc', 3 if y == 16 else 2)
                if y > 29 or y < 1:
                    a[y][x] = I(r, 0)
        return a

    return f


def face_train(R):
    a = face_panel('wood', 3, 'gold')(R)
    for y in range(4, 24):
        for x in range(3, 29):
            e = x in (3, 28) or y in (4, 23)
            a[y][x] = I('gold', 3) if e else I('navy', 1)
            if not e and x in (4, 5, 6, 25, 26, 27):
                a[y][x] = I('red', 3 if x % 2 else 2)
            elif not e and y in (8, 13, 14, 18, 20) and (x + y * 5) % 16 < 11:
                a[y][x] = ANIM0 + 8 + ((x // 4 + y) & 3)
            elif not e and y > 20:
                a[y][x] = I('navy', 0)
    return a


FACE = {
    'trainw': (None, face_train),
    'cityw': ('brick', face_rock('rust')),
    'cliff': ('grass', face_rock('wood')),
    'redcliff': ('earth', face_rock('earth')),
    'greycliff': ('snow', face_rock('rock')),
    'duncliff': ('sand', face_rock('tan')),
    'cave': (None, face_rock('rock')),
    'redcave': (None, face_rock('earth')),
    'icecave': (None, face_rock('steel')),
    'home': (None, face_panel('cream', 4, 'wood')),
    'homeb': (None, face_panel('sky', 4, 'white', 3)),
    'shopw': (None, face_panel('mint', 4, 'wood', 4)),
    'woodw': (None, face_panel('tan', 3, 'wood', 1)),
    'lab': (None, face_panel('white', 3, 'steel')),
    'tech': (None, face_tech('steel')),
    'dtech': (None, face_tech('dark')),
    'rustw': (None, face_tech('rust')),
    'museumw': (None, face_panel('coral', 2, 'gold', 4)),
    'reefw': (None, face_rock('teal')),
    'jcliff': ('jungle', face_rock('wood')),
}
FTEX = {k: np.array(v[1](random.Random(k)), np.int16) for k, v in FACE.items()}
WOB = [1, 1, 2, 2, 1, 1, 0, 0]


def mask_img(M, crisp=False, ring=1):
    """cell mask -> pixel mask with rounded, slightly wobbly edges"""
    h, w = M.shape
    P = np.pad(M, 1, mode='edge')
    out = np.zeros((h * 16, w * 16), bool)
    yy, xx = np.mgrid[0:8, 0:8]
    if crisp:
        return np.kron(M, np.ones((16, 16), bool)).astype(bool)
    for y in range(h):
        for x in range(w):
            if not M[y, x]:
                continue
            for dy in (0, 1):
                for dx in (0, 1):
                    nh = P[y + 1, x + 1 + (1 if dx else -1)]
                    nv = P[y + 1 + (1 if dy else -1), x + 1]
                    nd = P[y + 1 + (1 if dy else -1), x + 1 + (1 if dx else -1)]
                    # distance outwards 0..7
                    u = xx if dx else 7 - xx
                    v = yy if dy else 7 - yy
                    if nh and nv and nd:
                        q = np.ones((8, 8), bool)
                    elif nh and nv:
                        q = (7 - u) ** 2 + (7 - v) ** 2 > 7
                    elif nh:
                        q = v < 8 - np.array(WOB)[xx]
                    elif nv:
                        q = u < 8 - np.array(WOB)[yy]
                    else:
                        q = u**2 + v**2 < 44
                    out[y * 16 + dy * 8 : y * 16 + dy * 8 + 8, x * 16 + dx * 8 : x * 16 + dx * 8 + 8] = q
    return out


def shift(m, dx, dy):
    o = np.roll(np.roll(m, dx, 1), dy, 0)
    if dx > 0:
        o[:, :dx] = m[:, :1]
    if dx < 0:
        o[:, dx:] = m[:, -1:]
    if dy > 0:
        o[:dy] = m[:1]
    if dy < 0:
        o[dy:] = m[-1:]
    return o


def erode(m):
    return m & shift(m, 1, 0) & shift(m, -1, 0) & shift(m, 0, 1) & shift(m, 0, -1)


def dilate(m):
    return m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)


def darker(a, m, by=1):
    t = (a - 1) % 6
    ok = m & (a > 0) & (a < ANIM0) & (t > by)
    a[ok] -= by
    w = m & (a >= ANIM0) & (a < ANIM0 + 4)
    a[w] = I('water', 1)


def tiled(t, H, W):
    T = TEX[t] if isinstance(t, str) else t
    return np.tile(T, (H // 32 + 1, W // 32 + 1))[:H, :W].copy()


RAMP_OF = {
    'grass': 'grass',
    'dry': 'dry',
    'jungle': 'jungle',
    'earth': 'earth',
    'sand': 'sand',
    'dirt': 'tan',
    'snow': 'snow',
    'litter': 'jungle',
    'cavef': 'rock',
    'redcave': 'earth',
    'coralf': 'sand',
    'mud': 'wood',
    'asphalt': 'grey',
    'paver': 'silver',
    'boards': 'wood',
    'ice': 'sky',
    'salt': 'white',
    'brick': 'rust',
}
CRISP = {
    'paver',
    'boards',
    'asphalt',
    'brick',
    'carpet',
    'bluec',
    'greenc',
    'purplec',
    'metal',
    'dmetal',
    'grate',
    'tilef',
    'labf',
    'kitchen',
    'marble',
    'woodf',
    'convr',
    'convl',
    'convu',
    'convd',
    'glow',
    'deepf',
    'currr',
    'currl',
    'curru',
    'currd',
    'flow',
    'rush',
    'roofm',
    'gustl',
    'track',
}
_oc = {}


def obj_key(n):
    """changes whenever the drawing of this object does"""
    import inspect

    return hashlib.sha1(
        (
            inspect.getsource(objs.OBJ[n]['f'])
            + repr({k: v for k, v in objs.OBJ[n].items() if k != 'f'})
            + inspect.getsource(objs.house)
            + inspect.getsource(objs.render_obj)
        ).encode()
    ).hexdigest()[:16]


def obj_img(n):
    if n not in _oc:
        d = os.path.join(objs.CACHE, 'obj')
        os.makedirs(d, exist_ok=True)
        h = obj_key(n)
        fn = os.path.join(d, n + '_' + h + '.npy')
        if os.path.exists(fn):
            _oc[n] = np.load(fn)
        else:
            _oc[n] = objs.render_obj(n)
            np.save(fn, _oc[n])
    return _oc[n]


def paint(cells, base, mats, walls, wallkind, void, objects, decals, order, face_h=1):
    """cells: HxW material names (None=base). walls/void: bool grids. objects: [(name, cx, cy)] with cx,cy = bottom-left cell of footprint."""
    h, w = cells.shape
    H, W = h * 16, w * 16
    g = tiled(base, H, W)
    br = RAMP_OF.get(base)
    for m in order:
        M = cells == m
        if not M.any():
            continue
        Mx = M.copy()
        if m == 'water':  # let water run under bridges for clean shores
            Mx |= (cells == 'boards') & (
                np.pad(M, 1)[1:-1, 2:] | np.pad(M, 1)[1:-1, :-2] | np.pad(M, 1)[2:, 1:-1] | np.pad(M, 1)[:-2, 1:-1]
            )
        px = mask_img(Mx, m in CRISP)
        t = tiled(m, H, W)
        r = RAMP_OF.get(m, None)
        if m not in CRISP:
            darker(g, dilate(px) & ~px)
        g[px] = t[px]
        e1 = px & ~erode(px)
        e2 = erode(px) & ~erode(erode(px))
        if m == 'water':
            g[e1] = I('water', 5)
            g[e2] = I('water', 4)
            top = px & ~shift(px, 0, 5)
            b = br or 'tan'
            lip = px & ~shift(px, 0, 1)
            g[top] = I('wood' if b in ('grass', 'jungle', 'dry') else b, 2)
            g[px & ~shift(px, 0, 2)] = I('wood' if b in ('grass', 'jungle', 'dry') else b, 1)
            g[top & shift(~top, 0, -1) & px] = I('water', 5)
        elif r and m not in CRISP:
            g[e1] = I(r, 2 if m != 'snow' else 3)
        elif m in ('boards',):
            edge = px & ~erode(px)
            g[edge] = I('wood', 1)
        elif m in ('carpet', 'bluec', 'greenc', 'purplec'):
            g[e1] = I('gold', 3)
        elif r:
            g[e1] = I(r, 1)
    for x, y, k in decals:
        decal(g, x * 16, y * 16, k, x * 7 + y * 13)
    if walls.any():
        top, _ = FACE[wallkind]
        F = FTEX[wallkind]
        T = tiled(top, H, W) if top else None
        wl = np.pad(walls, 1, mode='edge')
        for y in range(h):
            for x in range(w):
                if not walls[y, x]:
                    continue
                k = 0
                while y + k + 1 < h and walls[y + k + 1, x]:
                    k += 1
                if y + k + 1 >= h:
                    k = 99
                X, Y = x * 16, y * 16
                if k < face_h:
                    fy = 32 - (k + 1) * 16 if face_h == 2 else 16
                    a = F[fy : fy + 16, X % 32 : X % 32 + 16].copy()
                    if face_h == 1:
                        a[:2] = F[:2, X % 32 : X % 32 + 16]
                    g[Y : Y + 16, X : X + 16] = a
                    if not wl[y + 1, x]:
                        darker(g[Y : Y + 16, X : X + 16], np.tile(np.arange(16) < 2, (16, 1)), 1)
                    if not wl[y + 1, x + 2]:
                        darker(g[Y : Y + 16, X : X + 16], np.tile(np.arange(16) > 12, (16, 1)), 2)
                elif T is not None:
                    g[Y : Y + 16, X : X + 16] = T[Y : Y + 16, X : X + 16]
                else:
                    g[Y : Y + 16, X : X + 16] = NBLACK
        edge = np.zeros((H, W), bool)
        for y in range(h):
            for x in range(w):
                if walls[y, x]:
                    X, Y = x * 16, y * 16
                    if not wl[y + 1, x]:
                        edge[Y : Y + 16, X] = 1
                    if not wl[y + 1, x + 2]:
                        edge[Y : Y + 16, X + 15] = 1
                    if not wl[y, x + 1]:
                        edge[Y, X : X + 16] = 1
                elif y > 0 and walls[y - 1, x]:
                    darker(g, np.pad(np.ones((3, 16), bool), ((y * 16, H - y * 16 - 3), (x * 16, W - x * 16 - 16))))
        g[edge] = I(
            {'cliff': 'wood', 'jcliff': 'wood', 'redcliff': 'earth', 'greycliff': 'rock', 'duncliff': 'tan'}.get(
                wallkind, 'black'
            ),
            1 if face_h == 1 else 0,
        )
    g[np.kron(void, np.ones((16, 16), bool)).astype(bool)] = NBLACK
    over = np.zeros((H, W), np.int16)
    yy, xx = np.mgrid[0:H, 0:W]
    lst = []
    for n, cx, cy in objects:
        o = objs.OBJ[n]
        im = obj_img(n)
        x0 = cx * 16 - o['mx']
        y1 = (cy + 1) * 16
        lst.append((y1, x0, im, o, cx))
        fl = im[-min(10, len(im)) :]
        if o['w'] == 1 and not o['flat']:
            col = np.nonzero(im.any(0))[0]
            hw = min(13, (col[-1] - col[0]) / 2) if len(col) else 4
            X = cx * 16 + 9
            Y = y1 - 6
            y0, x00 = max(0, Y - 8), max(0, X - 16)
            reg = (slice(y0, Y + 8), slice(x00, X + 18))
            darker(g[reg], ((xx[reg] - X) / hw) ** 2 + ((yy[reg] - Y) / (hw * 0.42 + 1)) ** 2 < 1)
        elif not o['flat']:
            col = np.nonzero(fl.any(0))[0]
            x2 = x0 + (col[-1] if len(col) else 0) + 1
            reg = (slice(max(0, y1 - o['d'] * 16 + 6), min(H, y1)), slice(x2 - 2, min(W, x2 + 6)))
            darker(g[reg], np.ones(g[reg].shape, bool))
    for y1, x0, im, o, cx in sorted(lst, key=lambda a: (a[0], a[1])):
        ih, iw = im.shape
        yt = y1 - ih
        split = y1 - (o['d'] * 16)
        for lay, a, b in ((over, yt, min(split, y1)), (g, max(split, yt), y1)):
            a2, b2 = max(a, 0), min(b, H)
            xa, xb = max(x0, 0), min(x0 + iw, W)
            if a2 >= b2 or xa >= xb:
                continue
            src = im[a2 - yt : b2 - yt, xa - x0 : xb - x0]
            d = lay[a2:b2, xa:xb]
            d[src > 0] = src[src > 0]
            if lay is g:  # things in front also hide overhead parts of things behind
                ov = over[a2:b2, xa:xb]
                ov[src > 0] = 0
    return g, over


def decal(g, X, Y, k, s):
    R = random.Random(s % 5 + 10 * ord(k[0]))
    H, W = g.shape

    def put(x, y, c):
        if 0 <= Y + y < H and 0 <= X + x < W:
            g[Y + y, X + x] = c

    if k.startswith('flower'):
        cols = {
            'flower': ('yellow', 'white', 'pink'),
            'flowerr': ('red', 'coral', 'yellow'),
            'flowerb': ('sky', 'purple', 'white'),
        }[k]
        for x, y in ((3, 4), (10, 3), (6, 10), (12, 11)):
            x += R.randint(-1, 1)
            y += R.randint(-1, 1)
            c = R.choice(cols)
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                put(x + dx, y + dy, I(c, 4))
            put(x, y, I('gold', 3))
            put(x, y + 2, I('grass', 1))
            put(x + 1, y + 2, I('grass', 2))
    elif k in ('tall', 'tallr', 'tallj'):
        r = {'tall': 'grass', 'tallr': 'dry', 'tallj': 'jungle'}[k]
        for j in range(3):
            for i in range(4):
                x = i * 4 + (j % 2) * 2
                y = j * 5 + 3
                for q, (dx, dy) in enumerate(((0, 0), (0, -1), (0, -2), (1, 1), (2, 0), (2, -1), (1, 0))):
                    put(x + dx, y + dy, I(r, 4 if q in (2, 5) else 1 if q in (3, 6) else 2))
    elif k == 'line':
        for x in range(2, 14):
            put(x, 7, I('cream', 4))
            put(x, 8, I('cream', 3))
    elif k == 'linev':
        for y in range(2, 14):
            put(7, y, I('cream', 4))
            put(8, y, I('cream', 3))
    elif k == 'shell':
        for dx, dy, c in ((5, 9, 4), (6, 8, 5), (7, 9, 4), (6, 9, 3), (6, 10, 2)):
            put(dx, dy, I('coral', c))
    elif k == 'crack':
        x, y = 3, 3
        for i in range(11):
            put(x, y, I('earth' if s % 2 else 'grey', 1))
            x += R.randint(0, 1)
            y += R.randint(0, 1)
    elif k == 'rail':
        for x in range(16):
            put(x, 3, I('silver', 3))
            put(x, 4, I('steel', 1))
            put(x, 11, I('silver', 3))
            put(x, 12, I('steel', 1))
        for x in (2, 3, 10, 11):
            for y in (1, 2, 5, 6, 7, 8, 9, 10, 13, 14):
                put(x, y, I('wood', 2))


# ---------- packing ----------
RGB = np.array(MASTER, np.int32)


def coldist(a, b):
    d = RGB[a] - RGB[b]
    return int(2 * d[0] ** 2 + 4 * d[1] ** 2 + 3 * d[2] ** 2)


def pack(layers, npal=13, maxtiles=1023, log=None):
    """layers: list of index images (0 = clear). -> tiles(4bpp nibble arrays), palettes, maps"""
    uniq = {}
    maps = []
    tl = [np.zeros((8, 8), np.int16)]
    uniq[tl[0].tobytes()] = (0, 0)
    for L in layers:
        H, W = L.shape
        B = L.reshape(H // 8, 8, W // 8, 8).transpose(0, 2, 1, 3)
        mp = np.zeros((H // 8, W // 8, 2), np.int32)
        for y in range(H // 8):
            for x in range(W // 8):
                t = np.ascontiguousarray(B[y, x])
                k = t.tobytes()
                if k not in uniq:
                    n = len(tl)
                    tl.append(t.copy())
                    for f, v in ((3, t[::-1, ::-1]), (2, t[::-1]), (1, t[:, ::-1]), (0, t)):
                        uniq[np.ascontiguousarray(v).tobytes()] = (n, f)
                mp[y, x] = uniq[k]
        maps.append(mp)
    remap = list(range(len(tl)))
    if len(tl) > maxtiles:  # merge the least noticeable near-duplicates
        arr = RGB[np.array(tl)].reshape(len(tl), -1).astype(np.float32)
        opq = np.array([(t > 0).ravel() for t in tl])
        use = np.bincount(np.concatenate([m[..., 0].ravel() for m in maps]), minlength=len(tl))
        need = len(tl) - maxtiles
        n2 = (arr**2).sum(1)
        D = n2[:, None] + n2[None] - 2 * arr @ arr.T
        oq = opq.astype(np.float32)
        diff = oq.sum(1)[:, None] + oq.sum(1)[None] - 2 * oq @ oq.T
        D += diff * 1e6
        np.fill_diagonal(D, 1e18)
        alive = np.ones(len(tl), bool)
        if log is not None:
            log.append('merged %d tiles' % need)
        for _ in range(need):
            i, j = divmod(int(D.argmin()), len(tl))
            i, j = (i, j) if use[i] <= use[j] and i != 0 else (j, i)
            remap[i] = j
            D[i, :] = 1e18
            D[:, i] = 1e18
            alive[i] = False
            use[j] += use[i]

        def root(a):
            while remap[a] != a:
                a = remap[a]
            return a

        remap = [root(a) for a in range(len(tl))]
    live = sorted(set(remap))
    new = {o: i for i, o in enumerate(live)}
    cnt = {}
    # colour histograms, dropping near-invisible stray pixels, then weighted k-means style palette fitting
    use = np.zeros(len(tl))
    for m in maps:
        np.add.at(use, np.array(remap)[m[..., 0]], 1)
    nc = len(MASTER)
    D = ((RGB[:, None] - RGB[None]) ** 2 * np.array([2, 4, 3])).sum(2).astype(np.float64)
    hist = []
    for o in live:
        q = tl[o]
        v, c = np.unique(q[q > 0], return_counts=True)
        m = dict(zip(v.tolist(), c.tolist()))
        sub = {}
        while len(m) > 1:
            cost, a, z = min((D[a, z] * m[a], a, z) for a in m for z in m if a != z)
            if len(m) <= 13 and cost > 5200:
                break
            m[z] += m.pop(a)
            sub[a] = z
        for a in list(sub):
            while sub[a] in sub:
                sub[a] = sub[sub[a]]
        if sub:
            q = q.copy()
            for a, z in sub.items():
                q[q == a] = z
            tl[o] = q
        hist.append(m)
    keys = {}
    for i, m in enumerate(hist):
        keys.setdefault(frozenset(m), []).append(i)
    S = sorted(keys, key=lambda s: (-len(s), sorted(s)))
    Wt = np.zeros((len(S), nc))
    for j, s in enumerate(S):
        for i in keys[s]:
            for c, n in hist[i].items():
                Wt[j, c] += n * (1 + min(use[live[i]], 40) ** 0.5)
    pals = []
    asg = np.zeros(len(S), int)
    for j, s in enumerate(S):
        best = min(((len(s - P), -len(P), i) for i, P in enumerate(pals) if len(s | P) <= 15), default=None)
        if best and (best[0] <= 4 or len(pals) >= npal):
            pals[best[2]] |= s
            asg[j] = best[2]
        elif len(pals) < npal and len(s):
            pals.append(set(s))
            asg[j] = len(pals) - 1
        else:
            asg[j] = -1

    def errs():
        E = np.zeros((len(S), len(pals)))
        for i, P in enumerate(pals):
            E[:, i] = Wt @ (D[:, sorted(P)].min(1) if P else np.full(nc, 1e7))
        return E

    if (asg < 0).any():
        bestE = None
        for it in range(14):
            E = errs()
            asg = E.argmin(1)
            tot = E.min(1).sum()
            if bestE is None or tot < bestE[0]:
                bestE = (tot, [set(P) for P in pals], asg.copy())
            for i in range(len(pals)):
                w = Wt[asg == i].sum(0)
                cols = np.nonzero(w)[0]
                if len(cols) == 0:  # reseed an unused palette with the worst-served set
                    j = int(E.min(1).argmax())
                    pals[i] = set(S[j])
                    continue
                if len(cols) <= 15:
                    pals[i] = set(cols.tolist())
                    continue
                P = [int(w.argmax())]
                cur = D[:, P[0]].copy()
                while len(P) < 15:
                    g = (np.maximum(cur[cols, None] - D[np.ix_(cols, cols)], 0) * w[cols, None]).sum(0)
                    k = int(cols[g.argmax()])
                    P.append(k)
                    cur = np.minimum(cur, D[:, k])
                pals[i] = set(P)
        pals, asg = bestE[1], bestE[2]
    err = errs()[np.arange(len(S)), asg] if len(pals) else np.zeros(1)
    where = {s: int(asg[j]) for j, s in enumerate(S)}
    sets = {o: frozenset(hist[i]) for i, o in enumerate(live)}
    if log is not None:
        log.append('%d tiles, %d palettes, mean err %.0f' % (len(live), len(pals), err.sum() / max(Wt.sum(), 1)))
    plist = [[0] + sorted(P) for P in pals]
    lut = []
    for P in plist:
        d = np.zeros(nc, np.uint8)
        q = np.array(P[1:] or [0])
        d[1:] = 1 + D[1:][:, q].argmin(1)
        for c in range(1, nc):
            if c in P:
                d[c] = P.index(c)
        lut.append(d)
    out = []
    tp = []
    for o in live:
        p = where[sets[o]]
        tp.append(p)
        out.append(np.where(tl[o] > 0, lut[p][tl[o]], 0).astype(np.uint8))
    rm = []
    for mp in maps:
        n = np.vectorize(lambda a: new[remap[a]])(mp[..., 0])
        rm.append((n | (mp[..., 1] << 10) | (np.array(tp)[n] << 12)).astype(np.uint16))
    return out, plist, rm


def unpack(tiles, pals, maps):
    """reconstruct RGB exactly as the GBA will show it (for checking)"""
    h, w = maps[0].shape
    im = np.zeros((h * 8, w * 8, 3), np.uint8)
    for mp in maps:
        for y in range(h):
            for x in range(w):
                e = int(mp[y, x])
                t = tiles[e & 1023]
                if e & 1024:
                    t = t[:, ::-1]
                if e & 2048:
                    t = t[::-1]
                P = np.array([MASTER[c] for c in pals[e >> 12]] + [(0, 0, 0)] * 16, np.uint8)
                d = im[y * 8 : y * 8 + 8, x * 8 : x * 8 + 8]
                d[t > 0] = P[t[t > 0]]
    return im
