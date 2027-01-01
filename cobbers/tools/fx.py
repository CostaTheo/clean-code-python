"""Battle effects, emote bubbles, item capsules and weather layers, all drawn from scratch as 4bpp art."""

import math, random, numpy as np

FXPAL = [
    (0, 0, 0),
    (255, 255, 255),
    (255, 236, 130),
    (255, 178, 54),
    (238, 92, 40),
    (150, 34, 48),
    (216, 224, 236),
    (142, 152, 176),
    (76, 82, 108),
    (170, 246, 255),
    (64, 190, 236),
    (40, 92, 176),
    (150, 240, 110),
    (44, 150, 84),
    (24, 20, 36),
    (206, 120, 236),
]
W_, Y_, O_, R_, D_, G1, G2, G3, C1, C2, B_, L_, N_, K_, P_ = range(1, 16)


def cv(w, h):
    return np.zeros((h, w), np.uint8)


def disc(a, x, y, r, c, ry=None):
    yy, xx = np.mgrid[0 : a.shape[0], 0 : a.shape[1]]
    ry = ry or r
    a[((xx - x) / r) ** 2 + ((yy - y) / ry) ** 2 <= 1] = c


def line(a, x0, y0, x1, y1, c, t=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        y = y0 + (y1 - y0) * i / n
        for dy in range(t):
            for dx in range(t):
                X, Y = int(round(x + dx - (t - 1) / 2)), int(round(y + dy - (t - 1) / 2))
                if 0 <= X < a.shape[1] and 0 <= Y < a.shape[0]:
                    a[Y, X] = c


def outline(a, c=K_):
    b = np.pad(a, 1)
    o = a.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        o[(o == 0) & (b[1 + dy : b.shape[0] - 1 + dy, 1 + dx : b.shape[1] - 1 + dx] > 0)] = c
    return o


def burst(w, r, seed, cols, n=9, hole=0):
    R = random.Random(seed)
    a = cv(w, w)
    c = w / 2 - 0.5
    for k, col in enumerate(cols):
        rr = r * (1 - k / len(cols) * 0.8)
        for i in range(n):
            t = i / n * 6.283 + R.random() * 0.5
            d = rr * 0.55
            disc(a, c + math.cos(t) * d, c + math.sin(t) * d, rr * (0.42 + R.random() * 0.16), col)
        disc(a, c, c, rr * 0.7, col)
    if hole:
        disc(a, c + 1, c - 1, hole, 0)
    return a


def star(w, n, r1, r2, cols, rot=0):
    yy, xx = np.mgrid[0:w, 0:w]
    c = w / 2 - 0.5
    dx, dy = xx - c, yy - c
    an = (np.arctan2(dy, dx) + rot) % (2 * math.pi / n) / (2 * math.pi / n)
    m = np.abs(an - 0.5) * 2
    d = np.hypot(dx, dy)
    a = cv(w, w)
    for k, col in enumerate(cols):
        s = 1 - k / len(cols) * 0.75
        a[d <= (r2 + (r1 - r2) * m**2.2) * s] = col
    return a


DIG = [
    "01110 11011 11011 11011 11011 11011 01110",
    "00110 01110 00110 00110 00110 00110 01111",
    "01110 11011 00011 00110 01100 11000 11111",
    "11110 00011 00011 01110 00011 00011 11110",
    "00110 01110 11010 10010 11111 00010 00010",
    "11111 11000 11110 00011 00011 11011 01110",
    "01110 11000 11110 11011 11011 11011 01110",
    "11111 00011 00110 00110 01100 01100 01100",
    "01110 11011 11011 01110 11011 11011 01110",
    "01110 11011 11011 01111 00011 00011 01110",
]


def digit(s, hi, lo):
    a = cv(8, 16)
    for j, r in enumerate(s.split()):
        for i, c in enumerate(r):
            if c == '1':
                y = 1 + j * 2 - (j > 3)
                a[y : y + 2, 1 + i] = hi if j < 4 else lo
    return outline(a)


LET = {
    'B': "110 101 110 101 110",
    'R': "110 101 110 101 101",
    'O': "111 101 101 101 111",
    'K': "101 101 110 101 101",
    'E': "111 100 110 100 111",
    'N': "1001 1101 1011 1001 1001",
    'M': "10001 11011 10101 10001 10001",
    'I': "1 1 1 1 1",
    'S': "111 100 111 001 111",
    'C': "111 100 100 100 111",
    'T': "111 010 010 010 010",
    '!': "1 1 1 0 1",
    'U': "101 101 101 101 111",
    'P': "111 101 111 100 100",
}


def word(t, hi, lo):
    a = cv(32, 8)
    w = sum(len(LET[c].split()[0]) + 1 for c in t) - 1
    x = (32 - w) // 2
    for c in t:
        g = LET[c].split()
        for j, r in enumerate(g):
            for i, q in enumerate(r):
                if q == '1':
                    a[1 + j, x + i] = hi if j < 3 else lo
        x += len(g[0]) + 1
    return outline(a)


def fx_list():
    L = []

    def add(n, a, w=None, h=None):
        L.append((n, a))

    add('BOOM', star(16, 8, 8, 4, [W_, Y_, W_]))
    add('', burst(32, 12, 1, [O_, Y_, W_]))
    add('', burst(32, 15, 2, [D_, R_, O_, Y_]))
    add('', burst(32, 15, 3, [G3, D_, R_], hole=6))
    for i, r in enumerate((6, 7.4, 6.4)):
        add('SMOKE' if not i else '', burst(16, r, 9 + i, [G2, G1, W_][: 3 - (i == 2)], 6, hole=3 if i == 2 else 0))
    add('HIT', star(16, 4, 8, 2.2, [Y_, W_], 0.785))
    add('', star(32, 8, 15, 5.5, [R_, O_, Y_, W_]))
    a = cv(32, 32)
    yy, xx = np.mgrid[0:32, 0:32]
    for c, o in ((B_, 0), (C2, 1.2), (C1, 2.4), (W_, 3.4)):
        a[(np.hypot(xx - 6, yy - 26) < 25 - o) & (np.hypot(xx - 2 - o * 0.2, yy - 30) > 24.6 + o * 0.8)] = c
    add('SLASH', a)
    a = cv(8, 8)
    disc(a, 4, 3.5, 3, O_, 2)
    disc(a, 5, 3.5, 1.6, W_, 1)
    add('BULLET', a)
    a = cv(16, 8)
    disc(a, 8, 3.5, 7, G3, 3)
    disc(a, 9, 3, 5, G2, 1.8)
    disc(a, 11, 2.5, 2, W_, 0.8)
    a[2:6, 0:3] = R_
    a[3:5, 0:2] = Y_
    add('SHELL', a)
    a = cv(16, 16)
    a[6:10, 5:13] = G1
    a[6, 5:13] = W_
    a[9, 5:13] = G2
    a[7:9, 13:15] = R_
    a[6:10, 12] = R_
    a[4:6, 4:7] = R_
    a[10:12, 4:7] = R_
    a[7:9, 1:5] = Y_
    a[6:10, 3:5] = O_
    a[7:9, 3:5] = W_
    add('ROCKET', outline(a))
    a = cv(16, 16)
    disc(a, 7.5, 7.5, 7, P_)
    disc(a, 7.5, 7.5, 5, C2)
    disc(a, 7.5, 7.5, 3, C1)
    disc(a, 6.5, 6, 1.6, W_)
    add('ORB', a)
    a = cv(32, 32)
    for i in range(-32, 33, 7):
        line(a, i, 0, i + 32, 31, G1)
        line(a, i + 31, 0, i, 31, G2)
    yy, xx = np.mgrid[0:32, 0:32]
    a[np.hypot(xx - 15.5, yy - 15.5) > 14] = 0
    a[np.abs(np.hypot(xx - 15.5, yy - 15.5) - 14) < 1] = W_
    add('NET', a)
    a = cv(16, 16)
    disc(a, 7.5, 7.5, 5.5, B_)
    disc(a, 7.5, 7.5, 4, C2)
    disc(a, 7.5, 7.5, 2.4, W_)
    add('BEAM', a)
    for i in range(10):
        add('DIGIT' if not i else '', digit(DIG[i], W_, Y_))
    for i in range(10):
        add('', digit(DIG[i], W_, L_))
    a = cv(16, 16)
    for j in range(7):
        a[3 + j, 2 + j : 14 - j] = Y_ if j else W_
    add('CURSOR', outline(a))
    add('BROKEN', word('BROKEN', Y_, R_))
    add('MISS', word('MISS', W_, G1))
    add('CRIT', word('CRIT!', W_, O_))
    a = star(8, 4, 4, 1.2, [Y_, W_], 0.785)
    add('STAR', a)
    a = cv(8, 8)
    a[1:7, 3:5] = L_
    a[3:5, 1:7] = L_
    a[2:4, 3:5] = W_
    add('PLUS', outline(a))
    a = cv(8, 8)
    for j in range(4):
        a[1 + j, 3 - j : 5 + j] = O_ if j else Y_
    a[5:7, 3:5] = R_
    add('UP', a)
    add('DOWN', np.where(a[::-1] > 0, {O_: C2}.get(O_), 0).astype(np.uint8))
    a = cv(32, 32)
    yy, xx = np.mgrid[0:32, 0:32]
    d = np.hypot(xx - 15.5, yy - 15.5)
    a[(d < 15.5) & ((xx + yy) % 2 == 0)] = C2
    a[(d > 13) & (d < 15.6)] = C1
    a[(d > 13.9) & (d < 14.9)] = W_
    a[(np.hypot(xx - 11, yy - 9) < 4) & (d < 12)] = W_
    add('SHIELD', a)
    return L


SH = {(8, 8): (0, 0), (16, 16): (0, 1), (32, 32): (0, 2), (16, 8): (1, 0), (32, 8): (1, 1), (8, 16): (2, 0)}


def tiles4(a):
    """index image -> 1D-mapped 4bpp bytes"""
    h, w = a.shape
    b = a.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 2)
    return (b[:, 0] | b[:, 1] << 4).astype(np.uint8).tobytes()


def fx_build():
    data = b''
    tab = []
    ids = {}
    for n, a in fx_list():
        if n:
            ids[n] = len(tab)
        h, w = a.shape
        tab.append((*SH[(w, h)], w, h, len(data) // 32))
        data += tiles4(a)
    return data, tab, ids


# ---- emotes: 16x16 bubbles; order matters (see script.c) ----
EMPAL = [
    (0, 0, 0),
    (255, 255, 255),
    (222, 228, 240),
    (40, 36, 60),
    (230, 60, 70),
    (255, 150, 60),
    (255, 214, 70),
    (70, 160, 240),
    (90, 200, 110),
    (160, 90, 210),
    (255, 140, 180),
    (130, 140, 164),
    (255, 250, 190),
    (255, 190, 40),
    (190, 90, 20),
    (20, 16, 30),
]
ICON = {
    'heart': (4, ".##.##. ####### ####### .#####. ..###.. ...#..."),
    'dots': (11, "....... ....... #..#..# #..#..# ....... ......."),
    'huh': (7, "..###.. .#...#. ....#.. ...#... ....... ...#..."),
    'cross': (4, ".#...#. ##...## ....... ##...## .#...#. ......."),
    'note': (9, "...##.. ...#.#. ...#..# ...#... .###... .##...."),
    'sweat': (7, "...#... ..##... ..###.. .####.. .####.. ..##..."),
    'zzz': (11, "####... ..#.... .#..### ####..# ....#.. ....###"),
    'alert': (4, "..###.. ..###.. ..###.. ...#... ....... ...#..."),
}


def emotes():
    out = b''
    for n, (c, rows) in ICON.items():
        a = cv(16, 16)
        disc(a, 7.5, 6.5, 7.6, 3, 6.9)
        disc(a, 7.5, 6.5, 6.7, 1, 6)
        a[12:14, 6:10] = 1
        a[14, 7:9] = 1
        a[13, 5] = a[13, 10] = a[14, 6] = a[14, 9] = a[15, 7] = a[15, 8] = 3
        a[11, 3:13] = np.where(a[11, 3:13] == 1, 2, a[11, 3:13])
        for j, r in enumerate(rows.split()):
            for i, q in enumerate(r):
                if q == '#':
                    a[4 + j, 4 + i] = c
        out += tiles4(a)
    a = cv(8, 8)  # guide arrow
    for j in range(4):
        a[3 + j, 1 + j : 7 - j] = 13 if j else 12
    a[0:3, 3:5] = 13
    a[0, 3:5] = 12
    out += tiles4(outline(a, 15))
    return out + bytes(64 * 32 - len(out))


# ---- ground pickups: a little tin toolbox (gold one for special finds), 2 frames (glint) ----
ITPAL = [
    (0, 0, 0),
    (255, 255, 255),
    (255, 150, 120),
    (226, 74, 62),
    (160, 38, 52),
    (96, 22, 46),
    (255, 232, 130),
    (246, 186, 52),
    (186, 116, 34),
    (230, 234, 244),
    (150, 160, 184),
    (90, 98, 124),
    (26, 24, 44),
    (255, 250, 200),
    (120, 230, 220),
    (60, 60, 90),
]


def toolbox(gold=0):
    fr = []
    t, m, l = (6, 7, 8) if gold else (2, 3, 4)
    for f in range(2):
        a = cv(16, 16)
        a[2:4, 5:11] = 10
        a[2, 5:11] = 9
        a[3:6, 4:6] = 10
        a[3:6, 10:12] = 11
        a[6:14, 1:15] = m
        a[6, 2:14] = t
        a[7, 1:15] = t
        a[9, 1:15] = 12
        a[10, 1:15] = l
        a[13, 1:15] = l
        a[6:14, 14] = l
        a[8:12, 6:10] = 9
        a[11, 6:10] = 10
        a[9:11, 7:9] = 14 if gold else 11
        a = outline(a, 12)
        if f:
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                a[5 + dy, 13 + dx] = 13
            a[5, 13] = 1
        fr.append(a)
    return fr


# ---- weather: 64x64 px patterns on BG3 ----
def weather():
    """-> list of (tiles+palette bytes, blend, dx, dy); entry 0 = none"""
    out = [(b'', 0, 0, 0)]
    pal = lambda cs: b''.join(
        ((r >> 3) | (g >> 3) << 5 | (b >> 3) << 10).to_bytes(2, 'little') for r, g, b in (cs + [(0, 0, 0)] * 16)[:16]
    )

    def pack(a, cs, mix, dx, dy):
        out.append((tiles4(a) + pal(cs), mix, dx, dy))

    def put(a, x, y, c):
        a[y % 64, x % 64] = c

    # 1 rain
    R = random.Random(5)
    a = cv(64, 64)
    for _ in range(26):
        x, y = R.randrange(64), R.randrange(64)
        for k in range(R.randint(5, 9)):
            put(a, x - k // 3, y + k, 1 if k > 2 else 2)
    pack(a, [(0, 0, 0), (214, 236, 255), (150, 190, 230)], 9 | 10 << 8, 5, -28)
    a = cv(64, 64)  # 2 blowing dust
    for _ in range(9):
        x, y, l = R.randrange(64), R.randrange(64), R.randint(10, 22)
        for k in range(l):
            put(a, x + k, y + int(math.sin(k / 6) * 1.5), 1 if 3 < k < l - 3 else 2)
    for _ in range(34):
        put(a, R.randrange(64), R.randrange(64), R.choice((1, 2)))
    pack(a, [(0, 0, 0), (255, 226, 170), (236, 184, 120)], 7 | 11 << 8, -13, -2)
    a = cv(64, 64)  # 3 snow
    for i in range(30):
        x, y = R.randrange(64), R.randrange(64)
        put(a, x, y, 1)
        if i < 11:
            put(a, x + 1, y, 1)
            put(a, x, y + 1, 2)
            put(a, x + 1, y + 1, 2)
    pack(a, [(0, 0, 0), (255, 255, 255), (214, 228, 250)], 14 | 6 << 8, 3, -6)
    # 4 mist / cloud shadow
    yy, xx = np.mgrid[0:64, 0:64]
    w = 2 * math.pi / 64
    f = (
        np.sin(xx * w + np.sin(yy * w) * 1.4)
        + np.sin(yy * w * 2 + np.cos(xx * w) * 1.2) * 0.7
        + np.sin((xx + yy) * w * 2) * 0.3
    )
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
    g = f * 0.55 + np.tile(B, (16, 16)) * 0.8
    a = np.where(g > 0.55, 1, np.where(g > 0.1, 2, 0)).astype(np.uint8)
    pack(a, [(0, 0, 0), (236, 244, 250), (206, 222, 236)], 5 | 12 << 8, 2, 1)
    # 5 light through water
    f = np.abs(np.sin(xx * w * 2 + np.sin(yy * w * 2) * 1.6) + np.sin(yy * w * 3 + np.sin(xx * w) * 2))
    a = np.where(f < 0.16, 1, np.where(f < 0.34, 2, 0)).astype(np.uint8)
    pack(a, [(0, 0, 0), (190, 255, 250), (110, 220, 236)], 6 | 13 << 8, 2, 1)
    a = cv(64, 64)  # 6 embers / sparks of opal light
    for i in range(20):
        x, y = R.randrange(64), R.randrange(64)
        put(a, x, y, 1 + i % 3)
        if i % 4 == 0:
            put(a, x + 1, y, 2)
            put(a, x - 1, y, 2)
            put(a, x, y + 1, 2)
            put(a, x, y - 1, 2)
    pack(a, [(0, 0, 0), (190, 255, 250), (255, 220, 130), (255, 150, 200)], 12 | 12 << 8, 1, 5)
    a = cv(64, 64)  # 7 ash / heat shimmer
    for i in range(26):
        x, y = R.randrange(64), R.randrange(64)
        put(a, x, y, 1 + i % 2)
        put(a, x + 1, y, 1)
    pack(a, [(0, 0, 0), (190, 180, 176), (255, 160, 80)], 10 | 10 << 8, 2, -3)
    d = (
        np.hypot(xx + 0.5, (yy + 0.5) * 1.08) + np.tile(B, (16, 16)) * 11
    )  # 8 miner's lamp: one quarter of the light, mirrored four ways by the engine
    a = np.where(d < 43, 0, np.where(d < 53, 2, 1)).astype(np.uint8)
    a[56:, 56:] = 1
    pack(a, [(0, 0, 0), (6, 6, 20), (58, 34, 30)], 12 | 4 << 8, 0, 0)
    u = (xx - yy * 0.5) % 64  # 9 lamps beside the line, sweeping through a carriage
    a = np.where((u > 20) & (u < 26), 1, np.where((u > 14) & (u < 32) & (np.tile(B, (16, 16)) > -0.1), 2, 0)).astype(np.uint8)
    pack(a, [(0, 0, 0), (255, 226, 160), (220, 170, 120)], 3 | 15 << 8, 11, 0)
    a = cv(64, 64)  # 10 wind and steam over the roof
    for i in range(12):
        x, y, l = R.randrange(64), i * 5 + R.randrange(4), R.randint(14, 34)
        for k in range(l):
            put(a, x + k, y, 1 if 4 < k < l - 4 else 2)
    for _ in range(3):
        x, y = R.randrange(64), R.randrange(64)
        for k in range(60):
            put(a, x + R.randint(-9, 9), y + R.randint(-3, 3), 2)
    pack(a, [(0, 0, 0), (214, 226, 246), (140, 156, 196)], 6 | 13 << 8, 30, 0)
    return out


if __name__ == '__main__':
    import sys
    from PIL import Image

    L = fx_list()
    im = Image.new('RGB', (640, 260), (110, 140, 120))
    x = y = 2

    def show(a, pal, x, y):
        h, w = a.shape
        q = np.array(pal, np.uint8)[a]
        m = Image.fromarray(((a > 0) * 255).astype(np.uint8))
        im.paste(Image.fromarray(q), (x, y), m)

    for n, a in L:
        if x + a.shape[1] > 636:
            x = 2
            y += 34
        show(a, FXPAL, x, y)
        x += a.shape[1] + 3
    d = emotes()
    y += 40
    x = 2

    def un(d, w, h):
        b = np.frombuffer(d, np.uint8)
        b = np.stack([b & 15, b >> 4], 1).reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)
        return b

    for i in range(8):
        show(un(d[i * 128 : i * 128 + 128], 16, 16), EMPAL, x, y)
        x += 20
    show(un(d[1024:1056], 8, 8), EMPAL, x, y)
    x += 20
    for g in (0, 1):
        for a in toolbox(g):
            show(a, ITPAL, x, y)
            x += 20
    y += 30
    x = 2
    for k, w in enumerate(weather()[1:]):
        p = np.frombuffer(w[0][2048:], np.uint16)
        q = [((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8) for c in p]
        show(un(w[0][:2048], 64, 64), q, x, y)
        x += 70
    print('fx tiles', len(fx_build()[0]) // 32, fx_build()[2])
    im.resize((1280, 520), 0).save(sys.argv[1])
