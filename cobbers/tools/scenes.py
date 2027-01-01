"""Painted battle backdrops (240x104) and story pictures (240x128). Everything is generated here; no outside art."""

import math, random, numpy as np
from PIL import Image
from sdf import *
import game, people, models, tiles, objs

MP = np.array(tiles.MASTER, np.float32)
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47


def C(h):
    h = h.lstrip('#')
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], np.float32)


def new(w=240, h=104):
    return np.zeros((h, w, 3), np.float32)


def grad(im, y0, y1, cols, dith=10):
    H, W = im.shape[:2]
    cols = [C(c) for c in cols]
    n = len(cols) - 1
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / max(1, y1 - y0 - 1) * n + np.tile(BAY[y % 4], W // 4 + 1)[:W] * dith / 100 * n
        t = np.clip(t, 0, n - 1e-4)
        k = t.astype(int)
        f = (t - k)[:, None]
        a = np.array(cols)
        im[y] = a[k] * (1 - f) + a[k + 1] * f


def noise(seed, n, o=4, p=0.5, per=60):
    R = random.Random(seed)
    out = np.zeros(n)
    amp = 1
    x = np.arange(n)
    for k in range(o):
        m = int(n / per * 2**k) + 4
        v = np.array([R.uniform(-1, 1) for _ in range(m + 2)])
        t = x / per * 2**k
        i = t.astype(int)
        f = t - i
        f = f * f * (3 - 2 * f)
        out += amp * (v[i] * (1 - f) + v[i + 1] * f)
        amp *= p
    return out


def hills(im, base, amp, col, seed, rim=None, per=60, o=4, step=0, tex=None):
    H, W = im.shape[:2]
    h = base - noise(seed, W, o, 0.5, per) * amp
    if step:
        h = np.round(h / step) * step
    c = C(col)
    R = random.Random(seed)
    for x in range(W):
        y = int(h[x])
        im[max(0, y) :, x] = c
        if rim and 0 <= y < H:
            im[y : y + 2, x] = C(rim)
        if tex and y < H:
            for _ in range(3):
                q = R.randint(y + 2, H + 10)
                if q < H:
                    im[q, x] = C(tex)
    return h


def circ(im, x, y, r, col, a=1, ry=None):
    yy, xx = np.mgrid[0 : im.shape[0], 0 : im.shape[1]]
    m = ((xx - x) / r) ** 2 + ((yy - y) / (ry or r)) ** 2 <= 1
    im[m] = im[m] * (1 - a) + C(col) * a


def glow(im, x, y, r, col, a=0.6, ry=None):
    yy, xx = np.mgrid[0 : im.shape[0], 0 : im.shape[1]]
    d = np.sqrt(((xx - x) / r) ** 2 + ((yy - y) / (ry or r)) ** 2)
    k = np.clip(1 - d, 0, 1) ** 1.6 * a
    k = np.clip(
        k + np.tile(BAY, (im.shape[0] // 4 + 1, im.shape[1] // 4 + 1))[: im.shape[0], : im.shape[1]] * 0.08 * (k > 0),
        0,
        1,
    )[..., None]
    im[:] = im * (1 - k) + C(col) * k


def put(im, idx, x, y, tint=None, amt=0, flip=False, scale=1):
    if flip:
        idx = idx[:, ::-1]
    if scale != 1:
        idx = np.kron(idx, np.ones((scale, scale), idx.dtype))
    h, w = idx.shape
    H, W = im.shape[:2]
    x, y = int(x), int(y)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    s = idx[y0 - y : y1 - y, x0 - x : x1 - x]
    c = MP[s]
    if tint:
        c = c * (1 - amt) + C(tint) * amt
    d = im[y0:y1, x0:x1]
    d[s > 0] = c[s > 0]


def obj(im, n, x, y, tint=None, amt=0, flip=False):
    a = tiles.obj_img(n)
    put(im, a, x - a.shape[1] // 2, y - a.shape[0], tint, amt, flip)


def shade(im, x, y, r, a=0.35):
    circ(im, x, y, r, '#101020', a, max(2, r * 0.22))


def stars(im, n, y1, seed=3, cols=('#ffffff', '#b8d4ff', '#ffe8c0')):
    R = random.Random(seed)
    for i in range(n):
        x, y = R.randrange(im.shape[1]), R.randrange(y1)
        im[y, x] = C(R.choice(cols)) * R.uniform(0.45, 1)
        if i % 17 == 0:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= y + dy < y1 and 0 <= x + dx < im.shape[1]:
                    im[y + dy, x + dx] = C('#8098d0')


def clouds(im, n, y0, y1, seed, c='#ffffff', c2='#d8e4f4'):
    R = random.Random(seed)
    for _ in range(n):
        x, y, s = R.randrange(-10, 250), R.randint(y0, y1), R.uniform(0.6, 1.5)
        L = [(R.uniform(-14, 14) * s, R.uniform(-2, 2), R.uniform(4, 8) * s) for _ in range(6)]
        for dx, dy, r in L:
            circ(im, x + dx, y + dy + 2, r, c2, 1, r * 0.55)
        for dx, dy, r in L:
            circ(im, x + dx, y + dy, r * 0.92, c, 1, r * 0.46)


def turf(im, y0, far, near, lo, hi, seed, n=240, tall=1):
    H, W = im.shape[:2]
    grad(im, y0, H, [far, near], 7)
    R = random.Random(seed)
    pts = sorted((y0 + (H - y0) * R.random() ** 1.25, R.randrange(W)) for _ in range(n))
    for y, x in pts:
        k = (y - y0) / (H - y0)
        w = 1 + int(k * 4)
        h = 1 + int(k * 3 * tall)
        y = int(y)
        a, b = C(lo), C(hi)
        for i in range(-w, w + 1, 2):
            for j in range(h):
                X, Y = x + i + (1 if i > 0 else -1 if i < 0 else 0) * (j // 2), y - j
                if 0 <= X < W and y0 <= Y < H:
                    im[Y, X] = b if j == h - 1 else a
        if k > 0.1 and y + 1 < H:
            im[y + 1, max(0, x - w) : x + w + 1] = a * 0.5 + im[y + 1, max(0, x - w) : x + w + 1] * 0.5


def floor(im, y0, a, b, line, vx=120, rows=7, cols=14, shine=None):
    H, W = im.shape[:2]
    grad(im, y0, H, [a, b], 6)
    ys = [y0 + (H - y0) * (i / rows) ** 1.7 for i in range(1, rows)]
    for y in ys:
        im[int(y)] = C(line)
    for i in range(-cols, cols + 1):
        for y in range(y0, H):
            x = int(vx + i * (9 + (y - y0) * 0.62))
            0 <= x < W and im.__setitem__((y, x), C(line))
    if shine:
        for x in range(20, W, 62):
            for y in range(y0 + 4, H, 2):
                q = im[y, max(0, x - 8) : x + 8]
                q[:] = q * 0.78 + C(shine) * 0.22


def wall(im, y1, a, b, seam, n=8, trim=None, lamps=None):
    W = im.shape[1]
    grad(im, 0, y1, [a, b], 6)
    for i in range(n + 1):
        x = min(W - 1, i * W // n)
        im[:y1, x] = C(seam)
        im[:y1, min(W - 1, x + 1)] = im[:y1, min(W - 1, x + 1)] * 0.8 + 48
    if trim:
        im[y1 - 4 : y1] = C(trim)
        im[y1 - 4] = C(trim) * 0.6 + 100
        im[y1 - 1] = C(trim) * 0.5
    if lamps:
        for i in range(n):
            x = (2 * i + 1) * W // (2 * n)
            im[9:12, x - 7 : x + 8] = C(lamps)
            glow(im, x, 12, 22, lamps, 0.35)


def rocks(im, y0, n, seed, col, hi, lo, big=1):
    R = random.Random(seed)
    for _ in range(n):
        k = R.random()
        y = y0 + (im.shape[0] - y0) * k
        r = (2 + k * 6) * big * R.uniform(0.5, 1)
        x = R.randrange(im.shape[1])
        circ(im, x, y, r, lo, 1, r * 0.55)
        circ(im, x - 1, y - 1, r * 0.85, col, 1, r * 0.42)
        circ(im, x - r * 0.3, y - r * 0.25, r * 0.4, hi, 1, r * 0.18)


def stal(im, seed, col, hi, n=16, up=0, hmax=34):
    R = random.Random(seed)
    H, W = im.shape[:2]
    for _ in range(n):
        x, w, h = R.randrange(W), R.randint(4, 11), R.randint(8, hmax)
        for j in range(h):
            q = int(w * (1 - j / h) ** 1.3 / 2 + 0.5)
            y = j if not up else up - j
            if 0 <= y < H:
                im[y, max(0, x - q) : x + q + 1] = C(col)
                im[y, max(0, x - q)] = C(hi)


def crystals(im, pts, cols=('#3ad0e8', '#b8fff0', '#1a6aa0')):
    for x, y, h, lean in pts:
        glow(im, x, y - h * 0.5, h * 1.3, cols[0], 0.4)
        for j in range(h):
            q = max(0, min(j, h * 0.22)) * 0.8 + 0.5
            cx = x + lean * (h - j) / h * 4
            Y = int(y - h + j)
            a, b = int(cx - q), int(cx + q) + 1
            0 <= Y < im.shape[0] and (
                im.__setitem__((Y, slice(max(a, 0), max(b, 0))), C(cols[0])),
                im.__setitem__((Y, slice(max(a, 0), max(int(cx), 0))), C(cols[1])),
                im.__setitem__((Y, slice(max(b - 1, 0), max(b, 0))), C(cols[2])),
            )


# ---------------- battle backdrops ----------------
def b_paddock(rain=0):
    im = new()
    grad(im, 0, 52, ['#5fb4ec', '#a8dcf6', '#e9f6ee'] if not rain else ['#5a7896', '#8ca8bc', '#c0d4d4'])
    clouds(im, 4, 6, 24, 4, *(('#ffffff', '#d4e6f4') if not rain else ('#8a9cb0', '#70849a')))
    hills(im, 40, 7, '#86aec4', 11, per=70)
    hills(im, 46, 5, '#6fa27e', 12, '#8cc08c', 50)
    turf(im, 50, '#8cba5c', '#5c9a46', '#4a8a42', '#b0d870', 5)
    for x, n in ((14, 'gum'), (222, 'gum2'), (196, 'wattle')):
        obj(im, n, x, 60)
    for x in range(44, 190, 16):
        obj(im, 'fence', x, 55)
    return im


def b_beach():
    im = new()
    grad(im, 0, 34, ['#3c9ee8', '#8ed4f8', '#dff6fa'])
    clouds(im, 3, 8, 20, 9)
    grad(im, 33, 54, ['#2a78b8', '#3aa4cc', '#7ad8dc'])
    R = random.Random(2)
    for _ in range(40):
        y = R.randint(35, 50)
        x = R.randrange(240)
        im[y, x : x + R.randint(3, 9)] = C('#c8f4f4')
    grad(im, 53, 104, ['#f4e2b0', '#e6c684'])
    for x in range(240):
        y = int(53 + math.sin(x / 15) * 1.6 + math.sin(x / 6) * 0.6)
        im[49:y, x] = C('#eafcfa') if y > 52 else C('#a8e8e4')
        im[y : y + 2, x] = C('#cdb078')
    for _ in range(90):
        y, x = R.randint(58, 103), R.randrange(240)
        im[y, x : x + 2] = C(R.choice(('#d0ac6c', '#fbf0c8')))
    obj(im, 'palm', 18, 66)
    obj(im, 'palm', 226, 62, None, 0, True)
    obj(im, 'boat', 176, 60)
    return im


def b_city(night=0):
    im = new()
    grad(im, 0, 60, ['#4a8ad8', '#9ccdf0', '#f4e6d8'] if not night else ['#101a40', '#28306a', '#7a4a80'])
    R = random.Random(8)
    if night:
        stars(im, 50, 34)
    for L, (c, w) in enumerate(
        (('#8fb0cc', '#b4cede'), ('#5c7c9c', '#9cc0d8'))
        if not night
        else (('#242c5c', '#5a5a90'), ('#181c40', '#ffd880'))
    ):
        x = -4
        while x < 240:
            bw, bh = R.randint(14, 30), R.randint(18, 42) - L * 6
            y = 56 - bh
            im[y:56, max(x, 0) : x + bw] = C(c)
            for j in range(y + 3, 54, 5):
                for i in range(x + 3, x + bw - 2, 5):
                    if 0 <= i < 239 and R.random() < (0.75 if not night else 0.4):
                        im[j : j + 2, i : i + 2] = C(w)
            x += bw + R.randint(0, 5)
    im[54:58] = C('#50586c')
    grad(im, 58, 104, ['#9aa4b4', '#767e92'] if not night else ['#4a5070', '#363a58'])
    for i in range(-3, 9):
        for y in range(74, 80):
            x = int(120 + (i - 2.5) * 52 * (1 + (y - 74) * 0.02))
            im[y, max(0, x) : max(0, x + 26)] = C('#f2e8c8')
    for y in (60, 100):
        im[y] = C('#5c6478')
    obj(im, 'lamp', 30, 60)
    obj(im, 'lamp', 212, 60)
    obj(im, 'tram', 120, 60)
    return im


def b_cave(c=('#2a3048', '#3c4664', '#566488', '#1a1e30', '#7486ac'), cr=1, seed=3):
    im = new()
    grad(im, 0, 56, [c[3], c[0]])
    hills(im, 30, 12, c[0], seed, None, 30)
    hills(im, 42, 8, c[1], seed + 1, c[2], 24, tex=c[0])
    grad(im, 52, 104, [c[1], c[2], c[1]], 9)
    rocks(im, 56, 26, seed, c[2], c[4], c[0])
    stal(im, seed, c[1], c[2])
    if cr:
        crystals(im, [(26, 62, 20, -1), (36, 64, 13, 1), (206, 60, 24, 1), (219, 64, 15, -1), (120, 52, 10, 0)])
    return im


def b_shallows():
    im = new()
    grad(im, 0, 30, ['#48b0ee', '#b4ecfa'])
    clouds(im, 3, 6, 16, 21)
    hills(im, 31, 2, '#5c98a8', 5, None, 40)
    grad(im, 32, 104, ['#2c94c4', '#4cc8d4', '#86ecdc', '#5cd4d0'])
    R = random.Random(1)
    for _ in range(26):
        y = R.randint(44, 100)
        k = (y - 32) / 72
        circ(
            im, R.randrange(240), y, 4 + k * 11, R.choice(('#e89a8c', '#c884b4', '#f0c890', '#7ab0a0')), 0.34, 2 + k * 3
        )
    for _ in range(120):
        y = R.randint(35, 103)
        k = (y - 32) / 72
        x = R.randrange(240)
        im[y, x : x + int(3 + k * 12)] = C('#dcfff8') * 0.7 + im[y, x % 240] * 0.3
    rocks(im, 46, 7, 4, '#8a7a8c', '#c0a8b0', '#5a5470', 1.3)
    return im


def b_forest():
    im = new()
    grad(im, 0, 60, ['#1c4a3c', '#3c7a54', '#90c078'])
    R = random.Random(6)
    for L, (c, n, w) in enumerate((('#3e7458', 26, 3), ('#27543f', 15, 6), ('#163428', 8, 10))):
        for i in range(n):
            x = int((i + R.random()) * 240 / n)
            im[0 : 58 + L * 2, max(0, x) : x + w] = C(c)
            im[0 : 58 + L * 2, max(0, x) : max(0, x) + 1] = C(c) * 0.7 + 40
    for _ in range(5):
        x = R.randrange(240)
        [
            im.__setitem__(
                (y, slice(max(0, x - y // 3), max(0, x - y // 3 + 9))),
                im[y, max(0, x - y // 3) : max(0, x - y // 3 + 9)] * 0.78 + C('#e8f0a0') * 0.22,
            )
            for y in range(62)
        ]
    for _ in range(70):
        circ(
            im, R.randrange(240), R.randint(-4, 12), R.randint(4, 9), R.choice(('#1c4a34', '#2c6a44', '#184030')), 1, 5
        )
    turf(im, 56, '#4c8a50', '#2c6040', '#1e4a34', '#7cb85c', 9, 260)
    obj(im, 'treefern', 22, 66)
    obj(im, 'treefern', 218, 68, None, 0, True)
    obj(im, 'mushrooms', 60, 62)
    obj(im, 'fern', 180, 62)
    return im


def b_snow():
    im = new()
    grad(im, 0, 50, ['#6c9cdc', '#b8d8f4', '#f4f4fa'])
    hills(im, 30, 14, '#a4b8dc', 31, '#f0f6ff', 50)
    hills(im, 42, 7, '#d4e0f4', 33, '#ffffff', 40)
    turf(im, 50, '#f4f8ff', '#d4e2f6', '#b4c8e8', '#ffffff', 5, 90, 0)
    for x in (16, 44, 204, 228):
        obj(im, 'snowgum' if x % 3 else 'snowpine', x, 62)
    rocks(im, 60, 5, 8, '#9aa8c4', '#f0f6ff', '#70809c')
    return im


def b_salt():
    im = new()
    grad(im, 0, 44, ['#2c78d0', '#88c4f0', '#f8eed8'])
    glow(im, 190, 16, 40, '#fff6d0', 0.8)
    circ(im, 190, 16, 7, '#fffdf0')
    hills(im, 42, 3, '#b49ab0', 7, None, 60)
    grad(im, 44, 104, ['#fdf8f0', '#e6e2e8'])
    R = random.Random(3)
    for i in range(60):
        k = R.random() ** 1.5
        x, y = R.randrange(240), int(46 + k * 56)
        r = 4 + k * 18
        for a in range(6):
            t0, t1 = a * 1.047, (a + 1) * 1.047
            [
                im.__setitem__(
                    (
                        min(103, max(45, int(y + math.sin(t0 + (t1 - t0) * s / 20) * r * 0.3))),
                        int(x + math.cos(t0 + (t1 - t0) * s / 20) * r) % 240,
                    ),
                    C('#ccc4d4'),
                )
                for s in range(21)
            ]
    return im


def b_lab():
    im = new()
    wall(im, 50, '#c8d8ea', '#eef4fb', '#a4b8d0', 8, '#5a7ca8', '#f4ffff')
    [
        (
            im.__setitem__((slice(20, 38), slice(x, x + 26)), C('#16304c')),
            im.__setitem__((slice(22, 36), slice(x + 2, x + 24)), C('#1e5878')),
            [im.__setitem__((y, slice(x + 4, x + 4 + (y * 7) % 17)), C('#78f0e8')) for y in range(24, 35, 3)],
        )
        for x in (17, 77, 137, 197)
    ]
    floor(im, 50, '#dce8f4', '#b4c6dc', '#9cb2cc', shine='#ffffff')
    return im


def b_show(night=0):
    im = new()
    grad(im, 0, 40, ['#3c86d4', '#a4d8f4'])
    hills(im, 30, 4, '#78a8b0', 3)
    R = random.Random(4)
    for r in range(4):
        y = 22 + r * 7
        im[y : y + 7] = C(['#5c4a7c', '#6a5488', '#785e94', '#866aa0'][r])
        for x in range(0, 240, 6):
            c = R.choice(('#f0c0a0', '#b07850', '#e0a078', '#704830'))
            circ(im, x + (r % 2) * 3, y + 2, 2.2, c)
            im[y + 4 : y + 7, max(0, x - 2 + (r % 2) * 3) : x + 3 + (r % 2) * 3] = C(
                R.choice(('#e05050', '#50a0e0', '#f0c040', '#60b860', '#f0f0f0', '#c060c0'))
            )
    im[48:54] = C('#f4f0e4')
    im[53] = C('#a09880')
    [im.__setitem__((slice(48, 54), slice(x, x + 10)), C('#d84848')) for x in range(0, 240, 20)]
    for i in range(13):
        x = i * 20
        [
            im.__setitem__(
                (6 + j + int(3 * math.sin(i * 1.1)), slice(max(0, x + j), x + 14 - j)),
                C(('#f04848', '#ffd040', '#48a8f0', '#60d070')[i % 4]),
            )
            for j in range(7)
        ]
    turf(im, 54, '#a4c864', '#78aa4c', '#649844', '#c4e080', 15, 130)
    if night:
        im[:] = im * 0.42 + C('#1c1c5c') * 0.34
        yy, xx = np.mgrid[0:104, 0:240]
        for x0, k in ((20, 0.9), (88, 0.35), (152, -0.35), (220, -0.9)):
            v = np.clip(1 - np.abs(xx - x0 - yy * k) / (4 + yy * 0.34), 0, 1)[..., None] * 0.5
            im[:] = im * (1 - v) + C('#fff2c0') * v
            circ(im, x0, 1, 5, '#ffffff')
        glow(im, 120, 92, 110, '#fff0c0', 0.5, 34)
        for _ in range(60):
            x, y = R.randrange(238), R.randrange(50)
            im[y, x : x + 2] = C(R.choice(('#ffe070', '#70e0ff', '#ff90b0', '#a0ff90')))
    return im


def b_mill():
    im = new()
    wall(im, 52, '#2a2432', '#5c4040', '#1c1820', 6, '#6c5444')
    R = random.Random(2)
    for x in (30, 120, 210):
        glow(im, x, 40, 34, '#ff8a30', 0.7)
        im[30:50, x - 9 : x + 9] = C('#ffb040')
        im[34:50, x - 6 : x + 6] = C('#fff0a0')
        im[28:31, x - 12 : x + 12] = C('#3c3440')
    for x in (70, 170):
        im[0:52, x : x + 9] = C('#54505c')
        im[0:52, x + 1 : x + 3] = C('#8c8894')
    im[12:16] = C('#48444e')
    im[12] = C('#807c88')
    floor(im, 52, '#6c5c5c', '#443c44', '#342c34', shine='#ffa050')
    return im


def b_outback():
    im = new()
    grad(im, 0, 48, ['#2a80d8', '#7cc4ee', '#fce4bc'])
    clouds(im, 2, 10, 16, 14)
    hills(im, 38, 8, '#b87068', 41, '#d08c74', 46, 2, 6)
    hills(im, 46, 4, '#c8603c', 42, '#e48450', 40)
    turf(im, 50, '#e08448', '#c05a34', '#a44a30', '#f0c070', 8, 150)
    obj(im, 'spinifex', 30, 62)
    obj(im, 'spinifex', 208, 60)
    obj(im, 'deadtree', 224, 66)
    obj(im, 'termite', 12, 64)
    obj(im, 'redboulder', 176, 58)
    return im


def b_mine():
    return b_cave(('#3c2026', '#6c3830', '#a05c40', '#201018', '#d08c58'), 1, 13)


def b_ice():
    return b_cave(('#3c5a94', '#6c94c8', '#acd0ee', '#20305c', '#e8f8ff'), 1, 23)


def b_tower():
    im = new()
    grad(im, 0, 104, ['#0c1230', '#1c2c60', '#4c4a90'])
    stars(im, 120, 60)
    wall(im[40:60], 20, '#3a4a70', '#26345a', '#1a2444', 10, '#6c8cc0')
    for x in range(6, 240, 24):
        im[4:42, x : x + 2] = C('#54689c')
        [im.__setitem__((4 + j, min(239, x + j * 22 // 38)), C('#3c4c7c')) for j in range(38)]
    im[2:5] = C('#7c94c8')
    im[40:42] = C('#9cb8e8')
    floor(im, 58, '#54648c', '#323e64', '#242e50', shine='#88b0ff')
    return im


def b_heart():
    im = new()
    grad(im, 0, 104, ['#140c34', '#3a2468', '#1c5c7c'])
    glow(im, 120, 34, 120, '#60f0e8', 0.6)
    glow(im, 120, 34, 50, '#fff4d0', 0.7)
    R = random.Random(5)
    hills(im, 52, 6, '#2c2050', 7, '#5c4890', 26)
    grad(im, 56, 104, ['#2c4c80', '#1c2c5c'])
    for _ in range(140):
        y = R.randint(57, 103)
        x = R.randrange(240)
        im[y, x : x + R.randint(2, 10)] = (
            C(R.choice(('#58d8e8', '#f0a0d8', '#a0f0b8', '#ffe090'))) * 0.55 + im[y, x] * 0.45
        )
    stal(im, 9, '#241a48', '#6c58a8', 18)
    crystals(
        im, [(18, 70, 34, 1), (34, 66, 20, -1), (204, 68, 30, -1), (224, 72, 38, 1)], ('#c878e0', '#ffe8ff', '#5c3c9c')
    )
    crystals(im, [(50, 62, 14, 1), (188, 62, 16, 1)])
    return im


def b_engine():
    im = new()
    wall(im, 54, '#121a30', '#26385c', '#0c1222', 10, '#48608c')
    glow(im, 120, 26, 70, '#50e0f0', 0.5)
    for r, c in ((24, '#7088b0'), (21, '#1c2844'), (17, '#3cd0e8'), (12, '#1c5c84'), (8, '#c8fff8')):
        circ(im, 120, 28, r, c)
    for x in (18, 52, 186, 220):
        im[0:54, x : x + 7] = C('#40547c')
        im[0:54, x + 1 : x + 3] = C('#8ca8d0')
        [im.__setitem__((y, slice(x - 1, x + 8)), C('#60e8f0')) for y in range(6, 50, 12)]
    floor(im, 54, '#3c5078', '#222e4c', '#54d0e0', shine='#60e8f0')
    return im


def b_deep():
    im = new()
    grad(im, 0, 104, ['#1c6c9c', '#104870', '#0c2c50'])
    R = random.Random(12)
    for _ in range(6):
        x = R.randrange(240)
        [
            im.__setitem__(
                (y, slice(max(0, x + y // 4), max(0, x + y // 4 + 12))),
                im[y, max(0, x + y // 4) : max(0, x + y // 4 + 12)] * 0.85 + C('#9cf0f0') * 0.15,
            )
            for y in range(70)
        ]
    hills(im, 50, 10, '#14406a', 14, None, 30)
    hills(im, 58, 5, '#1c5478', 15, '#3c84a0', 24)
    grad(im, 62, 104, ['#3a7c94', '#245c7c'])
    for x, n in ((20, 'coral1'), (44, 'kelp'), (200, 'kelp'), (222, 'coral2'), (184, 'coral1')):
        obj(im, n, x, 70, '#1c5478', 0.3)
    for _ in range(50):
        circ(im, R.randrange(240), R.randrange(70), R.choice((1, 1, 2)), '#a8f0f4', 0.6)
    rocks(im, 68, 12, 3, '#4a8ca4', '#8cd0dc', '#1c4c6c')
    return im


def b_house():
    im = new()
    wall(im, 52, '#f0e0c0', '#e4cca0', '#dcc090', 12, '#8c5c3c')
    im[14:36, 30:62] = C('#8c5c3c')
    im[16:34, 32:60] = C('#a8e0f8')
    im[16:34, 45:47] = C('#8c5c3c')
    im[12:34, 176:214] = C('#6c4430')
    [
        im.__setitem__(
            (slice(14 + r * 7, 19 + r * 7), slice(179 + i * 4, 182 + i * 4)),
            C(('#d85048', '#48a0d8', '#f0c048', '#60b068')[(i * 3 + r) % 4]),
        )
        for r in range(3)
        for i in range(8)
    ]
    floor(im, 52, '#c08c58', '#a06c40', '#8c5c38', rows=9, cols=0)
    return im


def b_carriage():  # inside the Royal Special at night
    im = new()
    im[:] = C('#6c3830')
    grad(im, 8, 40, ['#0a0c28', '#1c2860'])
    stars(im[8:], 26, 18, 31)
    hills(im[:40], 34, 4, '#0c1030', 8, '#24305c', 40)
    R = random.Random(3)
    for _ in range(18):
        x, y = R.randrange(240), R.randint(14, 36)
        im[y, x : x + R.randint(6, 20)] = C('#5870b0')
    for x in range(-8, 240, 62):
        im[6:42, max(0, x) : x + 14] = C('#7c4434')
        im[6:42, x + 14 : x + 20] = C('#a83038')
        im[6:42, x + 56 : x + 62] = C('#a83038')
        im[6:42, max(0, x) : max(0, x + 1)] = C('#a86444')
    im[0:6] = C('#8c5038')
    im[6:8] = C('#e0b050')
    im[40:42] = C('#e0b050')
    im[42:52] = C('#7c4434')
    floor(im, 52, '#a83c44', '#842c3c', '#6c2034', rows=8, cols=0)
    im[52:54] = C('#3c1c24')
    for x in (26, 88, 150, 212):
        glow(im, x + 22, 4, 24, '#ffe0a0', 0.5, 22)
    return im


def b_roof():  # on top of it
    im = new()
    grad(im, 0, 60, ['#080a24', '#141c4c', '#34407c'])
    stars(im, 120, 46, 12)
    glow(im, 196, 18, 24, '#dce8ff', 0.6)
    circ(im, 196, 18, 8, '#f8fbff')
    hills(im, 48, 6, '#10163c', 8, '#2c3870', 60)
    R = random.Random(4)
    for _ in range(30):
        x, y = R.randrange(240), R.randint(48, 62)
        im[y, x : x + R.randint(8, 40)] = C(R.choice(('#1c2450', '#243064', '#0c1030')))
    clouds(im, 5, 10, 34, 3, '#aab4d8', '#7884b4')
    floor(im, 62, '#2c58a8', '#244890', '#1a3470', rows=7, cols=8, shine='#6c9ce0')
    im[60:62] = C('#e0b050')
    return im


def b_river():  # the deck of the Patience
    im = new()
    grad(im, 0, 44, ['#0c1034', '#283070', '#6c5c9c'])
    stars(im, 80, 30, 14)
    glow(im, 44, 16, 22, '#fff0d0', 0.6)
    circ(im, 44, 16, 7, '#fffbe8')
    hills(im, 40, 4, '#181c44', 5, None, 30)
    R = random.Random(9)
    for x in range(0, 240, 11):
        h = R.randint(8, 20)
        circ(im, x + R.randint(-3, 3), 40 - h // 2, h // 2 + 3, '#10143a', 1, h // 2)
    sea(im, 42, ['#3c4890', '#20306c'], '#9cb4e8', 5, 60)
    im[56:58] = C('#f0f4ff')
    im[50:51] = C('#c8d0e8')
    for x in range(4, 240, 22):
        im[48:60, x : x + 2] = C('#dce4f4')
    floor(im, 60, '#a8703c', '#8c5830', '#744624', rows=9, cols=0)
    return im


BACKS = [
    ('carriage', 2, b_carriage),
    ('roof', 2, b_roof),
    ('river', 2, b_river),
    ('paddock', 0, b_paddock),
    ('beach', 1, b_beach),
    ('city', 2, b_city),
    ('cave', 3, b_cave),
    ('shallows', 4, b_shallows),
    ('forest', 5, b_forest),
    ('snow', 6, b_snow),
    ('salt', 7, b_salt),
    ('lab', 2, b_lab),
    ('show', 0, b_show),
    ('mill', 2, b_mill),
    ('outback', 1, b_outback),
    ('mine', 3, b_mine),
    ('icecave', 6, b_ice),
    ('tower', 2, b_tower),
    ('heart', 3, b_heart),
    ('engine', 2, b_engine),
    ('deep', 4, b_deep),
    ('house', 2, b_house),
    ('citynight', 2, lambda: b_city(1)),
    ('rainpad', 0, lambda: b_paddock(1)),
    ('shownight', 0, lambda: b_show(1)),
]
# ---------------- story pictures ----------------
HERO = ['CASSIUS', 'tully_a']  # replaced per variant: every partner picture is drawn for 3 frames x 2 looks


def person(n, face=1, h=64, ph=0):
    k = h / 42
    return people.walker(people.CAST[n] if isinstance(n, str) else n, face, ph, int(26 * k), h, k)


def bot(n, yaw=-38, h=70, aim=0, p=0, pitch=8, gem='glowc', body=('grey', 'dark')):
    i = [r[0] for r in models.ROWS].index(n)
    k = h / 62
    w = int(58 * k)
    return pixelize(*models.whole_scene(i, aim, p, gem, body).gbuf(w, h, k, yaw, pitch, w / 2 / k, (h - 2) / k, 4))


def silh(im, idx, x, y, col, rim=None, flip=False):
    if flip:
        idx = idx[:, ::-1]
    h, w = idx.shape
    f = idx > 0
    r = f & ~np.roll(f, 1, 0)
    for j in range(h):
        for i in range(w):
            X, Y = int(x + i), int(y + j)
            if f[j, i] and 0 <= X < im.shape[1] and 0 <= Y < im.shape[0]:
                im[Y, X] = C(rim if rim and r[j, i] else col)


def sea(im, y0, cols, sparkle, seed=2, n=140, sx=None):
    grad(im, y0, im.shape[0], cols)
    R = random.Random(seed)
    for _ in range(n):
        k = R.random()
        y = int(y0 + 1 + (im.shape[0] - y0 - 2) * k)
        x = R.randrange(240) if sx is None else int(R.gauss(sx, 10 + k * 46))
        l = int(2 + k * 12)
        if 0 <= x < 240:
            im[y, x : x + l] = C(sparkle) * 0.7 + im[y, x] * 0.3


LOGO = {
    'A': "01110 11111 11011 11011 11111 11011 11011",
    'D': "11110 11111 11011 11011 11011 11111 11110",
    'F': "11111 11000 11000 11110 11000 11000 11000",
    'G': "01111 11111 11000 11011 11011 11111 01111",
    'H': "11011 11011 11011 11111 11011 11011 11011",
    'I': "01110 01110 01110 01110 01110 01110 01110",
    'J': "00011 00011 00011 00011 11011 11111 01110",
    'K': "11011 11011 11110 11100 11110 11011 11011",
    'L': "11000 11000 11000 11000 11000 11111 11111",
    'M': "11011 11111 11111 11011 11011 11011 11011",
    'N': "11011 11011 11111 11111 11111 11011 11011",
    'P': "11110 11011 11011 11111 11110 11000 11000",
    'Q': "01110 11111 11011 11011 11011 11110 01101",
    'T': "11111 11111 01110 01110 01110 01110 01110",
    'U': "11011 11011 11011 11011 11011 11111 01110",
    'V': "11011 11011 11011 11011 11011 01110 00100",
    'W': "11011 11011 11011 11011 11111 11111 11011",
    'X': "11011 11011 01110 01110 01110 11011 11011",
    'Y': "11011 11011 11011 01110 01110 01110 01110",
    'Z': "11111 11111 00011 01110 11000 11111 11111",
    'C': "01111 11111 11000 11000 11000 11111 01111",
    'O': "01110 11111 11011 11011 11011 11111 01110",
    'B': "11110 11011 11011 11110 11011 11011 11110",
    'E': "11111 11000 11000 11110 11000 11000 11111",
    'R': "11110 11011 11011 11110 11110 11011 11011",
    'S': "01111 11000 11000 01110 00011 00011 11110",
}


def logo(im, y, name=game.title):
    """chunky title lettering with a sunset fill, in an arch across the middle"""
    n, k = len(name), min(5, (228 // len(name) - 4) // 5)
    x = (228 - n * (5 * k + 4)) // 2
    big = np.zeros((7 * k + 12, n * (5 * k + 4) + 12), bool)
    for i, ch in enumerate(name):
        for j, r in enumerate(LOGO[ch].split()):
            for q, b in enumerate(r):
                if b == '1':
                    X = 6 + i * (5 * k + 4) + q * k
                    Y = 6 + j * k + round(3 * (abs(2 * i - n + 1) / (n - 1)) ** 2)
                    big[Y : Y + k, X : X + k] = 1

    def dil(m, n):
        for _ in range(n):
            m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
        return m

    rnd = big & ~((big & ~np.roll(big, 1, 0)) & (big & ~np.roll(big, 1, 1)))
    big = rnd
    H, W = big.shape
    o1, o2 = dil(big, 4), dil(big, 2)
    sh = np.roll(o1, 3, 0)
    stops = [C(c) for c in ('#fff6c0', '#ffd24a', '#ff8a34', '#e8403c')]
    for m, c in ((sh, '#1c1230'), (o1, '#2c1c48'), (o2, '#ffffff')):
        ys, xs = np.nonzero(m)
        ok = (ys + y < 128) & (xs + x < 240) & (xs + x >= 0) & (ys + y >= 0)
        im[ys[ok] + y, xs[ok] + x] = C(c)
    for Y, X in zip(*np.nonzero(big)):
        t = min(2.999, max(0, (Y - 6) / (7 * k) * 3 + BAY[Y % 4, X % 4] * 0.3))
        a = int(t)
        c = stops[a] * (1 - (t - a)) + stops[a + 1] * (t - a)
        0 <= X + x < 240 and 0 <= Y + y < 128 and im.__setitem__((Y + y, X + x), c)


def text(im, s, x, y, c, sh='#1c1230', sp=1):
    import font

    w, rows = font.build()
    for ch in s:
        g = rows[ord(ch)]
        for p, col in ((1, sh), (0, c)):
            for j in range(9):
                for i in range(8):
                    if g[j] >> i & 1 and 0 <= y + j + p < im.shape[0] and 0 <= x + i + p < 240:
                        im[y + j + p, x + i + p] = C(col)
        x += w[ord(ch)] + sp
    return x


def p_title():
    im = new(240, 128)
    grad(im, 0, 84, ['#2a1c5c', '#7a3478', '#e0586c', '#ffa458', '#ffe49c'])
    stars(im, 60, 30)
    glow(im, 120, 82, 76, '#fff4c0', 0.8)
    circ(im, 120, 80, 20, '#fff8d8')
    hills(im, 78, 5, '#a8446c', 51, None, 50)
    sea(im, 82, ['#ff9c64', '#c04c7c', '#4c2c70'], '#fff0b0', sx=120)
    hills(im, 104, 5, '#3c1c40', 53, '#8c3854', 70)
    im[112:] = C('#2c1434')
    for n, x, y, h, yaw in (('RUFFIAN', 26, 66, 56, -38), ('DIGBY', 162, 66, 56, -142), ('CASSIUS', 92, 62, 62, -50)):
        b = bot(n, yaw, h)
        shade(im, x + 24, y + h - 1, 20, 0.5)
        put(im, b, x, y)
    logo(im, -2)
    subtitle(im, 45)
    return im


SUB = {
    ' ': "000 000 000 000 000",
    'B': "110 101 110 101 110",
    'C': "111 100 100 100 111",
    'D': "110 101 101 101 110",
    'F': "111 100 110 100 100",
    'G': "111 100 101 101 111",
    'I': "111 010 010 010 111",
    'J': "001 001 001 101 111",
    'K': "101 101 110 101 101",
    'M': "101 111 111 101 101",
    'N': "111 101 101 101 101",
    'Q': "111 101 101 111 001",
    'S': "111 100 111 001 111",
    'U': "101 101 101 101 111",
    'V': "101 101 101 101 010",
    'W': "101 101 111 111 101",
    'X': "101 101 010 101 101",
    'Y': "101 101 010 010 010",
    'Z': "111 001 010 100 111",
    'O': "111 101 101 101 111",
    'P': "111 101 111 100 100",
    'A': "010 101 111 101 101",
    'L': "100 100 100 100 111",
    'H': "101 101 111 101 101",
    'E': "111 100 110 100 111",
    'R': "110 101 110 101 101",
    'T': "111 010 010 010 010",
}


def subtitle(im, y, t=game.subtitle):
    """opal-coloured capitals, 2 px strokes with a dark edge"""
    x = 122 - len(t) * 6
    m = np.zeros((16, len(t) * 12 + 12), bool)
    for i, ch in enumerate(t):
        for j, r in enumerate(SUB[ch].split()):
            for q, b in enumerate(r):
                if b == '1':
                    m[3 + j * 2 : 5 + j * 2, 3 + i * 12 + q * 2 : 5 + i * 12 + q * 2] = 1
    d = m.copy()
    for _ in range(2):
        d = d | np.roll(d, 1, 0) | np.roll(d, -1, 0) | np.roll(d, 1, 1) | np.roll(d, -1, 1)
    cols = [C(c) for c in ('#8cfff0', '#b0ff9c', '#fff0a0', '#ffb8e4', '#a8c8ff')]
    for Y, X in zip(*np.nonzero(d)):
        if 0 <= x + X < 240:
            k = X / 24 % 5
            a = int(k)
            im[y + Y, x + X] = (cols[a] * (1 - k + a) + cols[(a + 1) % 5] * (k - a)) if m[Y, X] else C('#1c1230')


def p_sea():
    im = new(240, 128)
    grad(im, 0, 64, ['#060a24', '#122458', '#2c5c8c'])
    stars(im, 240, 62, 7)
    for i in range(240):
        y = int(26 + math.sin(i / 42) * 11)
        im[max(0, y - 7) : y + 7, i] = im[max(0, y - 7) : y + 7, i] * 0.82 + C('#9cb4f0') * 0.18
    hills(im, 62, 3, '#14284c', 8, None, 50)
    sea(im, 64, ['#2c6c94', '#16406c', '#0a1c40'], '#8cf0f0', n=260)
    R = random.Random(4)
    for _ in range(26):
        x, y = R.randrange(240), R.randint(74, 122)
        c = R.choice(('#7cfff0', '#ffb0e8', '#b4ff9c', '#ffe48c'))
        glow(im, x, y, 9, c, 0.7, 5)
        im[y, x : x + 2] = C('#ffffff')
    return im


def p_opal():
    im = new(240, 128)
    grad(im, 0, 128, ['#1c1420', '#3c2830', '#241820'])
    [im.__setitem__((slice(0, 84), slice(x, x + 2)), C('#18101a')) for x in range(0, 240, 22)]
    im[84:] = C('#6c442c')
    im[84:87] = C('#a87048')
    [im.__setitem__((y,), C('#543220')) for y in (98, 112, 126)]
    glow(im, 120, 74, 120, '#50e8e0', 0.55)
    glow(im, 120, 72, 56, '#ffe8f0', 0.5)
    s = Scene()
    s.box('wood', 0, 5, 0, 20, 5, 13, 1).box('dark', 0, 9, 0, 17, 3, 10, 1).box(
        'wood', -19, 18, 0, 1.6, 11, 13, 1, (0, 0, 14)
    ).box('red', 0, 10.5, 0, 16, 1.5, 9, 1)
    put(im, pixelize(*s.gbuf(110, 70, 2.2, -70, 24, 25, 24, 3), ss=3), 64, 60)
    cols = ('glowc', 'glowg', 'glowr', 'magenta', 'gold')
    s = Scene()
    s.ell('glowc', 0, 0, 0, 9, 11, 7)
    R = random.Random(8)
    for i in range(26):
        a, b = R.uniform(0, 6.28), R.uniform(-1.3, 1.3)
        s.sph(
            cols[i % 5],
            8.2 * math.cos(a) * math.cos(b),
            10.2 * math.sin(b),
            6.2 * math.sin(a) * math.cos(b),
            R.uniform(1.6, 3),
        )
    put(im, pixelize(*s.gbuf(56, 60, 2.3, -60, 6, 12, 13, 3), ss=3, inner=9), 92, 40)
    R = random.Random(3)
    for _ in range(60):
        a = R.uniform(0, 6.28)
        d = R.uniform(34, 90)
        x, y = int(120 + math.cos(a) * d), int(70 + math.sin(a) * d * 0.7)
        0 <= x < 239 and 0 <= y < 127 and im.__setitem__(
            (slice(y, y + 2), slice(x, x + 2)), C(R.choice(('#b8fff4', '#ffd0f0', '#fff0a8')))
        )
    return im


def p_flash():
    im = new(240, 128)
    grad(im, 0, 128, ['#d8f4f4', '#5cb8cc', '#1c5880'])
    R = random.Random(6)
    for _ in range(70):
        k = R.random()
        y = 52 + k * 74
        r = 5 + k * 16
        x = R.randrange(-10, 250)
        circ(im, x, y, r, '#1c4c70', 1, r * 0.5)
        circ(im, x - 1, y - 2, r * 0.9, R.choice(('#5c8ca4', '#7c9cac', '#48788c', '#8c8ca0')), 1, r * 0.42)
        circ(im, x - r * 0.25, y - r * 0.25, r * 0.45, '#a8d4dc', 1, r * 0.16)
    for i in range(24):
        y = 44 + i * 3.4
        [
            im.__setitem__(
                (min(127, int(y + math.sin(x / 13 + i) * 2.4)), x),
                im[min(127, int(y + math.sin(x / 13 + i) * 2.4)), x] * 0.35 + C('#e4ffff') * 0.65,
            )
            for x in range(240)
            if (x + i * 37) % 90 < 52
        ]
    yy, xx = np.mgrid[0:128, 0:240]
    v = np.clip(np.hypot((xx - 120) / 128, (yy - 64) / 74) - 0.55, 0, 1)[..., None] * 1.7
    v = np.clip(v, 0, 1)
    im[:] = im * (1 - v) + C('#f4ffff') * v
    return im


def p_miners():
    im = new(240, 128)
    im[:] = np.kron(b_cave(('#4c3040', '#7c4c44', '#a87858', '#281828', '#e0b080'), 1, 13), np.ones((2, 1, 1)))[30:158]
    glow(im, 120, 40, 110, '#ffd890', 0.5)
    base = dict(leg='tan', shoe='brown', noeye=0)
    young = [
        dict(base, skin='skin', hair='akubra', hc='brown', hat='tan', hat2='brown', top='blue'),
        dict(base, skin='skin4', hair='curly', hc='black', top='lime', glasses='gold'),
        dict(base, skin='skin', hair='comb', hc='brown', top='white', beard='mo', bc='brown'),
    ]
    for p, x in zip(young, (52, 98, 144)):
        shade(im, x + 20, 118, 20)
        put(im, person(p, 0, 68), x, 52)
    crystals(im, [(18, 112, 46, 1), (36, 116, 28, -1), (222, 112, 50, -1), (204, 118, 26, 1)])
    im[:] = im * 0.8 + C('#e8b878') * 0.2
    im[:4] = im[-4:] = C('#f4e8d0')
    im[:, :4] = im[:, -4:] = C('#f4e8d0')
    return im


def p_still():
    im = new(240, 128)
    grad(im, 0, 128, ['#05060f', '#0e1228', '#1a1c3c'])
    [glow(im, x, 0, 60, '#c02840', 0.45, 110) for x in (40, 120, 200)]
    grad(im, 84, 128, ['#1c1e38', '#0c0e1c'])
    R = random.Random(1)
    for r, (y, h, c) in enumerate(((76, 30, '#161a34'), (88, 40, '#0f1228'), (104, 50, '#080a18'))):
        for i, n in enumerate(R.sample([q[0] for q in models.ROWS[:40]], 7 - r)):
            b = bot(n, -60, h)
            silh(im, b, 6 + i * (240 // (7 - r)) + r * 9, y - h + 14, c, '#3c3c6c')
    glow(im, 120, 104, 30, '#60f0f0', 0.6)
    return im


def p_lost():
    im = new(240, 128)
    grad(im, 0, 90, ['#080a20', '#161c44', '#2c2c5c'])
    stars(im, 130, 70, 9)
    grad(im, 90, 128, ['#242848', '#10122c'])
    glow(im, 128, 96, 70, '#90a8e0', 0.4, 30)
    hills(im, 90, 2, '#141834', 3, None, 40)
    put(im, pixelize(*Scene().box('dark', 0, 2, 0, 20, 2, 12, 1).gbuf(90, 20, 1.6, -40, 20, 28, 10, 3), ss=3), 96, 104)
    b = bot(HERO[0], -38, 60, gem='dark')
    put(im, b[:, ::-1], 118, 54, '#1c2048', 0.45)
    put(im, person(HERO[1], 2, 56), 78, 62, '#1c2048', 0.3)
    return im


def p_well():
    im = new(240, 128)
    grad(im, 0, 70, ['#f0a050', '#ffd488', '#fff0c8'])
    circ(im, 60, 22, 11, '#fffdf0')
    glow(im, 60, 22, 60, '#fffbe0', 0.8)
    hills(im, 66, 5, '#d88c5c', 4, None, 50)
    turf(im, 68, '#e0985c', '#b05c38', '#984c30', '#f0c080', 3, 120)
    obj(im, 'windmill', 186, 92)
    obj(im, 'tank', 214, 96)
    obj(im, 'deadtree', 24, 98)
    s = Scene()
    s.cyl('rock', (0, 0, 0), (0, 9, 0), 12, 12, 1).cyl('black', (0, 8, 0), (0, 9.5, 0), 9.5, rd=0.1).cap(
        'wood', (0, 0, 13), (0, 26, 13), 1.2
    ).cap('wood', (0, 0, -13), (0, 26, -13), 1.2).cap('wood', (0, 26, -14), (0, 26, 14), 1.4)
    put(im, pixelize(*s.gbuf(70, 70, 1.7, -60, 18, 20, 32, 3), ss=3), 84, 50)
    edie = dict(skin='skin', hair='akubra', hc='gold', hat='white', hat2='sky', top='sky', skirt='white', leg='tan')
    shade(im, 66, 116, 16)
    put(im, person(edie, 0, 58), 48, 58)
    shade(im, 162, 118, 16)
    put(im, bot('KETTLE', -130, 54), 138, 66)
    im[:] = im * 0.86 + C('#ffe8b8') * 0.14
    return im


def p_heart():
    im = new(240, 128)
    im[:] = np.kron(b_heart(), np.ones((2, 1, 1)))[28:156]
    glow(im, 120, 50, 90, '#a0fff0', 0.7)
    R = random.Random(4)
    cols = ('#58e8f0', '#f4a0e0', '#a0f8b0', '#ffe48c', '#8ca8ff')
    yy, xx = np.mgrid[0:128, 0:240]
    m = ((xx - 120) / 30) ** 2 + ((yy - 46) / 38) ** 2 <= 1
    im[m] = C('#4cc8e0')
    for _ in range(150):
        a, d = R.uniform(0, 6.28), R.random() ** 0.6
        x, y = 120 + math.cos(a) * d * 28, 46 + math.sin(a) * d * 36
        circ(im, x, y, R.uniform(2, 5), R.choice(cols), 0.8, R.uniform(2, 4))
    circ(im, 110, 30, 7, '#ffffff', 0.8, 10)
    put(im, person(HERO[1], 1, 44), 82, 80, '#101038', 0.45)
    put(im, bot(HERO[0], 90, 46), 114, 78, '#101038', 0.45)
    return im


def p_hollow():  # the same room with nobody home
    im = new(240, 128)
    im[:] = np.kron(b_heart(), np.ones((2, 1, 1)))[28:156]
    im[:] = im * 0.8
    glow(im, 120, 46, 60, '#a0fff0', 0.35)
    yy, xx = np.mgrid[0:128, 0:240]
    m = ((xx - 120) / 27) ** 2 + ((yy - 46) / 33) ** 2
    im[m <= 1.25] = C('#58d8e8') * 0.7
    im[m <= 1] = C('#0a0824')
    im[(m <= 0.8) & (yy > 46)] = C('#181040')
    for a in np.linspace(0, 6.28, 15)[:-1]:
        x, y = 120 + math.cos(a) * 30, 46 + math.sin(a) * 37
        glow(im, x, y, 7, '#a0fff0', 0.8)
    for n, x, h in (('banjo', 52, 42), (HERO[1], 78, 44), ('mac', 128, 48), ('priya', 158, 44)):
        put(im, person(n, 1, h), x, 124 - h, '#101038', 0.45)
    return im


def p_mates():  # the same doorway, thirty years later
    im = new(240, 128)
    im[:] = np.kron(b_cave(('#4c3040', '#7c4c44', '#a87858', '#281828', '#e0b080'), 1, 13), np.ones((2, 1, 1)))[30:158]
    glow(im, 120, 40, 110, '#ffd890', 0.5)
    for n, x, h in (('banjo', 30, 62), (HERO[1], 76, 64), ('priya', 120, 64), ('mac', 164, 70)):
        shade(im, x + 20, 118, 18)
        put(im, person(n, 0, h), x, 120 - h)
    b = bot('WHISKA', 30, 40)
    shade(im, 66, 122, 12)
    put(im, b, 50, 84)
    crystals(im, [(14, 112, 46, 1), (30, 116, 28, -1), (224, 112, 50, -1), (210, 118, 26, 1)])
    im[:] = im * 0.9 + C('#e8b878') * 0.1
    im[:4] = im[-4:] = C('#f4e8d0')
    im[:, :4] = im[:, -4:] = C('#f4e8d0')
    return im


def p_dam():  # nine years of everybody's creeks
    im = new(240, 128)
    grad(im, 0, 48, ['#5c9ce0', '#b0dcf4', '#f0fafc'])
    clouds(im, 5, 4, 20, 41, '#ffffff', '#c8dcf0')
    hills(im, 40, 12, '#8ca0c4', 6, '#dce8f8', 34)
    hills(im, 46, 8, '#6c84b0', 11, '#ffffff', 26)
    R = random.Random(6)
    grad(im, 46, 92, ['#a8dcf0', '#3c88c8', '#1c4c94'])
    [
        im.__setitem__((y, slice(x, x + R.randint(3, 14))), im[y, x] * 0.4 + C('#e8fcff') * 0.6)
        for y, x in ((R.randint(48, 89), R.randrange(230)) for _ in range(190))
    ]
    yy, xx = np.mgrid[0:128, 0:240]
    edge = 92 + ((xx - 120) / 120.0) ** 2 * -10
    m = yy >= edge
    im[m] = C('#b8bcc8')
    im[m & (yy > edge + 5)] = C('#8c90a4')
    im[m & (yy > edge + 5) & (xx % 20 < 1)] = C('#70748c')
    im[m & (yy > edge + 5) & (yy % 10 == 0)] = C('#787c94')
    im[m & (yy < edge + 1)] = C('#f4f8ff')
    for n, x, h in (('banjo', 66, 34), (HERO[1], 92, 35), ('mac', 128, 37), ('priya', 154, 35)):
        put(im, person(n, 1, h), x, int(edge[0, x]) - h + 12)
    return im


def p_river():  # the first river in nine years, by gondola
    im = new(240, 128)
    grad(im, 0, 62, ['#2c3470', '#8c6cb0', '#f49c98', '#ffdca0'])
    stars(im, 50, 24, 9)
    hills(im, 52, 10, '#8c84b8', 8, '#f0dcec', 30)
    hills(im, 62, 5, '#4c4878', 4, None, 40)
    R = random.Random(14)
    grad(im, 62, 128, ['#ffd0a0', '#b888b8', '#4c68a8', '#203c78'])
    [
        im.__setitem__((y, slice(x, x + R.randint(3, 16))), im[y, x] * 0.45 + C('#fff4d8') * 0.55)
        for y, x in ((R.randint(63, 126), R.randrange(230)) for _ in range(150))
    ]
    for x in range(0, 240, 9):
        turf(im[:, x : x + 9], 62, '#3c4870', '#3c4870', '#3c4870', '#58608c', x, 2) if 0 else None
    put(im, person('corella', 2, 52), 186, 36)
    put(im, person('priya', 2, 40), 150, 55)
    put(im, bot('KETTLE', -60, 34), 168, 64)
    put(im, person('sterling', 2, 44), 120, 50)
    put(im, person('mac', 2, 41), 98, 54)
    put(im, person(HERO[1], 2, 40), 60, 55)
    put(im, bot(HERO[0], -50, 42), 74, 56)
    put(im, person('banjo', 2, 39), 34, 56)
    put(im, bot('GULP', -50, 34), 20, 66)
    for x in range(8, 232):
        u = (x - 120) / 112
        t = 88 - 5 * abs(u) ** 3
        b = 110 - 15 * abs(u) ** 2.4
        im[int(t) : int(b), x] = C('#1c1430')
        im[int(t) : int(t) + 2, x] = C('#d8a040')
        im[int(t) + 5 : int(t) + 7, x] = C('#883048')
    for k in range(26):
        w = 4 - k // 9
        im[86 - k : 88 - k, 8 - k // 6 + 0 : 8 - k // 6 + w + 2] = C('#1c1430' if k < 20 else '#d8a040')
    for x in range(4, 236):
        h = int(3 + 1.5 * math.sin(x * 0.7))
        u = (x - 120) / 112
        b = int(108 - 13 * min(1, abs(u)) ** 2.4)
        im[b : b + h, x] = im[b : b + h, x] * 0.3 + C('#fff0e0') * 0.7
    return im


def thing(n):
    a = tiles.obj_img(n)
    return a[0] if isinstance(a, tuple) else a


def p_cavalry():  # everybody they ever helped, and a tram
    im = new(240, 128)
    grad(im, 0, 66, ['#3c4c94', '#a878a8', '#ff9c70', '#ffe0a0'])
    glow(im, 206, 60, 90, '#fff0c0', 0.8)
    circ(im, 206, 60, 12, '#fffbe0')
    hills(im, 62, 7, '#8c4c4c', 3, None, 40)
    turf(im, 68, '#c8683c', '#94442c', '#74342c', '#e89058', 4, 150)
    R = random.Random(21)
    a = thing('ute')
    put(im, a, 208, 76 - a.shape[0])
    r, t = thing('roadtrain'), thing('tram')
    y = 96
    for n, x in (('steelie', 36), ('kai', 50), ('sione', 64)):
        put(im, person(n, 0, 34), x, y - 62)
    for n, x in (('opie', 172), ('dot', 186), ('voula', 200), ('nan', 214)):
        put(im, person(n, 0, 34), x, y - 40)
    im[y - 9 : y - 3, 84:238] = C('#4c5068')
    im[y - 9 : y - 8, 84:238] = C('#8c94b0')
    for x in (96, 110, 150, 168, 206, 222):
        circ(im, x, y - 2, 4.4, '#181820')
        circ(im, x, y - 2, 2, '#a8b0c0')
    put(im, t, 92, y - 7 - t.shape[0])
    put(im, r, 6, y + 3 - r.shape[0])
    for _ in range(60):
        x = R.randint(90, 239)
        circ(im, x, R.randint(92, 104), R.randint(3, 9), '#e8b080', 0.3, 2.5)
    for i in range(6):
        shade(im, 20 + i * 40, 123, 9)
        put(im, bot('MAJOR', -46, 38, 0, i % 2), 2 + i * 40, 85)
    return im


def p_sorry(wet=0):  # three old mates, one boat
    im = new(240, 128)
    R = random.Random(5)
    if wet:
        grad(im, 0, 70, ['#4c74c4', '#a8b0e0', '#ffc8b0', '#fff0c8'])
        clouds(im, 5, 8, 30, 8, '#ffe0d0', '#d8a8b8')
        glow(im, 60, 66, 80, '#fff6d0', 0.8)
        circ(im, 60, 64, 12, '#fffbe8')
        hills(im, 66, 3, '#8c6c98', 9, None, 50)
        sea(im, 68, ['#ffd0b0', '#6cb4d0', '#2c6c9c'], '#ffffff', n=240, sx=60)
    else:
        grad(im, 0, 84, ['#080c24', '#1c2454', '#4c4480'])
        stars(im, 130, 78)
        hills(im, 76, 6, '#2c2444', 9, None, 50)
        turf(im, 82, '#5c3440', '#40243c', '#301c34', '#7c4848', 4, 120)
        glow(im, 30, 104, 70, '#ffb060', 0.5)
        c = thing('campfire')
        put(im, c, 22, 112 - c.shape[0])
    for n, x, f in (('wren', 74, 0), ('pop', 106, 0), ('sterling', 138, 0)):
        put(im, person(n, f, 56), x, 40)
    for x in range(46, 198):
        u = (x - 122) / 76
        t = 84 - 9 * abs(u) ** 2.2
        b = 114 - 12 * abs(u) ** 3.4
        im[int(t) : int(b), x] = C('#b06840') * (1 - 0.1 * ((x // 19) % 2))
        im[int(t) : int(t) + 3, x] = C('#f0c890')
        for k in (11, 19):
            im[int(t) + k : int(t) + k + 1, x] = C('#783c2c')
    for i, c in enumerate('SORRY'):
        for k, b in enumerate(objs.FONT35[c]):
            if b == '1':
                im[97 + k // 3 * 2 : 99 + k // 3 * 2, 100 + i * 9 + k % 3 * 2 : 102 + i * 9 + k % 3 * 2] = C('#ffe068')
    if wet:
        for x in range(40, 204):
            h = int(4 + 1.5 * math.sin(x * 0.6))
            u = (x - 122) / 82
            b = int(109 - 9 * abs(u) ** 3)
            im[b : b + h, x] = im[b : b + h, x] * 0.3 + C('#e8f8ff') * 0.7
    return im


def sepia(im, c='#e8b878', a=0.34):
    g = im.mean(2, keepdims=True)
    im[:] = (im * 0.45 + g * 0.55) * (1 - a) + C(c) * a


def frame(im, c='#f4e8d0'):
    im[:4] = im[-4:] = C(c)
    im[:, :4] = im[:, -4:] = C(c)


def boards(
    im, y0, x0, x1, col='#a8744c', dark='#6c4430', lit='#d8a470'
):  # a jetty in perspective, going away to the middle of the picture
    H = im.shape[0]
    for y in range(y0, H):
        k = (y - y0) / (H - y0)
        a, b = int(120 - 9 - (120 - 9 - x0) * k), int(120 + 9 + (x1 - 129) * k)
        u = 1 / (k + 0.06)
        im[y, max(a, 0) : b] = (
            C(dark)
            if int(u * 9) != int(1 / ((y - 1 - y0) / (H - y0) + 0.06) * 9)
            else C(col) * (1 - 0.1 * (int(u * 9) % 2))
        )
        im[y, max(a, 0) : max(a, 0) + 2] = C(lit)


def p_lake():  # a jetty, going out to nowhere, and everybody came
    im = new(240, 128)
    grad(im, 0, 62, ['#3c4c9c', '#b080b0', '#ffa078', '#ffe4b0'])
    clouds(im, 5, 8, 26, 12, '#ffd8c0', '#c890a8')
    glow(im, 60, 60, 80, '#fff0c0', 0.7)
    circ(im, 60, 58, 11, '#fffbe0')
    hills(im, 58, 3, '#9c7c9c', 3, None, 50)
    grad(im, 60, 128, ['#ffeede', '#f0e4ec', '#c8c0dc'])
    R = random.Random(4)
    for _ in range(46):  # cracks in the salt
        x, y = R.randrange(240), R.randint(64, 126)
        for _ in range(R.randint(6, 16)):
            x += R.choice((-1, 1))
            y += R.choice((0, 0, 1))
            im[min(y, 127), x % 240] = C('#a89cc0')
    boards(im, 64, 84, 156)
    for y, h in ((70, 10), (82, 16), (102, 24)):
        k = (y - 64) / 64
        for sx in (-1, 1):
            x = int(120 + sx * (11 + 27 * k))
            im[y - h // 2 : y + h // 3, x : x + 2 + int(k * 3)] = C('#6c4430')
    far = [q[0] for q in models.ROWS[:44]]
    for i in range(26):
        x = R.randint(2, 232)
        x = x if abs(x - 112) > 26 else x + 60
        put(im, bot(R.choice(far), R.choice((-38, 40)), 15), x % 232, R.randint(56, 64))
    ppl = [
        'kid',
        'girl',
        'farmer',
        'fisher',
        'lady',
        'gent',
        'surfer',
        'steelie',
        'granny',
        'punk',
        'snowie',
        'digger',
        'scarfy',
        'drover',
    ]
    for i in range(11):
        x = R.choice((R.randint(0, 74), R.randint(146, 224)))
        shade(im, x + 8, 92 + i % 3, 7)
        put(im, person(R.choice(ppl), R.choice((0, 1, 2)), 27), x, 66 + i % 3)
    for n, x, f in (
        ('corella', 2, 0),
        ('sione', 30, 0),
        ('nan', 54, 0),
        ('voula', 164, 0),
        ('dot', 188, 0),
        ('kai', 212, 0),
    ):
        shade(im, x + 13, 125, 11)
        put(im, person(n, f, 42), x, 85)
    return im


def p_queue():  # nine years old, and next
    im = new(240, 128)
    grad(im, 0, 74, ['#c8b088', '#f0dcb0'])
    circ(im, 200, 22, 12, '#fff8e0')
    hills(im, 70, 4, '#b89870', 6, None, 60)
    turf(im, 74, '#c8a070', '#987048', '#886040', '#e0c090', 4, 120)
    a = thing('bigtap')
    a = a[:, :]
    put(im, a, 176, 104 - a.shape[0])
    put(im, person('gent', 0, 54), 156, 52)
    put(im, person('drover', 2, 54), 126, 54)
    b = thing('bucket')
    put(im, person('girl', 2, 42), 84, 68)
    [put(im, b, x, 112 - b.shape[0]) for x in (74, 106)]
    for i, n in enumerate(('lady', 'farmer', 'oldie')):
        put(im, person(n, 2, 54), 48 - i * 24, 52)
    sepia(im)
    frame(im)
    return im


def p_lights():  # everybody, in the dark, telling it
    im = new(240, 128)
    grad(im, 0, 64, ['#04061a', '#10184a', '#2c2c6c'])
    stars(im, 150, 58, 8)
    circ(im, 190, 26, 15, '#f8f4e0')
    circ(im, 185, 22, 4, '#e0dcc8')
    circ(im, 195, 31, 3, '#e0dcc8')
    glow(im, 190, 26, 46, '#c8d0ff', 0.3)
    hills(im, 62, 2, '#181c40', 3, None, 50)
    grad(im, 64, 128, ['#4c5490', '#343c78', '#20244c'])
    boards(im, 66, 92, 148, '#4c4064', '#2c2440', '#7c6c94')
    R = random.Random(12)
    cols = ('#8cf8f0', '#ffb8e0', '#fff0a0', '#b8a8ff', '#a8ffb0', '#ffc890')
    for _ in range(190):
        y = 64 + int(60 * R.random() ** 1.5)
        k = (y - 64) / 60
        x = R.randrange(240)
        if abs(x - 120) < 11 + 20 * k:
            continue
        c = R.choice(cols)
        glow(im, x, y, 3 + 6 * k, c, 0.5)
        circ(im, x, y, 0.8 + 1.5 * k, '#ffffff' if R.random() < 0.5 else c)
        if R.random() < 0.3:
            im[max(0, y - R.randint(8, 30)) : y, x] = im[max(0, y - 0) : y + 1, x][:1] * 0.5 + C(c) * 0.5
    return im


def p_rising():  # the sea gets up
    im = new(240, 128)
    grad(im, 0, 84, ['#0a1030', '#243468', '#5c6ca8'])
    stars(im, 70, 50, 5)
    hills(im, 82, 3, '#1c2448', 3, None, 50)
    grad(im, 84, 128, ['#4c78b8', '#2c4c8c', '#1c2c60'])
    R = random.Random(6)
    glow(im, 120, 60, 110, '#8cf0f8', 0.55)
    for y in range(0, 112):
        u = y / 112
        w = 20 + 58 * u**3 + 46 * (1 - u) ** 4
        cx = 120 + 9 * math.sin(y * 0.06)
        x0, x1 = int(cx - w), int(cx + w)
        for x in range(max(0, x0), min(240, x1)):
            v = (x - cx) / w
            l = 0.55 + 0.45 * math.cos(v * 1.5) + 0.1 * math.sin(x * 0.35 + y * 0.22 + 3 * math.sin(y * 0.05))
            c = C('#2c70c0') * (1 - l) + C('#a8f4f8') * l
            im[y, x] = im[y, x] * 0.12 + c * 0.88
            if abs(abs(v) - 1) < 0.07:
                im[y, x] = C('#f4ffff')
    for _ in range(170):
        y = R.randrange(112)
        u = y / 112
        w = 20 + 58 * u**3 + 46 * (1 - u) ** 4
        x = int(120 + 9 * math.sin(y * 0.06) + R.uniform(-0.9, 0.9) * w)
        circ(im, x, y, R.choice((0.8, 0.8, 1.6)), R.choice(('#ffffff', '#ffd8f0', '#fff4b0', '#c8b8ff')))
    for _ in range(60):
        a = R.random() * 6.28
        r = R.uniform(40, 96)
        circ(im, 120 + r * math.cos(a), 108 + r * 0.16 * math.sin(a), R.uniform(1, 3.4), '#e8fcff', 0.8)
    im[118:] = C('#1c1830')
    for i, n in enumerate(('banjo', 'priya', 'kid', 'nan', 'mum', 'sione', 'pruitt', 'corella', 'mac')):
        silh(im, person(n, 1, 30), 4 + i * 26, 97, '#1c1830', '#8cd8f0')
    return im


def p_dish():
    im = new(240, 128)
    grad(im, 0, 96, ['#0a0e2c', '#1c2860', '#5c4490', '#c86890'])
    stars(im, 170, 70, 12)
    hills(im, 92, 4, '#1c1c44', 6, '#3c3468', 60)
    for r in range(3):
        [
            glow(im, 120 + math.cos(a) * (40 + r * 26), 44 + math.sin(a) * (22 + r * 15), 3, '#9cfff0', 0.9)
            for a in np.linspace(3.3, 6.1, 26)
        ]
    grad(im, 100, 128, ['#141638', '#0a0a20'])
    q = Scene()
    q.cyl('white', (0, 0, 0), (0, 30, 0), 20, 13, 1).cyl('silver', (0, 30, 0), (0, 40, 0), 10, 8, 0.5).box(
        'steel', 0, 11, 17.4, 5, 11, 1.4, 0.3
    )
    q.at(0, 66, 0, rx=24).sph('white', 0, 30, 0, 52).sph('silver', 0, 35, 0, 52, op=2).box(
        'silver', 0, 52, 0, 80, 44, 80, 0, op=2
    )
    [q.cap('steel', (26 * math.cos(a), 6, 26 * math.sin(a)), (0, 34, 0), 1, 0.8) for a in (0.5, 2.6, 4.7)]
    q.cyl('red', (0, 32, 0), (0, 39, 0), 3.4, rd=0.6)
    q.pop()
    d = pixelize(*q.gbuf(110, 104, 0.92, 0, 10, 60, 108, 3), ss=3)
    put(im, d, 65, 16)
    R = random.Random(2)
    for _ in range(44):
        x, y = R.randrange(240), R.randint(98, 126)
        glow(im, x, y, 4, R.choice(('#ffe090', '#90fff0', '#ffb0d0')), 0.9)
    return im


def p_rain():
    im = new(240, 128)
    grad(im, 0, 70, ['#34465c', '#5c7488', '#a0b4b8'])
    clouds(im, 9, -2, 18, 31, '#6c7c90', '#4a5a70')
    hills(im, 66, 5, '#6c6068', 5, None, 50)
    turf(im, 70, '#a8583c', '#7c3c34', '#64302c', '#d08c58', 4, 110)
    R = random.Random(8)
    for _ in range(14):
        x, y = R.randrange(240), R.randint(80, 124)
        circ(im, x, y, R.randint(8, 18), '#7c98ac', 0.8, 2.5)
    for n, x, f in (('banjo', 30, 0), ('mum', 64, 0), ('priya', 150, 0), ('pop', 186, 0)):
        shade(im, x + 14, 117, 12)
        put(im, person(n, f, 50, 1 if x % 4 else -1), x, 67)
    shade(im, 120, 120, 16)
    put(im, bot('GULP', -38, 46), 98, 74)
    for _ in range(300):
        x, y = R.randrange(4, 240), R.randrange(118)
        [
            im.__setitem__((y + k, x - k // 3), im[y + k, x - k // 3] * 0.35 + C('#d8ecf8') * 0.65)
            for k in range(R.randint(4, 9))
        ]
    return im


def p_dawn():
    im = new(240, 128)
    grad(im, 0, 64, ['#3c5cae', '#9c8cd0', '#ffb8a8', '#ffeec0'])
    clouds(im, 6, 12, 34, 17, '#ffd8c8', '#d8a0b8')
    glow(im, 150, 62, 90, '#fff6d0', 0.8)
    circ(im, 150, 60, 14, '#fffbe8')
    hills(im, 62, 3, '#8c6c98', 9, None, 50)
    sea(im, 64, ['#ffd0b0', '#6cb4d0', '#2c6c9c'], '#ffffff', n=260, sx=150)
    hills(im, 104, 4, '#4c3c3c', 19, '#8c6c50', 60)
    im[114:] = C('#3c2c30')
    for n, x, h in (('banjo', 18, 46), (HERO[1], 84, 46), ('mac', 158, 46), ('priya', 190, 44)):
        put(im, person(n, 1, h), x, 118 - h + 4)
    put(im, bot(HERO[0], 90, 48), 110, 72)
    put(im, bot('GULP', 90, 40), 44, 80)
    put(im, bot('STRIPE', 90, 42), 132, 80)
    return im


def p_stir():
    im = new(240, 128)
    grad(im, 0, 128, ['#58b0e8', '#c0ecf8', '#fff4d0'])
    clouds(im, 6, 14, 60, 6)
    R = random.Random(5)
    turf(im, 108, '#8cc05c', '#5c9a48', '#4a8a42', '#c8e880', 5, 90)
    b = bot(HERO[0], -50, 190)
    put(im, b, 30, 8)
    put(im, person(HERO[1], 2, 84)[:, ::-1], 168, 46)
    return im


def p_snow():
    im = new(240, 128)
    im[:] = np.kron(b_snow(), np.ones((2, 1, 1)))[10:138]
    k = np.clip(1 - np.arange(128) / 84, 0, 1)[:, None, None]
    im[:] = im * (1 - k) + im * k * np.array(C('#5c70c0')) / 255
    stars(im, 40, 24)
    shade(im, 104, 116, 16)
    put(im, person(HERO[1], 2, 60), 82, 58)
    shade(im, 146, 118, 18)
    put(im, bot(HERO[0], -142, 64), 118, 56)
    R = random.Random(2)
    for _ in range(170):
        x, y = R.randrange(239), R.randrange(127)
        im[y : y + R.choice((1, 2)), x : x + R.choice((1, 2))] = C('#ffffff')
    return im


def p_fish():  # ten thousand lantern fish
    im = new(240, 128)
    grad(im, 0, 128, ['#0c5080', '#083058', '#041830', '#020c1c'])
    R = random.Random(12)
    yy, xx = np.mgrid[0:128, 0:240]
    for q in range(5):
        v = (
            np.clip(1 - np.abs(xx - (40 + q * 42) - (yy - 20) * 0.25) / (5 + yy * 0.1), 0, 1)[..., None]
            * 0.22
            * np.clip(1 - yy / 120, 0, 1)[..., None]
        )
        im[:] = im * (1 - v) + C('#a0f0ff') * v
    for i in range(190):
        a = i * 0.33
        d = 12 + i * 0.62
        x, y = int(122 + math.cos(a) * d * 1.25 + R.gauss(0, 4)), int(56 + math.sin(a) * d * 0.56 + R.gauss(0, 3))
        c = R.choice(('#7cfff0', '#fff0a0', '#ffb8e8', '#b8ff9c'))
        if 3 < x < 236 and 2 < y < 124:
            glow(im, x, y, R.choice((4, 6, 8)), c, 0.75, 4)
            im[y, x - 2 : x + 2] = C('#ffffff')
            im[y - 1 : y + 2, x - 3 if math.sin(a) > 0 else x + 2] = C(c)
    hills(im, 112, 5, '#04101e', 5, '#0c3048', 40)
    silh(im, person(HERO[1], 1, 44), 92, 80, '#020a14', '#5cd8e0')
    silh(im, bot(HERO[0], 90, 46), 118, 78, '#020a14', '#5cd8e0')
    return im


def p_tree():  # the Old Lady, four hundred years old
    im = new(240, 128)
    grad(im, 0, 128, ['#c8f0b0', '#58a868', '#1c5844', '#0c2c2c'])
    R = random.Random(3)
    for k, (n, c, w) in enumerate(((14, '#3c8c60', 6), (10, '#246848', 10), (7, '#144034', 15))):
        for i in range(n):
            x = R.randrange(240)
            im[:118, max(0, x) : x + w] = im[:118, max(0, x) : x + w] * 0.25 + C(c) * 0.75
    for x in range(-30, 270):
        y0 = 110 - int(46 * max(0, 1 - abs(x - 120) / 62) ** 2.4)
        [im.__setitem__((slice(max(0, y0), 124), x), C('#4c3428')) for _ in (0,) if 0 <= x < 240]
    for x in range(88, 152):
        im[:112, x] = C('#5c4030' if (x * 7 + 3) % 11 < 5 else '#745440' if (x * 5) % 9 < 4 else '#3c2820')
    for _ in range(70):
        x, y = R.randint(88, 150), R.randrange(104)
        im[y : y + R.randint(4, 14), x] = C('#8cb060' if R.random() < 0.5 else '#2c1c18')
    glow(im, 120, 62, 26, '#a0fff0', 0.8, 34)
    circ(im, 120, 64, 8, '#1c1420', 1, 13)
    glow(im, 120, 66, 9, '#c8fff4', 1, 12)
    grad(im, 116, 128, ['#1c3828', '#0c2018'])
    for _ in range(120):
        x, y = R.randrange(240), R.randint(0, 24)
        circ(im, x, y * 0.8, R.randint(5, 11), R.choice(('#2c7848', '#3c9458', '#1c5838')), 0.9, 5)
    for _ in range(40):
        x, y = R.randrange(238), R.randint(20, 112)
        glow(im, x, y, 3, '#f0ffb0', 0.9)
    put(im, person(HERO[1], 1, 30), 98, 92)
    put(im, bot(HERO[0], 90, 32), 116, 90)
    return im


def p_mill():  # the furnaces at Cinder Creek
    im = new(240, 128)
    grad(im, 0, 128, ['#180c14', '#3c1418', '#8c2c18', '#1c0c10'])
    glow(im, 120, 60, 130, '#ff8030', 0.7, 70)
    R = random.Random(4)
    for x in range(0, 240, 34):
        im[:96, x : x + 5] = C('#140a10')
    for y in (10, 26):
        im[y : y + 4] = C('#1c1018')
    circ(im, 120, 56, 34, '#1c0e12', 1, 32)
    circ(im, 120, 58, 26, '#ffb040', 1, 24)
    circ(im, 120, 62, 18, '#fff0b0', 1, 15)
    im[92:104] = C('#2c2428')
    im[92:94] = C('#6c5050')
    im[104:] = C('#100a0e')
    for x in range(-6, 240, 26):
        circ(im, x + 9, 98, 5, '#4c4048', 1)
        circ(im, x + 9, 98, 2, '#181014', 1)
    for i, x in enumerate(range(6, 236, 24)):
        c = ('#58e8f0', '#f4a0e0', '#a0f8b0', '#ffe48c')[i % 4]
        glow(im, x + 6, 84, 11, c, 0.7)
        circ(im, x + 6, 86, 5, c, 1, 6)
        circ(im, x + 4, 83, 2, '#ffffff', 1)
    for _ in range(90):
        x, y = R.randrange(239), R.randrange(100)
        im[y, x : x + 2] = C(R.choice(('#ffd060', '#ff8040')))
    return im


def p_jetty():  # First Number Eight
    im = new(240, 128)
    grad(im, 0, 62, ['#3c3c7c', '#9c5c90', '#f08868', '#ffd890'])
    clouds(im, 6, 8, 30, 23, '#f8a090', '#b46c90')
    glow(im, 122, 60, 90, '#ffe8a0', 0.9)
    circ(im, 122, 60, 15, '#fff4c0')
    hills(im, 61, 2, '#6c4870', 5, None, 60)
    sea(im, 62, ['#f09c70', '#8c5c8c', '#2c3468'], '#ffe8b0', n=300, sx=122)
    for y in range(92, 128):
        k = (y - 92) / 36
        x0, x1 = int(26 - 40 * k), int(214 + 40 * k)
        im[y, max(0, x0) : min(240, x1)] = C('#5c3c34' if int((y - 92) / (3 + k * 5)) % 2 else '#6c483c')
    im[91:93, 26:214] = C('#a87858')
    for n, x, h in (('banjo', 36, 48), (HERO[1], 112, 48)):
        shade(im, x + 15, 113, 12)
        put(im, person(n, 1, h), x, 66)
    shade(im, 84, 114, 15)
    put(im, bot('GULP', 90, 44), 64, 72)
    shade(im, 160, 114, 15)
    put(im, bot(HERO[0], 90, 50), 138, 66)
    obj(im, 'crate', 196, 114)
    for x, y in ((60, 24), (186, 30), (204, 20), (88, 14)):
        [im.__setitem__((y - abs(k) // 2 + 2, x + k), C('#3c2c4c')) for k in range(-4, 5)]
    return im


def p_stars():  # First Number Fourteen
    im = new(240, 128)
    grad(im, 0, 104, ['#040618', '#0c1440', '#1c2c6c', '#3c5090'])
    stars(im, 420, 100, 17)
    yy, xx = np.mgrid[0:128, 0:240]
    for i in range(240):
        y = int(30 + i * 0.16 + math.sin(i / 30) * 6)
        im[max(0, y - 11) : y + 11, i] = im[max(0, y - 11) : y + 11, i] * 0.78 + C('#a8b4f0') * 0.22
    v = (
        np.clip(1 - np.abs((yy - 50) - (xx - 190) * 0.22) / (3 + np.abs(xx - 190) * 0.09), 0, 1)[..., None]
        * 0.5
        * (xx < 190)[..., None]
    )
    im[:] = im * (1 - v) + C('#fff4c8') * v
    sea(im, 104, ['#1c3468', '#0a1838'], '#8cb8f0', n=120)
    im[:112, 176:] = C('#141838')
    im[:112, 176:178] = C('#3c4878')
    circ(im, 208, 50, 24, '#fff0b0', 1, 20)
    glow(im, 208, 50, 50, '#fff4c0', 0.7)
    [im.__setitem__((slice(28, 74), slice(x, x + 2)), C('#1c2044')) for x in range(186, 236, 11)]
    im[112:] = C('#10142c')
    im[110:112] = C('#5c6898')
    [im.__setitem__((slice(88, 112), slice(x, x + 2)), C('#3c4470')) for x in range(4, 176, 15)]
    im[86:88, :176] = C('#5c6898')
    put(im, person(HERO[1], 1, 44), 78, 68, '#1c2c60', 0.25)
    put(im, bot(HERO[0], 90, 46), 104, 66, '#1c2c60', 0.25)
    put(im, person('priya', 1, 42), 42, 70, '#1c2c60', 0.25)
    put(im, bot('PIP', 90, 34), 140, 78, '#1c2c60', 0.25)
    return im


def p_road():  # top of the road train, out in the Big Dry
    im = new(240, 128)
    grad(im, 0, 76, ['#0c0c2c', '#2c1c50', '#8c3c5c', '#f08850'])
    stars(im, 150, 46, 5)
    hills(im, 74, 6, '#3c1c38', 7, None, 60)
    hills(im, 78, 3, '#542834', 17, None, 40)
    turf(im, 80, '#8c4434', '#5c2c2c', '#4c2428', '#b06848', 9, 80)
    for y in range(96, 128):
        k = (y - 96) / 32
        im[y] = C('#2c2434') * (1 - k * 0.2)
    im[110:112, ::1] = C('#2c2434')
    [im.__setitem__((slice(118, 120), slice(x, x + 18)), C('#d8c890')) for x in range(6, 240, 40)]
    im[66:104, 0:196] = C('#6c3038')
    im[66:69, 0:196] = C('#a85448')
    im[98:104, 0:196] = C('#241820')
    im[58:104, 200:238] = C('#b04438')
    im[62:78, 222:236] = C('#ffe8a0')
    glow(im, 239, 92, 26, '#fff0b0', 0.9)
    [circ(im, x, 106, 8, '#14101c', 1) for x in (16, 36, 92, 112, 168, 186, 216, 232)]
    [circ(im, x, 106, 3, '#58505c', 1) for x in (16, 36, 92, 112, 168, 186, 216, 232)]
    put(im, person(HERO[1], 2, 40), 92, 30, '#3c1c48', 0.2)
    put(im, bot('TINNIE', -30, 32), 60, 38, '#3c1c48', 0.2)
    put(im, bot('PIP', -30, 34), 122, 36, '#3c1c48', 0.2)
    return im


def p_train():  # the Royal Special, all night long
    im = new(240, 128)
    im[:] = C('#4c2c38')
    grad(im, 18, 84, ['#080a24', '#141c4c', '#2c3874'])
    stars(im[18:], 70, 40, 21)
    R = random.Random(6)
    hills(im[:84], 66, 6, '#0c1030', 8, '#24305c', 60)
    glow(im, 176, 34, 20, '#dce8ff', 0.7)
    circ(im, 176, 34, 7, '#f8fbff')
    for _ in range(26):
        x, y = R.randrange(240), R.randint(72, 82)
        glow(im, x, y, 3, R.choice(('#ffe090', '#ffc870', '#a0f0ff')), 0.9)
    for y in range(18):
        im[y] = C('#7c4434') if y < 15 else C('#c89048')
    for x in (0, 78, 156, 234):
        im[18:88, x : x + 8] = C('#6c3830')
        im[18:88, x : x + 1] = C('#a86444')
        im[18:88, x + 7 : x + 8] = C('#3c2024')
    im[84:90] = C('#c89048')
    im[88:90] = C('#6c3830')
    im[90:] = C('#3c2030')
    im[104:] = C('#2c1828')
    for x in (16, 94, 172):
        glow(im, x + 28, 8, 26, '#ffe0a0', 0.55, 20)
    for x0, w in ((6, 62), (172, 62)):
        im[74:128, x0 : x0 + w] = C('#1c3c70')
        im[74:78, x0 : x0 + w] = C('#4c78b4')
        im[98:102, x0 : x0 + w] = C('#142c54')
        [im.__setitem__((slice(80, 98), slice(x, x + 2)), C('#142c54')) for x in range(x0 + 12, x0 + w, 14)]
    shade(im, 104, 122, 18)
    put(im, person(HERO[1], 1, 56), 86, 70, '#1c1c50', 0.14)
    shade(im, 142, 122, 18)
    put(im, bot(HERO[0], 90, 58), 116, 68, '#1c1c50', 0.14)
    return im


def p_buckets():  # ten past two in the morning, at Halfway
    im = new(240, 128)
    grad(im, 0, 70, ['#060820', '#10183c', '#28305c'])
    stars(im, 90, 44, 17)
    hills(im, 62, 5, '#0c1030', 4, '#20285c', 50)
    turf(im, 68, '#4c4038', '#2c2838', '#242030', '#6c5848', 6, 110)
    glow(im, 236, 30, 80, '#ffb060', 0.5)
    a = thing('loco')
    put(im, a, 150, 98 - a.shape[0], flip=True)
    for i, (x, y) in enumerate(((150, 30), (142, 22), (150, 14), (166, 8), (190, 4))):
        circ(im, x + 2, y + 6, 6 + i * 2, '#c8d0e8', 0.5)
    for x in (18, 70, 122):
        glow(im, x + 10, 60, 30, '#ffd890', 0.6, 34)
    who = ('granny', 'kid', 'farmer', 'nurse', 'gent', 'girl', 'oldie', 'lady')
    R = random.Random(2)
    for i, n in enumerate(who):
        x = 2 + i * 19
        h = 32 if n in ('kid', 'girl') else 42
        shade(im, x + 13, 112 + i % 2 * 5, 8)
        put(im, person(n, 2, h), x, 112 - h + i % 2 * 5, '#ffb860', 0.12)
    b = thing('bucket')[::2, ::2]
    for i in range(8):
        put(im, b, 17 + i * 19, 95 + i % 2 * 4)
    for i, c in enumerate(('#9cf0ff', '#ffffff') * 12):
        x, y = R.randrange(6, 156), R.randrange(80, 104)
        im[y, x] = C(c)
    return im


def p_steamer():  # everybody came down to look
    im = new(240, 128)
    grad(im, 0, 64, ['#3c3c88', '#a86ca8', '#ff9c80', '#ffe0a8'])
    glow(im, 190, 58, 70, '#fff0c0', 0.8)
    circ(im, 190, 58, 11, '#fffbe0')
    hills(im, 60, 5, '#8c6490', 6, '#e8b4c0', 40)
    R = random.Random(11)
    for x in range(-4, 240, 13):
        h = R.randint(12, 24)
        circ(im, x + 6, 62 - h // 2, h // 2, '#584470', 1, h // 2 + 2)
    sea(im, 64, ['#ffc890', '#c07ca0', '#5c5c9c', '#2c3c78'], '#fff4d8', 3, 170)
    a = thing('steamer')
    for y in range(0, 26):
        r = a[a.shape[0] - 1 - y * 2] if y * 2 < a.shape[0] else a[0]
        row = MP[r[None]]
        m = r > 0
        xs = np.nonzero(m)[0] + 42
        xs = xs[(xs >= 0) & (xs < 240)]
        im[100 + y, xs] = im[100 + y, xs] * 0.5 + row[0][xs - 42] * 0.5
    put(im, a, 42, 102 - a.shape[0])
    for i, (x, y) in enumerate(((112, 20), (104, 14), (92, 9), (76, 5), (56, 3))):
        circ(im, x, y, 4 + i * 2, '#fff0e0', 0.6)
    for i, n in enumerate(('granny', 'kid', 'farmer', 'lady', 'fisher', 'girl', 'oldie', 'nurse', 'gent', 'tot', 'worker')):
        h = 24 if n in ('kid', 'girl', 'tot') else 30
        silh(im, person(n, 1, h), i * 22 + R.randint(-3, 3), 130 - h, '#2c1c40', '#ffb890')
    return im


def p_shield():  # ten thousand little lights
    im = new(240, 128)
    grad(im, 0, 128, ['#0a0c24', '#141a44', '#1c3058'])
    R = random.Random(9)
    [glow(im, x, 0, 50, '#c02840', 0.35, 60) for x in (16, 224)]
    yy, xx = np.mgrid[0:128, 0:240]
    d = np.hypot((xx - 120) / 1.5, (yy - 82) / 0.82)
    f = np.clip(1 - d / 92, 0, 1)[..., None]
    im[:] = im * (1 - f * 0.75) + C('#8cf8f0') * f * 0.75
    for q, a in ((16, 0.9), (30, 0.75), (46, 0.6), (64, 0.45), (84, 0.3)):
        v = np.clip(1 - np.abs(d - q) / 2.2, 0, 1)[..., None] * a
        im[:] = im * (1 - v) + C('#f4fffc') * v
    for r, (y, h, c) in enumerate(
        ((58, 26, '#22305c'), (72, 32, '#1a2650'), (92, 40, '#121a3c'), (116, 48, '#0a1028'))
    ):
        for i, n in enumerate(R.sample([q[0] for q in models.ROWS[:40]], 9 - r)):
            x = 2 + i * (240 // (9 - r)) + r * 7
            if r > 0 and abs(x + 10 - 120) < 34:
                continue
            b = bot(n, -90 if x < 110 else 90, h)
            silh(im, b, x - h // 5, y - h + 14, c, '#58c8d8')
            glow(im, x + h // 4, y - h // 3 + 14, 7, R.choice(('#7cfff0', '#ffe890', '#ffb0e0', '#b0ffa0')), 1)
    glow(im, 120, 84, 34, '#ffffff', 0.85, 40)
    b = bot(HERO[0], -90, 66, aim=1)
    put(im, b, 120 - b.shape[1] // 2, 52, '#ffffff', 0.18)
    put(im, person(HERO[1], 2, 42), 78, 78, '#a0fff4', 0.2)
    return im


PICS = [
    ('title', p_title),
    ('sea', p_sea),
    ('opal', p_opal),
    ('flash', p_flash),
    ('miners', p_miners),
    ('still', p_still),
    ('lost', p_lost),
    ('well', p_well),
    ('heart', p_heart),
    ('dish', p_dish),
    ('rain', p_rain),
    ('dawn', p_dawn),
    ('stir', p_stir),
    ('snow', p_snow),
    ('fish', p_fish),
    ('tree', p_tree),
    ('mill', p_mill),
    ('jetty', p_jetty),
    ('stars', p_stars),
    ('road', p_road),
    ('train', p_train),
    ('buckets', p_buckets),
    ('steamer', p_steamer),
    ('shield', p_shield),
    ('hollow', p_hollow),
    ('mates', p_mates),
    ('dam', p_dam),
    ('river', p_river),
    ('cavalry', p_cavalry),
    ('sorry', p_sorry),
    ('sorry2', lambda: p_sorry(1)),
    ('lake', p_lake),
    ('queue', p_queue),
    ('lights', p_lights),
    ('rising', p_rising),
]


def quant(im, n=222):
    """-> index image (1..n), 15-bit palette"""
    q = np.clip(im, 0, 255)
    h, w = q.shape[:2]
    B = np.tile(BAY, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    q5 = np.clip(np.floor(q / 8 + B * 0.5 + 0.5), 0, 31).astype(np.uint8)
    P = Image.fromarray((q5 * 8 + (q5 >> 2)).astype(np.uint8)).quantize(n, Image.MEDIANCUT, dither=Image.NONE, kmeans=2)
    pal = np.array(P.getpalette()[: n * 3] + [0] * (n * 3 - len(P.getpalette()[: n * 3])), np.uint8).reshape(-1, 3)
    return np.array(P, np.uint8) + 1, [(0, 0, 0)] + [tuple(int(v) for v in c) for c in pal]


VARY = {'lost', 'heart', 'dawn', 'stir', 'snow', 'fish', 'tree', 'jetty', 'stars', 'road', 'train', 'shield'}


def pic_jobs():
    """-> [(pic index, variant)], variant = starter * 2 + look"""
    return [(i, v) for i, (n, _) in enumerate(PICS) for v in (range(6) if n in VARY else (0,))]


def job(a):
    k, i, v = a
    HERO[:] = [('CASSIUS', 'RUFFIAN', 'DIGBY')[v // 2], ('tully_a', 'tully_b')[v % 2]]
    return k, i, v, quant((BACKS[i][2] if k == 'b' else PICS[i][1])())


def build(ex=None):
    J = [('b', i, 0) for i in range(len(BACKS))] + [('p', i, v) for i, v in pic_jobs()]
    return list((ex.map if ex else map)(job, J))


if __name__ == '__main__':
    import sys, time
    from concurrent.futures import ProcessPoolExecutor

    t = time.time()
    tiles.obj_img('gum')
    n = len(pic_jobs())
    sh = Image.new('RGB', (244 * 6, 132 * ((n + 5) // 6)))
    with ProcessPoolExecutor(4) as ex:
        R = [r for r in build(ex) if r[0] == 'p']
    for j, (k, i, v, (ix, pal)) in enumerate(R):
        sh.paste(Image.fromarray(np.array(pal, np.uint8)[ix]), (j % 6 * 244, j // 6 * 132))
    print(round(time.time() - t, 1), 's', n, 'pictures')
    sh.save(sys.argv[1])
