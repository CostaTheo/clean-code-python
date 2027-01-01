"""Original Cobber part library. Robot faces +X, up +Y, its right side is +Z (nearest the viewer). 1 unit = 1 pixel."""

import math
from sdf import Scene


def fan(n, r0, r1, a0, a1, wob=0):
    """scalloped fan polygon"""
    pts = [(r0 * math.cos(math.radians(a0)), r0 * math.sin(math.radians(a0)))]
    for i in range(n * 2 + 1):
        a = math.radians(a0 + (a1 - a0) * i / (n * 2))
        r = r1 - (wob if i % 2 == 0 else 0)
        pts.append((r * math.cos(a), r * math.sin(a)))
    pts.append((r0 * math.cos(math.radians(a1)), r0 * math.sin(math.radians(a1))))
    return pts


def eye(s, mat, x, y, z, r=1.9, rim='black'):
    """round lens on both sides of a head"""

    def f(q):
        q.sph(rim, x - 0.5, y, z, r + 0.75)
        q.sph(mat, x + 0.25, y + 0.1, z + 0.35, r)

    s.both(f)


def slit(s, mat, x, y, z, hx=1.2, hy=0.9, hz=2.2, tilt=0, rim='black'):
    """angled glowing visor eyes"""

    def f(q):
        q.box(rim, x - 0.3, y, z, hx, hy + 0.8, hz + 0.8, 0.5, (tilt, 0, 0))
        q.box(mat, x + 0.5, y, z, hx, hy, hz, 0.5, (tilt, 0, 0))

    s.both(f)


# ---------------- chassis ----------------
def torso(s, c='grey', c2='dark', gem='glowc'):
    s.ell(c2, 0, 17.5, 0, 5, 3.6, 5.6)
    s.cyl(c2, (0, 18, 0), (0, 24, 0), 3.2, 4.2)
    s.box(c, 0, 26.5, 0, 6, 5.6, 7, 2.8).box(c, 2.6, 27, 0, 5, 4.4, 5.6, 2.2, op=1, k=1.5)
    s.cyl('gold', (5.5, 27.4, 0), (8.4, 27.4, 0), 3.9, 3.4, 0.6).sph(gem, 7.6, 27.4, 0, 2.7)
    s.cyl(c2, (0, 31, 0), (0, 35.5, 0), 2.9, 2.5)
    s.both(lambda q: q.sph(c2, 0, 29.5, 7.6, 3))


# ---------------- legs ----------------
def legs_biped(s, c, c2, p=0, chunky=1.0, foot='grey', toe=0):
    for z, ph in ((4.6, p), (-4.6, -p)):
        kx, ky = 1.5 + ph * 4, 9.5 + abs(ph) * 0.6
        fx, fy = ph * 7, 1.6 + max(0, -ph) * 1.5
        s.cap(c2, (0, 17, z), (kx, ky, z), 2.5 * chunky, 2.2 * chunky).sph(c, kx + 0.6, ky, z, 2.7 * chunky)
        s.cyl(c, (kx, ky, z), (fx, fy + 2, z), 2.4 * chunky, 3.5 * chunky, 1)
        s.box(foot, fx + 1.6, fy, z, 4.6 * chunky, 1.9, 2.9 * chunky, 1.2)
        if toe:
            s.box(c, fx + 4.6 * chunky, fy + 0.6, z, 1.6, 1.5, 2.6 * chunky, 0.8)


def legs_raptor(s, c, c2, p=0, claw='cream', tail=None):
    for z, ph in ((4.8, p), (-4.8, -p)):
        hx = -1
        kx, ky = 3.5 + ph * 3, 12.5
        ax, ay = -3.5 + ph * 5, 6.5 + max(0, -ph) * 1.5
        fx, fy = 0.5 + ph * 7, 1.3 + max(0, -ph) * 2
        s.cap(c, (hx, 17.5, z), (kx, ky, z), 4.1, 2.6).cap(c2, (kx, ky, z), (ax, ay, z), 2, 1.5).cap(
            c2, (ax, ay, z), (fx, fy + 0.8, z), 1.5, 1.7
        )
        for a in (-26, 0, 26):
            q = math.radians(a)
            s.cap(claw, (fx, fy, z), (fx + 6.4 * math.cos(q), fy - 0.5, z + 6.4 * math.sin(q)), 1.5, 0.5)
    if tail:
        s.cap(tail, (-3, 18, 0), (-11, 21, 0), 3.4, 1.2).cap(tail, (-3, 16.5, 0), (-10, 16, 0), 3, 0.9)


def legs_quad(s, c, c2, p=0, foot='dark', hoof=False, body=True, tail=None):
    if body:
        s.ell(c, -3.5, 14, 0, 9.5, 5, 6.2)
    for x, z, ph in ((3.5, 5, p), (3.5, -5, -p), (-10, 5, -p), (-10, -5, p)):
        fx = x + ph * 5
        fy = 1.5 + max(0, -ph) * 1.5
        s.sph(c, x, 13, z, 3.4).cyl(c2, (x, 12, z), (fx, fy + 1, z), 2.3, 2)
        s.cyl(foot, (fx + 0.4, fy - 1.2, z), (fx + 0.4, fy + 1.8, z), 3.1, 2.4, 0.8)
    if tail:
        s.cap(tail, (-12, 15, 0), (-18, 18, 0), 2, 0.8)


def legs_tread(s, c, c2, p=0, wide=1.0):
    s.box(c, -1, 15, 0, 7.5, 3, 5, 1.5)
    for z in (6.4, -6.4):
        pts = [(-12, 5), (-9, 1), (8, 1), (11.5, 5), (8.5, 11), (-8, 11)]
        s.pri('black', pts, 3.1 * wide, (0, 0.4, z), rd=1.2)
        s.pri(c, [(-8, 5.4), (-6.5, 3.5), (6, 3.5), (8, 5.4), (6, 8.6), (-5.5, 8.6)], 3.7 * wide, (0, 0.4, z), rd=0.8)
        for x in (-4.6, 0.2, 5):
            s.cyl(c2, (x, 6, z - 4.2), (x, 6, z + 4.2), 1.7, rd=0.4)
        for i in range(6):
            s.box('dark', -9.6 + i * 3.6 + p * 1.8, 11.6, z, 0.8, 0.7, 3.1 * wide, 0.2)


def legs_wheel(s, c, c2, p=0, hub='silver', big=6.2):
    s.box(c, -1, 15.5, 0, 8, 2.8, 4.2, 1.5).cap(c2, (-5, 14, 0), (-9, 8, 0), 2, 2)
    for x, z, r in ((5.5, 6.2, big), (5.5, -6.2, big), (-10, 0, big - 1)):
        s.cyl('black', (x, r, z - 2.1), (x, r, z + 2.1), r, rd=1.2).cyl(
            hub, (x, r, z - 2.5), (x, r, z + 2.5), r * 0.52, rd=0.5
        )
        a = p * 60
        s.box(c2, x, r, z, r * 0.5, 0.8, 2.8, 0.2, (0, 0, a)).box(c2, x, r, z, 0.8, r * 0.5, 2.8, 0.2, (0, 0, a))
    s.both(lambda q: q.cap(c2, (1, 14.5, 3), (5.5, 7, 6), 1.8))


def legs_hover(s, c, c2, p=0, glow='glowc'):
    s.ell(c, 0, 12, 0, 11.5, 4.6, 9.5).tor(c2, 0, 10.6, 0, 9.6, 1.9).cyl(c, (0, 13, 0), (0, 18, 0), 7, 4.5, 1)
    for a in range(0, 360, 60):
        q = math.radians(a + p * 20)
        s.cyl(
            glow,
            (7.5 * math.cos(q), 6.2, 6.6 * math.sin(q)),
            (7.5 * math.cos(q), 9.2, 6.6 * math.sin(q)),
            1.5,
            2.1,
            0.4,
        )


def wing_poly(L=17, W=9, n=4):
    pts = [(0, 2.5), (L * 0.55, 4), (L, 3)]
    for i in range(n):
        x = L - (i + 0.5) * L / n
        pts += [(x + L / n * 0.32, -W * (0.35 + 0.65 * (1 - abs(i / n - 0.35)))), (x - L / n * 0.15, -W * 0.28)]
    return pts + [(0, -3)]


def legs_flyer(s, c, c2, p=0, glow='glowr', feather='silver', span=17):
    s.ell(c2, -1, 15.5, 0, 6, 4, 5).both(
        lambda q: q.cap('grey', (1, 14, 3), (-1, 8, 3.4), 1.6, 1.3).cap('dark', (-1, 8, 3.4), (3, 6.5, 3.4), 1.3, 0.9)
    )

    def w(q):
        with q.at(-5, 23, 5, ry=62, rz=18 + p * 22):
            q.pri(c, wing_poly(span, 10), 1.3, rd=0.5, bevel=1.5).pri(
                feather, [(x * 0.62, y * 0.55 + 0.6) for x, y in wing_poly(span, 10)], 1.9, rd=0.5
            )

    s.both(w)
    s.both(lambda q: q.cyl('dark', (-4, 11, 4), (-5, 15, 4), 2.4, 1.9).sph(glow, -3.8, 10.4, 4, 1.9))


def legs_swim(s, c, c2, p=0, fin='cyan'):
    s.cap(c, (0, 17, 0), (-3, 9, 0), 5.6, 4).cap(c, (-3, 9, 0), (-10, 5 + p * 2, 0), 4, 2)
    s.pri(fin, [(0, 1), (-5, 8), (-8, 7), (-5, 0), (-8, -6), (-5, -7), (0, -1)], 1, (-10, 5 + p * 2, 0), rd=0.4)
    s.pri(fin, [(0, 0), (-4, 7), (2, 5)], 0.8, (-4, 15, 0), (0, 0, 20)).both(
        lambda q: q.pri(fin, [(0, 0), (3, -7), (-5, -6)], 0.8, (1, 12, 4.5), (-50, 0, 0))
    )
    s.ell(c2, 1.6, 12, 0, 4, 6.5, 3.8)


def legs_spider(s, c, c2, p=0, n=4, tip='dark', body=True):
    if body:
        s.ell(c, -2, 13.5, 0, 8, 4.6, 6.6)
    for i in range(n):
        a = 24 + i * (132 / max(1, n - 1))
        ph = p * (1 if i % 2 else -1)

        def f(q, a=a + ph * 9, ph=ph):
            r = math.radians(a)
            cx, sz = math.cos(r), math.sin(r)
            q.cap(c, (cx * 4, 14, sz * 4), (cx * 11, 19 + ph, sz * 9.5), 1.9, 1.5).cap(
                c2, (cx * 11, 19 + ph, sz * 9.5), (cx * 15.5, 0.8 + max(0, ph) * 2, sz * 13), 1.5, 0.6
            ).sph(tip, cx * 11, 19 + ph, sz * 9.5, 1.8)

        s.both(f)


def legs_serpent(s, c, c2, p=0, rattle=None):
    pts = [
        (0, 17, 0, 5.2),
        (-4, 10, 1 + p, 5),
        (1, 4.6, 5, 4.6),
        (9, 3.6, 1.5, 4),
        (7, 3, -6, 3.6),
        (-4, 2.8, -7.5, 3.2),
        (-12, 2.6, -2 + p, 2.5),
        (-17, 3.4, 4, 1.2),
    ]
    for a, b in zip(pts, pts[1:]):
        s.cap(c, a[:3], b[:3], a[3], b[3])
    for a, b in list(zip(pts, pts[1:]))[1:4]:
        m = [(a[i] + b[i]) / 2 for i in range(3)]
        s.ell(c2, m[0], m[1] + 2.2, m[2], 2.6, 2.6, 2.6)
    if rattle:
        s.sph(rattle, -17, 3.6, 4, 2)


# ---------------- arms (shoulder at origin, +Z outward). aim 0 = idle, 1 = attack ----------------
def arm_base(s, c, c2, aim, reach=1.0, pad=True):
    """returns the hand frame: caller draws the weapon with +X pointing where the arm points"""
    sh = 62 - 74 * aim
    el = 34 - 30 * aim
    s.at(0, 0, 0, rz=-sh)
    if pad:
        s.ell(c, 0, 0.4, 0.8, 4.4, 4.2, 3.9)
    s.cap(c2, (0, 0, 0.5), (7 * reach, 0, 1), 2, 1.9).sph('dark', 7 * reach, 0, 1, 2.3)
    s.at(7 * reach, 0, 1, rz=el)


def arm_end(s):
    s.pop()
    s.pop()


def W_fist(s, c, c2, sz=1.0):
    s.cyl(c, (0, 0, 0), (6, 0, 0), 2.6, 3.4 * sz, 0.8).box(c2, 8.4, 0, 0, 3.4 * sz, 3.4 * sz, 3.4 * sz, 1.4)
    for y in (-2, 0, 2):
        s.box(c, 11.4 * (0.7 + 0.3 * sz), y * sz, 0, 0.9, 0.8, 3 * sz, 0.4)


def W_rifle(s, c, c2, l=13, r=1.5, glow='glowr'):
    s.box(c, 4, 0.2, 0, 5, 3, 2.7, 1).cyl(c2, (8, 0.6, 0), (8 + l * 0.7, 0.6, 0), r, rd=0.3).cyl(
        c, (7 + l * 0.7, 0.6, 0), (10 + l * 0.7, 0.6, 0), r + 0.9, rd=0.5
    ).box(c2, 4, 3.6, 0, 3, 0.9, 1, 0.3).sph(glow, 7, 3.4, 0, 1)


def W_gatling(s, c, c2, n=6):
    s.cyl(c, (0, 0, 0), (7, 0, 0), 3.9, 4.3, 1)
    for i in range(n):
        a = i * 2 * math.pi / n
        s.cyl(c2, (6, 2.5 * math.cos(a), 2.5 * math.sin(a)), (15, 2.5 * math.cos(a), 2.5 * math.sin(a)), 1.1, rd=0.2)
    s.cyl(c, (12, 0, 0), (13.6, 0, 0), 4, rd=0.3)


def W_cannon(s, c, c2, glow='glowr'):
    s.cyl(c, (-1, 0, 0), (8, 0, 0), 4.4, 5, 1.2).cyl(c2, (7, 0, 0), (13, 0, 0), 4, 5.4, 0.6).cyl(
        'black', (11, 0, 0), (13.6, 0, 0), 3.7, rd=0.1
    ).sph(glow, 11.5, 0, 0, 2.4)


def W_beam(s, c, c2, glow='glowc'):
    s.cyl(c, (-1, 0, 0), (6, 0, 0), 3.4, 3.9, 1)
    for a in (0, 120, 240):
        with s.at(0, 0, 0, rx=a):
            s.cap(c2, (5, 3.2, 0), (14, 1.6, 0), 1.2, 0.7)
    s.sph(glow, 9, 0, 0, 2.3).sph(glow, 13, 0, 0, 1.4)


def W_pod(s, c, c2, tip='red', n=2):
    s.box(c, 5, 1.5, 0, 6, 4.8, 4.4, 1.2)
    for y in (-0.8, 3.6):
        for z in ((-2, 2) if n == 2 else (0,)):
            s.cyl('black', (10, y, z), (11.3, y, z), 1.8, rd=0.2).cap(tip, (9.6, y, z), (11.6, y, z), 1.4, 0.6)


def W_blade(s, c, c2, L=17, W=3.6):
    s.cyl(c, (0, 0, 0), (5, 0, 0), 2.8, 3.2, 0.8).pri(
        c2, [(4, -W * 0.8), (L * 0.7, -W), (L + 3, W * 0.4), (L * 0.6, W * 0.9), (4, W * 0.6)], 0.95, rd=0.15, bevel=1.6
    )


def W_claw(s, c, c2, L=8, n=3):
    s.cyl(c, (0, 0, 0), (5.5, 0, 0), 2.7, 3.7, 0.8).sph(c, 6, 0, 0, 3.5)
    for i in range(n):
        a = (i - (n - 1) / 2) * 30
        with s.at(7, 0, 0, rx=0, rz=a):
            s.cap(c2, (0, 0, 0), (L * 0.6, 1, 0), 1.5, 1.2).cap(c2, (L * 0.6, 1, 0), (L * 1.15, -1.4, 0), 1.2, 0.25)


def W_hammer(s, c, c2, sz=1.0):
    s.cyl(c, (0, 0, 0), (7, 0, 0), 2, 2.2, 0.5).cyl(c2, (10, -6.5 * sz, 0), (10, 6.5 * sz, 0), 4.2 * sz, rd=1).cyl(
        c, (10, -7.3 * sz, 0), (10, -4.6 * sz, 0), 4.9 * sz, rd=0.8
    ).cyl(c, (10, 4.6 * sz, 0), (10, 7.3 * sz, 0), 4.9 * sz, rd=0.8)


def W_drill(s, c, c2, L=12):
    s.cyl(c, (-1, 0, 0), (5, 0, 0), 3.6, 4.4, 1).cyl(c2, (5, 0, 0), (5 + L, 0, 0), 4.1, 0.3, 0.1)
    for i in range(4):
        t = i / 4
        s.tor(c, 6 + L * t, 0, 0, 3.9 * (1 - t) + 0.2, 0.75, (0, 0, 72))


def W_shield(s, c, c2, sz=1.0, pts=None):
    s.cyl(c, (0, 0, 0), (6, 0, 0), 2.3, 2.6, 0.6)
    pts = pts or [(-5, 7), (5, 8), (9, 2), (7, -7), (0, -11), (-7, -7), (-9, 2)]
    with s.at(5, 0, 4.2, rz=55):
        s.pri(c, [(x * sz, y * sz) for x, y in pts], 1.5, rd=0.8).pri(
            c2, [(x * 0.62 * sz, y * 0.62 * sz) for x, y in pts], 2.4, rd=0.8
        )


def W_wrench(s, c, c2, glow='glowg'):
    s.cyl(c, (0, 0, 0), (5, 0, 0), 2.6, 3, 0.8).cyl(c2, (4, 0, 0), (11, 0, 0), 1.5, rd=0.3).tor(
        c2, 14, 0, 0, 3.4, 1.5, (90, 0, 0)
    ).box(c2, 18.6, 0, 0, 2.2, 1.5, 2, 0.2, op=2).sph(glow, 5, 3, 0, 1.5)


def W_dish(s, c, c2, glow='glowc'):
    s.cyl(c, (0, 0, 0), (6, 0, 0), 2.6, 3, 0.8).sph(c2, 13, 0, 0, 7.2).sph(c, 16.4, 0, 0, 7.6, op=2).box(
        c, 20, 0, 0, 7, 9, 9, 0, op=2
    ).cap(c, (7, 0, 0), (14, 0, 0), 0.8).sph(glow, 14.5, 0, 0, 1.6)


def W_needle(s, c, c2, glow='glowg'):
    s.cyl(c, (-1, 0, 0), (5, 0, 0), 3, 3.4, 1).cyl(glow, (4, 0, 0), (9, 0, 0), 2.8, rd=0.4).cyl(
        c, (8.6, 0, 0), (10.4, 0, 0), 3.3, 2, 0.4
    ).cyl(c2, (10, 0, 0), (19, 0, 0), 1, 0.15, 0.05)


def W_net(s, c, c2, glow='sand'):
    s.cyl(c, (-1, 0, 0), (6, 0, 0), 3.2, 3.6, 1).cyl(c2, (5, 0, 0), (12, 0, 0), 3, 6.2, 0.5).cyl(
        'black', (10.6, 0, 0), (12.4, 0, 0), 5.2, rd=0.1
    ).ell(glow, 11, 0, 0, 1.6, 4, 4)


def W_pincer(s, c, c2, sz=1.0):
    s.cyl(c, (0, 0, 0), (5, 0, 0), 2.4, 3, 0.8).ell(c, 7.5, 0, 0, 4 * sz, 4 * sz, 3.2 * sz)
    s.pri(c2, [(7, 1), (10, 6 * sz), (16 * sz, 5.6 * sz), (19 * sz, 1), (14 * sz, 2.4), (10, 1)], 2, rd=0.7).pri(
        c2, [(7, -1), (10, -5 * sz), (15 * sz, -4.4 * sz), (17.5 * sz, -0.6), (13 * sz, -1.6), (10, -0.8)], 1.8, rd=0.7
    )


def W_wing(s, c, c2, L=17):
    s.pri(c, wing_poly(L, 11, 4), 1.5, (0, 0, 0.5), rd=0.5, bevel=1.4).pri(
        c2, [(x * 0.6, y * 0.5 + 0.8) for x, y in wing_poly(L, 11, 4)], 2.2, (0, 0, 0.5), rd=0.6
    )


def W_tent(s, c, c2, n=3, tip='glowc'):
    for i in range(n):
        y = (i - (n - 1) / 2) * 3.2
        s.cap(c, (0, y * 0.4, 0), (6, y, 0), 1.9, 1.6).cap(c, (6, y, 0), (12, y * 1.8 - 1.5, 0), 1.6, 1.2).cap(
            c2, (12, y * 1.8 - 1.5, 0), (16, y * 1.5 + 2, 0), 1.2, 0.5
        ).sph(tip, 16, y * 1.5 + 2, 0, 1.1)


def W_saw(s, c, c2):
    s.cyl(c, (0, 0, 0), (6, 0, 0), 2.6, 3, 0.7).box(c, 7, 0, 0, 3, 2.2, 3.2, 0.8)
    pts = []
    for i in range(20):
        a = i * math.pi / 10
        r = 7.4 if i % 2 else 5.6
        pts.append((r * math.cos(a), r * math.sin(a)))
    s.pri(c2, pts, 0.8, (12, 0, 0), rd=0.1).cyl('dark', (12, 0, -1.6), (12, 0, 1.6), 2.2, rd=0.4)


def W_horn(s, c, c2, glow='gold'):
    s.cyl(c, (-1, 0, 0), (5, 0, 0), 2.6, 3, 0.8).cyl(c2, (5, 0, 0), (15, 0, 0), 1.8, 6.4, 0.4).cyl(
        'black', (13.6, 0, 0), (15.4, 0, 0), 5.2, rd=0.1
    ).sph(glow, 13.4, 0, 0, 2)


def W_bag(s, c, c2):
    s.cyl(c, (0, 0, 0), (5, 0, 0), 2.6, 2.8, 0.7).ell(c2, 8.5, 0, 0, 5.4, 5.6, 5).box(
        c, 8.5, 4.6, 0, 3, 1.3, 3, 0.5
    ).box('cream', 9.5, 0, 4.8, 2, 2, 0.5, 0.2)


WEAPONS = {k[2:]: v for k, v in list(globals().items()) if k.startswith('W_')}


def arm(s, weapon, c, c2, aim=0, pad=None, joint='grey', reach=1.0, **kw):
    arm_base(s, pad or c, joint, aim, reach)
    WEAPONS[weapon](s, c, c2, **kw)
    arm_end(s)


LEGS = {k[5:]: v for k, v in list(globals().items()) if k.startswith('legs_')}
