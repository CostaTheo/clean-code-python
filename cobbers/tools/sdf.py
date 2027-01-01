"""Scene builder + pixel-art post process on top of sdf.c (original art generator)."""

import ctypes, os, subprocess, tempfile, hashlib, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('COB_CACHE', os.path.join(HERE, '..', 'build', 'cache'))


class Prim(ctypes.Structure):
    _fields_ = [
        ('type', ctypes.c_int),
        ('mat', ctypes.c_int),
        ('op', ctypes.c_int),
        ('polyoff', ctypes.c_int),
        ('polyn', ctypes.c_int),
        ('k', ctypes.c_float),
        ('scl', ctypes.c_float),
        ('p', ctypes.c_float * 8),
        ('inv', ctypes.c_float * 12),
        ('bc', ctypes.c_float * 3),
        ('br', ctypes.c_float),
    ]


_lib = None


def lib():
    global _lib
    if _lib is None:
        os.makedirs(CACHE, exist_ok=True)
        src = os.path.join(HERE, 'sdf.c')
        so = os.path.join(CACHE, 'sdf.so')
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            tmp = so + '.%d' % os.getpid()
            subprocess.check_call(
                ['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', tmp, src, '-lm']
            )
            os.replace(tmp, so)
        _lib = ctypes.CDLL(so)
    return _lib


def rot(ax, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]
    m[i, i] = c
    m[i, j] = -s
    m[j, i] = s
    m[j, j] = c
    return m


def trans(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


# ---- colour ramps: 6 tones each, tone 0 = outline ----
def _hsl(h, s, l):
    import colorsys

    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, min(max(l, 0), 1), min(max(s, 0), 1))
    return (r, g, b)


def ramp(h, s, l, spread=1.0, shift=14):
    """Hue-shifted ramp: shadows drift to blue-violet, lights to yellow."""
    out = []

    def toward(h, tgt, amt):
        d = ((tgt - h + 180) % 360) - 180
        return h + max(-amt, min(amt, d))

    for i, (dl, ds, sh) in enumerate(
        [(-0.30, 0.05, -2), (-0.20, 0.05, -1.4), (-0.10, 0.03, -0.7), (0, 0, 0), (0.13, -0.02, 0.7), (0.27, -0.05, 1.3)]
    ):
        hh = toward(h, 255, -sh * shift) if sh < 0 else toward(h, 55, sh * shift)
        ll = l + dl * spread if dl > 0 else l + dl * spread * min(1, l / 0.42)
        out.append(_hsl(hh, s + ds, max(0.045, min(0.97, ll))))
    return out


RAMPS = {
    'red': ramp(2, 0.72, 0.47),
    'orange': ramp(24, 0.88, 0.52),
    'yellow': ramp(45, 0.92, 0.54),
    'lime': ramp(82, 0.58, 0.47),
    'green': ramp(138, 0.48, 0.36),
    'teal': ramp(176, 0.58, 0.36),
    'cyan': ramp(192, 0.72, 0.50),
    'blue': ramp(214, 0.70, 0.46),
    'navy': ramp(226, 0.46, 0.29),
    'purple': ramp(268, 0.44, 0.46),
    'magenta': ramp(318, 0.58, 0.48),
    'pink': ramp(345, 0.74, 0.70),
    'brown': ramp(22, 0.42, 0.33),
    'tan': ramp(32, 0.46, 0.56),
    'sand': ramp(40, 0.52, 0.72),
    'cream': ramp(42, 0.48, 0.83, 0.8),
    'white': ramp(215, 0.18, 0.86, 0.8, 6),
    'silver': ramp(216, 0.12, 0.67, 1.05, 6),
    'grey': ramp(218, 0.09, 0.48, 1, 6),
    'dark': ramp(228, 0.14, 0.26, 0.9, 6),
    'black': ramp(240, 0.16, 0.14, 0.8, 6),
    'gold': ramp(43, 0.74, 0.48, 1.15),
    'copper': ramp(18, 0.54, 0.46, 1.1),
    'steel': ramp(206, 0.26, 0.52, 1.1, 8),
    'rust': ramp(14, 0.62, 0.38),
    'mint': ramp(158, 0.44, 0.64),
    'sky': ramp(203, 0.68, 0.69),
    'plum': ramp(292, 0.36, 0.30),
    'skin': [
        _hsl(14, 0.42, 0.27),
        _hsl(17, 0.45, 0.56),
        _hsl(21, 0.58, 0.67),
        _hsl(26, 0.72, 0.77),
        _hsl(29, 0.80, 0.84),
        _hsl(33, 0.85, 0.91),
    ],
    'skin2': [
        _hsl(14, 0.46, 0.20),
        _hsl(18, 0.42, 0.41),
        _hsl(22, 0.46, 0.51),
        _hsl(26, 0.52, 0.62),
        _hsl(29, 0.58, 0.71),
        _hsl(32, 0.65, 0.81),
    ],
    'skin3': [
        _hsl(12, 0.46, 0.14),
        _hsl(16, 0.43, 0.28),
        _hsl(19, 0.44, 0.37),
        _hsl(22, 0.45, 0.47),
        _hsl(25, 0.48, 0.57),
        _hsl(28, 0.52, 0.68),
    ],
    'skin4': [
        _hsl(10, 0.42, 0.09),
        _hsl(15, 0.40, 0.18),
        _hsl(18, 0.40, 0.25),
        _hsl(21, 0.41, 0.33),
        _hsl(24, 0.42, 0.42),
        _hsl(27, 0.43, 0.54),
    ],
    # landscape ramps
    'grass': [
        _hsl(150, 0.42, 0.17),
        _hsl(140, 0.40, 0.28),
        _hsl(118, 0.36, 0.37),
        _hsl(96, 0.42, 0.46),
        _hsl(82, 0.50, 0.56),
        _hsl(70, 0.58, 0.68),
    ],
    'dry': [
        _hsl(28, 0.42, 0.22),
        _hsl(34, 0.42, 0.38),
        _hsl(40, 0.46, 0.49),
        _hsl(46, 0.54, 0.60),
        _hsl(49, 0.62, 0.70),
        _hsl(52, 0.72, 0.81),
    ],
    'earth': [
        _hsl(8, 0.52, 0.18),
        _hsl(11, 0.55, 0.31),
        _hsl(14, 0.56, 0.41),
        _hsl(18, 0.58, 0.51),
        _hsl(23, 0.62, 0.61),
        _hsl(29, 0.68, 0.73),
    ],
    'gum': [
        _hsl(190, 0.38, 0.14),
        _hsl(176, 0.32, 0.24),
        _hsl(160, 0.26, 0.33),
        _hsl(138, 0.25, 0.43),
        _hsl(112, 0.30, 0.54),
        _hsl(86, 0.38, 0.67),
    ],
    'jungle': [
        _hsl(195, 0.50, 0.11),
        _hsl(175, 0.48, 0.18),
        _hsl(155, 0.46, 0.26),
        _hsl(132, 0.44, 0.35),
        _hsl(104, 0.46, 0.45),
        _hsl(80, 0.54, 0.58),
    ],
    'water': [
        _hsl(222, 0.58, 0.24),
        _hsl(214, 0.62, 0.36),
        _hsl(206, 0.64, 0.45),
        _hsl(199, 0.66, 0.54),
        _hsl(190, 0.68, 0.66),
        _hsl(182, 0.72, 0.82),
    ],
    'snow': [
        _hsl(222, 0.32, 0.42),
        _hsl(218, 0.36, 0.60),
        _hsl(214, 0.42, 0.74),
        _hsl(210, 0.48, 0.86),
        _hsl(206, 0.55, 0.93),
        _hsl(200, 0.60, 0.98),
    ],
    'rock': [
        _hsl(252, 0.18, 0.15),
        _hsl(244, 0.14, 0.27),
        _hsl(232, 0.11, 0.38),
        _hsl(220, 0.10, 0.49),
        _hsl(208, 0.12, 0.61),
        _hsl(196, 0.16, 0.74),
    ],
    'wood': [
        _hsl(12, 0.44, 0.15),
        _hsl(16, 0.43, 0.26),
        _hsl(21, 0.44, 0.36),
        _hsl(26, 0.45, 0.46),
        _hsl(31, 0.50, 0.57),
        _hsl(36, 0.56, 0.70),
    ],
    'coral': [
        _hsl(340, 0.50, 0.26),
        _hsl(346, 0.56, 0.42),
        _hsl(354, 0.64, 0.55),
        _hsl(4, 0.74, 0.66),
        _hsl(12, 0.82, 0.76),
        _hsl(24, 0.88, 0.86),
    ],
    'glowc': [
        _hsl(190, 0.8, 0.28),
        _hsl(188, 0.9, 0.42),
        _hsl(186, 0.9, 0.55),
        _hsl(182, 0.95, 0.68),
        _hsl(176, 0.9, 0.80),
        _hsl(170, 0.9, 0.93),
    ],
    'glowr': [
        _hsl(345, 0.8, 0.25),
        _hsl(350, 0.85, 0.40),
        _hsl(356, 0.9, 0.50),
        _hsl(8, 0.95, 0.60),
        _hsl(25, 0.95, 0.70),
        _hsl(45, 0.95, 0.86),
    ],
    'glowg': [
        _hsl(140, 0.7, 0.20),
        _hsl(130, 0.7, 0.32),
        _hsl(115, 0.7, 0.44),
        _hsl(95, 0.8, 0.56),
        _hsl(75, 0.85, 0.68),
        _hsl(62, 0.9, 0.84),
    ],
}
RNAMES = list(RAMPS)
RID = {n: i for i, n in enumerate(RNAMES)}
GLOW = {RID['glowc'], RID['glowr'], RID['glowg']}


def master_palette():
    """index 0 transparent; ramp r tone t -> 1 + r*6 + t"""
    pal = [(0, 0, 0)]
    for n in RNAMES:
        pal += [tuple(int(round(c * 255)) for c in t) for t in RAMPS[n]]
    return pal


class Scene:
    def __init__(s):
        s.pr = []
        s.poly = []
        s.st = [np.eye(4)]
        s.extra = []

    # transforms
    def push(s, *ms):
        m = s.st[-1]
        for x in ms:
            m = m @ x
        s.st.append(m)
        return s

    def pop(s):
        s.st.pop()
        return s

    def __enter__(s):
        return s

    def __exit__(s, *a):
        s.pop()

    def at(s, x=0, y=0, z=0, rx=0, ry=0, rz=0, sc=1, mz=False):
        m = trans(x, y, z) @ rot('y', ry) @ rot('z', rz) @ rot('x', rx)
        if sc != 1 or mz:
            k = np.eye(4)
            k[0, 0] = k[1, 1] = sc
            k[2, 2] = -sc if mz else sc
            m = m @ k
        return s.push(m)

    def _add(s, type, mat, p, local, rad, op=0, k=0, poly=None):
        m = s.st[-1] @ local
        A = m[:3, :3]
        sc = abs(np.linalg.det(A)) ** (1 / 3)
        im = np.linalg.inv(m)
        r = Prim()
        r.type = type
        r.mat = RID[mat] if isinstance(mat, str) else mat
        r.op = op
        r.k = k
        r.scl = sc
        for i, v in enumerate(p):
            r.p[i] = v
        for i in range(3):
            for j in range(4):
                r.inv[i * 4 + j] = im[i, j]
        for i in range(3):
            r.bc[i] = m[i, 3]
        r.br = rad * sc + 0.01
        if poly is not None:
            r.polyoff = len(s.poly) // 2
            r.polyn = len(poly)
            s.poly += [c for q in poly for c in q]
        s.pr.append(r)
        return s

    def sph(s, mat, x, y, z, r, **o):
        return s._add(0, mat, [r], trans(x, y, z), r, **o)

    def ell(s, mat, x, y, z, rx, ry, rz, rot3=(0, 0, 0), **o):
        l = trans(x, y, z) @ rot('y', rot3[1]) @ rot('z', rot3[2]) @ rot('x', rot3[0])
        return s._add(1, mat, [rx, ry, rz], l, max(rx, ry, rz), **o)

    def box(s, mat, x, y, z, hx, hy, hz, r=0.6, rot3=(0, 0, 0), **o):
        l = trans(x, y, z) @ rot('y', rot3[1]) @ rot('z', rot3[2]) @ rot('x', rot3[0])
        return s._add(2, mat, [hx, hy, hz, min(r, hx, hy, hz)], l, math.sqrt(hx * hx + hy * hy + hz * hz), **o)

    @staticmethod
    def _axis(a, b):
        a = np.array(a, float)
        b = np.array(b, float)
        d = b - a
        L = np.linalg.norm(d)
        y = d / max(L, 1e-9)
        t = np.array([1, 0, 0]) if abs(y[0]) < 0.9 else np.array([0, 0, 1.0])
        x = np.cross(t, y)
        x = x / np.linalg.norm(x)
        z = np.cross(x, y)
        m = np.eye(4)
        m[:3, 0] = x
        m[:3, 1] = y
        m[:3, 2] = z
        return m, L

    def cap(s, mat, a, b, r1, r2=None, **o):
        """tapered capsule from a to b"""
        r2 = r1 if r2 is None else r2
        m, L = s._axis(a, b)
        m[:3, 3] = a
        return s._add(3, mat, [max(L, 0.01), r1, r2], m, L + max(r1, r2), **o)

    def cyl(s, mat, a, b, r1, r2=None, rd=0.3, **o):
        """capped cylinder/cone from a to b"""
        r2 = r1 if r2 is None else r2
        m, L = s._axis(a, b)
        m[:3, 3] = (np.array(a) + np.array(b)) / 2
        return s._add(4, mat, [L / 2, r1, r2, min(rd, L / 2)], m, math.hypot(L / 2, max(r1, r2)), **o)

    def tor(s, mat, x, y, z, R, r, rot3=(0, 0, 0), **o):
        l = trans(x, y, z) @ rot('y', rot3[1]) @ rot('z', rot3[2]) @ rot('x', rot3[0])
        return s._add(5, mat, [R, r], l, R + r, **o)

    def pri(s, mat, pts, th, at=(0, 0, 0), rot3=(0, 0, 0), rd=0.25, bevel=0, **o):
        """extruded polygon in local XY, half thickness th"""
        l = trans(*at) @ rot('y', rot3[1]) @ rot('z', rot3[2]) @ rot('x', rot3[0])
        rad = math.sqrt(max(x * x + y * y for x, y in pts) + th * th)
        return s._add(6, mat, [th, min(rd, th), bevel], l, rad, poly=pts, **o)

    def both(s, f):
        """run f for +z and mirrored -z"""
        f(s)
        s.push(np.diag([1, 1, -1, 1.0]))
        f(s)
        s.pop()
        return s

    def gbuf(s, w, h, ppu, yaw, pitch, cx, cy, ss=4, light=(-0.28, 0.80, 0.53)):
        n = len(s.pr)
        arr = (Prim * max(n, 1))(*s.pr)
        poly = np.array(s.poly or [0, 0], np.float32)
        R = (rot('x', pitch) @ rot('y', yaw))[:3, :3].astype(np.float32)  # world -> view
        L = np.array(light, np.float32)
        L /= np.linalg.norm(L)
        key = hashlib.sha1(
            bytes(arr) + poly.tobytes() + R.tobytes() + L.tobytes() + repr((n, w, h, ppu, cx, cy, ss, 7)).encode()
        ).hexdigest()
        fn = os.path.join(CACHE, key[:2], key + '.npz')
        if os.path.exists(fn):
            try:
                d = np.load(fn)
                return d['m'], d['s'], d['z']
            except Exception:
                pass
        N = w * ss * h * ss
        m = np.zeros(N, np.uint8)
        sh = np.zeros(N, np.float32)
        z = np.zeros(N, np.float32)
        f = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
        cf = ctypes.c_float
        Rt = R.copy()
        lib().render(
            arr,
            n,
            f(poly, cf),
            w,
            h,
            ss,
            cf(ppu),
            f(Rt, cf),
            cf(cx),
            cf(cy),
            f(L, cf),
            f(m, ctypes.c_ubyte),
            f(sh, cf),
            f(z, cf),
        )
        m = m.reshape(h * ss, w * ss)
        sh = sh.reshape(h * ss, w * ss)
        z = z.reshape(h * ss, w * ss)
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        tmp = fn + '.%d.npz' % os.getpid()
        np.savez_compressed(tmp, m=m, s=sh, z=z)
        os.replace(tmp, fn)
        return m, sh, z


def blocks(a, ss):
    h, w = a.shape
    return a.reshape(h // ss, ss, w // ss, ss).transpose(0, 2, 1, 3).reshape(h // ss, w // ss, ss * ss)


TH = np.array([0.24, 0.40, 0.60, 0.80])


def pixelize(m, sh, z, ss=4, cover=0.5, outline=True, inner=2.2, prio=(), edge_light=True):
    """G-buffer -> palette indices (0 = clear, 1 + ramp*6 + tone)."""
    M = blocks(m, ss)
    S = blocks(sh, ss)
    Z = blocks(z, ss)
    H, W, K = M.shape
    hit = M != 255
    cov = hit.mean(2)
    fill = cov >= cover
    nm = len(RNAMES)
    cnt = np.zeros((H, W, nm), np.float32)
    for r in range(nm):
        cnt[:, :, r] = (M == r).sum(2) * (2.2 if r in GLOW or RNAMES[r] in prio else 1)
    mat = cnt.argmax(2)
    same = M == mat[:, :, None]
    c = np.maximum(same.sum(2), 1)
    shade = (S * same).sum(2) / c
    dep = np.where(hit, Z, 0).sum(2) / np.maximum(hit.sum(2), 1)
    tone = 1 + (shade[:, :, None] > TH[None, None, :]).sum(2)
    for r in GLOW:
        tone = np.where(mat == r, np.clip(tone + 1, 2, 5), tone)
    out = np.where(fill, 1 + mat * 6 + tone, 0)
    # inner contour lines: where a neighbour is clearly nearer, darken this pixel
    if inner:
        d = np.where(fill, dep, -1e9)
        drk = np.zeros((H, W), bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            n = np.full((H, W), -1e9)
            ys = slice(max(dy, 0), H + min(dy, 0))
            xs = slice(max(dx, 0), W + min(dx, 0))
            n[slice(max(-dy, 0), H + min(-dy, 0)), slice(max(-dx, 0), W + min(-dx, 0))] = d[ys, xs]
            drk |= fill & (n > d + inner)
        out = np.where(drk & ~np.isin(mat, list(GLOW)), 1 + mat * 6 + 0, out)
    if outline:
        f = np.pad(fill, 1)
        o = np.pad(mat, 1)
        res = out.copy()
        for dy, dx in ((1, 0), (0, 1), (0, -1), (-1, 0)):
            nb = f[1 + dy : H + 1 + dy, 1 + dx : W + 1 + dx]
            nm_ = o[1 + dy : H + 1 + dy, 1 + dx : W + 1 + dx]
            res = np.where((res == 0) & nb, 1 + nm_ * 6, res)
        out = res
    return out.astype(np.int16)


def to_rgba(idx, pal=None):
    p = np.array(pal or master_palette(), np.uint8)
    im = np.zeros(idx.shape + (4,), np.uint8)
    im[..., :3] = p[idx]
    im[..., 3] = np.where(idx > 0, 255, 0)
    return im
