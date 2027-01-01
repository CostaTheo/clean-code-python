"""Original soundtrack: synthesised instruments, drums, sound effects, and songs written in scale degrees."""

import numpy as np, math, random, re

SR = 18157
rng = np.random.RandomState(7)


def q8(x, peak=0.96):
    x = np.asarray(x, float)
    m = np.abs(x).max() or 1
    return np.clip(np.round(x / m * 127 * peak), -128, 127).astype(np.int8)


def t_(n):
    return np.arange(n) / SR


def lp(x, k):
    y = np.zeros(len(x))
    s = 0.0
    for i, v in enumerate(x):
        s += k * (v - s)
        y[i] = s
    return y


def cyc(h, L=64, rep=1):
    """looped waveform from harmonic list [(n, amp, phase)], rep cycles per loop"""
    N = L * rep
    p = np.arange(N) / N * 2 * np.pi
    return sum(a * np.sin(p * n + f) for n, a, f in h)


SMP = []
INS = []
INAME = {}


def inst(name, data, loop, f0, vol, atk=60, dec=6, sus=170, rel=20, vib=0, vrate=3, vdelay=18):
    """f0 = pitch in Hz of the sample at native rate"""
    SMP.append((q8(data), loop, int(round(4096 * 261.626 / f0))))
    INAME[name] = len(INS)
    INS.append((len(SMP) - 1, 0, vol, atk, dec, sus, rel, vib, vrate, vdelay))


def ks(f, sec, bright=0.5, damp=0.996, seed=1, body=0):
    """plucked string"""
    R = np.random.RandomState(seed)
    n = int(SR / f)
    b = R.uniform(-1, 1, n)
    b = lp(b, 0.25 + bright * 0.7)
    b -= b.mean()
    N = int(sec * SR)
    y = np.zeros(N)
    y[:n] = b
    for i in range(n, N):
        y[i] = damp * (bright * y[i - n] + (1 - bright) * 0.5 * (y[i - n] + y[i - n - 1 if i > n else 0]))
    if body:
        y = y + body * lp(y, 0.08)
    return y * np.minimum(1, (N - np.arange(N)) / 900)


# ---- melodic instruments ----
inst(
    'square',
    cyc([(n, 1 / n * math.sin(math.pi * n * 0.25) * 1.4 * math.exp(-n / 14), 0) for n in range(1, 24)]),
    64,
    SR / 64,
    30,
    120,
    5,
    150,
    26,
    3,
    3,
    16,
)
inst('flute', cyc([(1, 1, 0), (2, 0.22, 0.4), (3, 0.12, 1), (4, 0.03, 0)]), 64, SR / 64, 46, 34, 3, 200, 18, 4, 3, 14)


def multi(cents, harm, L=64, rep=40):
    N = L * rep
    x = np.zeros(N)
    for c, a in cents:
        k = round(rep * 2 ** (c / 1200))
        x += a * sum(h * np.sin(np.arange(N) / N * 2 * np.pi * k * n + n * (1.3 + c)) for n, h in harm)
    return x


saw = lambda m, d: [(n, math.exp(-n / d) / n**0.8) for n in range(1, m)]
inst(
    'accord',
    multi([(0, 1), (44, 0.8)], [(1, 1), (2, 0.7), (3, 0.5), (4, 0.5), (5, 0.25), (6, 0.2), (7, 0.12)], 64, 40),
    2560,
    SR / 64,
    30,
    70,
    2,
    210,
    30,
    2,
    3,
    20,
)
inst('strings', multi([(-43, 0.8), (0, 1), (43, 0.8)], saw(16, 6), 64, 40), 2560, SR / 64, 27, 11, 1, 230, 9)
inst(
    'bass',
    cyc([(1, 1, 0), (2, 0.5, 0.3), (3, 0.25, 0.2), (4, 0.08, 0), (5, 0.05, 0)], 128),
    128,
    SR / 128,
    62,
    200,
    7,
    120,
    40,
)
inst('guitar', ks(196, 1.1, 0.45, 0.997, 3, 0.5), 0, 196, 62, 255, 0, 255, 14)
inst(
    'marimba',
    np.exp(-t_(7000) * 9) * np.sin(2 * np.pi * 262 * t_(7000))
    + 0.35 * np.exp(-t_(7000) * 26) * np.sin(2 * np.pi * 262 * 3.9 * t_(7000))
    + 0.1 * np.exp(-t_(7000) * 60) * np.sin(2 * np.pi * 262 * 9.2 * t_(7000)),
    0,
    262,
    66,
    255,
    0,
    255,
    16,
)
inst(
    'bell',
    np.exp(-t_(16000) * 3.4)
    * np.sin(2 * np.pi * 524 * t_(16000) + 1.6 * np.exp(-t_(16000) * 7) * np.sin(2 * np.pi * 524 * 3.5 * t_(16000))),
    0,
    524,
    44,
    255,
    0,
    255,
    8,
)
inst(
    'organ',
    cyc([(1, 1, 0), (2, 0.6, 0), (3, 0.35, 0), (4, 0.3, 0), (6, 0.15, 0), (8, 0.15, 0)]),
    64,
    SR / 64,
    30,
    160,
    1,
    230,
    40,
    2,
    4,
    10,
)
_d = multi([(0, 1), (9, 0.5)], saw(18, 9), 64, 40)
_d = np.tanh(_d / np.abs(_d).max() * 4.2)
inst('dist', _d, 2560, SR / 64, 23, 200, 2, 200, 40, 2, 4, 14)
inst(
    'brass',
    cyc([(n, math.exp(-n / 5) * (1 if n > 1 else 0.8), 0.2 * n) for n in range(1, 16)]),
    64,
    SR / 64,
    34,
    46,
    4,
    190,
    26,
    2,
    3,
    16,
)
inst('pick', ks(98, 0.8, 0.7, 0.994, 5, 0.2), 0, 98, 66, 255, 0, 255, 30)
_p = multi([(-43, 0.7), (0, 1), (43, 0.7)], [(1, 1), (2, 0.5), (3, 0.55), (4, 0.22), (5, 0.08), (8, 0.04)], 64, 40)
inst('choir', _p, 2560, SR / 64, 38, 7, 1, 235, 7, 3, 2, 10)
inst('banjo', ks(294, 0.6, 0.86, 0.988, 9), 0, 294, 54, 255, 0, 255, 24)
inst('synth', cyc([(n, 1 / n * math.exp(-n / 8), 0) for n in range(1, 20)]), 64, SR / 64, 28, 255, 14, 70, 40)
inst(
    'piano',
    sum(
        a * np.exp(-t_(13000) * d) * np.sin(2 * np.pi * 262 * n * (1 + 0.0006 * n * n) * t_(13000))
        for n, a, d in ((1, 1, 3.2), (2, 0.5, 4.2), (3, 0.3, 5.5), (4, 0.16, 7), (5, 0.1, 9), (6, 0.06, 12))
    ),
    0,
    262,
    56,
    255,
    0,
    255,
    12,
)


# ---- drums: one instrument, note picks the hit ----
def env(n, d):
    return np.exp(-t_(n) * d)


def nz(n):
    return rng.uniform(-1, 1, n)


def sweep(n, f0, f1, k):
    f = f1 + (f0 - f1) * np.exp(-t_(n) * k)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def hp(x):
    return np.diff(np.concatenate([[0], x]))


DR = {
    'k': sweep(3600, 190, 46, 30) * env(3600, 13) + 0.2 * nz(3600) * env(3600, 200),
    's': 0.8 * lp(nz(3400), 0.7) * env(3400, 20) + 0.7 * sweep(3400, 260, 170, 40) * env(3400, 28),
    'h': hp(hp(nz(900))) * env(900, 90) * 0.6,
    'o': hp(hp(nz(4200))) * env(4200, 15) * 0.6,
    'c': lp(nz(2600), 0.6) * (env(2600, 34) + 0.6 * np.roll(env(2600, 90), 260) * (np.arange(2600) > 260)),
    't': sweep(4200, 170, 82, 14) * env(4200, 11),
    'T': sweep(3400, 250, 140, 16) * env(3400, 14),
    'x': hp(nz(1300)) * np.minimum(1, np.arange(1300) / 400) * env(1300, 40) * 0.5,
    'w': np.sin(2 * np.pi * 880 * t_(900)) * env(900, 90) + 0.5 * np.sin(2 * np.pi * 1320 * t_(900)) * env(900, 110),
    'C': (hp(nz(11000)) + 0.3 * nz(11000)) * env(11000, 5) * 0.8,
    'm': hp(hp(nz(2400))) * (env(2400, 30)) * (0.6 + 0.4 * np.sin(2 * np.pi * 60 * t_(2400))) * 0.7,
    'K': (
        np.sin(2 * np.pi * 420 * t_(3800))
        + 0.8 * np.sin(2 * np.pi * 683 * t_(3800))
        + 0.6 * np.sin(2 * np.pi * 1131 * t_(3800))
        + 0.5 * nz(3800) * env(3800, 70)
    )
    * env(3800, 16),
}
DVOL = dict(k=1, s=0.9, h=0.34, o=0.36, c=0.7, t=0.95, T=0.85, x=0.34, w=0.5, C=0.55, m=0.36, K=0.5)
DN = {}
DBASE = len(SMP)
for i, (k, d) in enumerate(DR.items()):
    DN[k] = i
    SMP.append((q8(d, 0.96 * DVOL[k]), 0, 4096))
INAME['drums'] = len(INS)
INS.append((DBASE, 1, 64, 255, 0, 255, 30, 0, 0, 0))
# ---- sound effects ----
SFX = {}


def sf(name, x, peak=0.9, rate=1):
    SFX[name] = (q8(x, peak), 0, int(4096 * rate))


def tone(f, n, kind='sq', d=8):
    f = np.broadcast_to(np.asarray(f, float), (n,)) if np.ndim(f) else np.full(n, float(f))
    p = np.cumsum(f) / SR
    w = (
        np.sign(np.sin(2 * np.pi * p)) * 0.6
        if kind == 'sq'
        else np.sin(2 * np.pi * p) if kind == 'sin' else 2 * (p % 1) - 1
    )
    return w * env(n, d)


def seq(*a):
    return np.concatenate(a)


def chirp(f0, f1, n, kind='sq', d=8):
    return tone(np.linspace(f0, f1, n), n, kind, d)


_m = np.interp(np.arange(17000), [0, 2500, 9000, 17000], [96, 142, 134, 88]) * (1 + 0.012 * np.sin(np.arange(17000) / 900))
sf(
    'MOO',
    lp(lp(tone(_m, 17000, 'saw', 0.3), np.interp(np.arange(17000), [0, 3000, 17000], [0.06, 0.2, 0.1]).mean()), 0.3)
    * np.interp(np.arange(17000), [0, 1800, 11000, 17000], [0, 1, 0.9, 0]),
    0.9,
)
sf('DOOR', seq(lp(nz(1400), 0.2) * env(1400, 30), lp(nz(1800), 0.12) * env(1800, 24)), 0.8)
sf('STEPOUT', lp(nz(2200), 0.25) * np.hanning(2200), 0.6)
sf('ALERT', seq(tone(880, 900, d=6), tone(1320, 2600, d=9)), 0.7)
sf('OPEN', seq(tone(523, 700), tone(784, 1500)), 0.5)
sf('CURSOR', tone(988, 620, d=34), 0.45)
sf('TALK', tone(440, 620, 'sin', 40) + 0.3 * tone(880, 620, 'sin', 50), 0.6)
sf('TICK', tone(1400, 380, 'sin', 50), 0.4)
sf('OK', seq(tone(784, 600, d=12), tone(1175, 1500, d=16)), 0.55)
sf('EMOTE', chirp(600, 1300, 1500, 'sin', 12), 0.6)
sf('HOP', chirp(300, 760, 1900, 'sin', 9), 0.6)
sf('RUMBLE', lp(nz(15000), 0.05) * np.hanning(15000), 0.95)
sf('HEAL', seq(*[tone(f, 1300, 'sin', 9) for f in (523, 659, 784, 1047, 1319)]), 0.6)
sf(
    'CHAPTER',
    sum(np.pad(tone(f, 15000 - i * 1500, 'sin', 3), (i * 1500, 0)) for i, f in enumerate((294, 440, 587, 740, 880))),
    0.7,
)
sf('BOOM', lp(nz(12000), 0.22) * env(12000, 7) + sweep(12000, 120, 34, 9) * env(12000, 6), 0.98)
sf('BREAK', lp(nz(6000), 0.5) * env(6000, 14) + 0.5 * tone(np.linspace(900, 180, 6000), 6000, 'sq', 14), 0.9)
sf('CHARGE', chirp(180, 900, 3000, 'saw', 4) * np.linspace(0.2, 1, 3000), 0.5)
sf('SLASH', hp(nz(2600)) * np.hanning(2600) ** 0.6 * np.linspace(1, 0.3, 2600), 0.8)
sf('SMASH', lp(nz(5200), 0.3) * env(5200, 14) + sweep(5200, 200, 50, 20) * env(5200, 10), 0.95)
sf('PUNCH', lp(nz(2200), 0.35) * env(2200, 30) + sweep(2200, 260, 80, 30) * env(2200, 24), 0.9)
sf('SHOT', nz(1900) * env(1900, 34) + sweep(1900, 700, 120, 40) * env(1900, 26), 0.8)
sf('CANNON', lp(nz(9000), 0.3) * env(9000, 9) + sweep(9000, 220, 40, 14) * env(9000, 8), 0.98)
sf('ROCKET', lp(nz(8000), 0.35) * np.linspace(0.2, 1, 8000) * env(8000, 2), 0.8)
sf('ZAP', tone(600 + 500 * np.sign(np.sin(np.arange(4200) / 38)), 4200, 'saw', 9), 0.6)
sf('BEAM', tone(1100 + 300 * np.sin(np.arange(8000) / 60), 8000, 'saw', 3) * np.hanning(8000) ** 0.3, 0.55)
sf('MISS', hp(nz(2600)) * np.hanning(2600), 0.5)
sf(
    'CRIT',
    seq(
        nz(800) * env(800, 30),
        lp(nz(6000), 0.4) * env(6000, 10) + tone(np.linspace(1500, 200, 6000), 6000, 'sq', 10) * 0.6,
    ),
    0.98,
)
sf('HIT', nz(2400) * env(2400, 30) + sweep(2400, 400, 90, 30) * env(2400, 20), 0.85)
sf(
    'FLASH',
    sum(
        np.pad(tone(f, 9000 - i * 700, 'sin', 5), (i * 700, 0)) for i, f in enumerate((440, 554, 659, 880, 1109, 1319))
    ),
    0.8,
)
sf('FOCUS', chirp(260, 620, 5000, 'sin', 3) * np.hanning(5000), 0.7)
sf('SCAN', tone(1200 + 500 * np.sin(np.arange(5200) / 260), 5200, 'sin', 4), 0.6)
sf('READY', seq(tone(660, 500, d=14), tone(990, 1300, d=18)), 0.5)
sf('BAD', seq(tone(180, 1300, d=8), tone(140, 1900, d=9)), 0.6)
sf('LEVEL', seq(*[tone(f, 1400, 'sq', 7) for f in (523, 659, 784)], tone(1047, 5200, 'sq', 5)), 0.6)
sf('GET', seq(tone(659, 1200, d=6), tone(784, 1200, d=6), tone(988, 1200, d=6), tone(1319, 4200, d=6)), 0.55)
sf('BACK', seq(tone(587, 600, d=14), tone(440, 1100, d=18)), 0.45)
sf(
    'EQUIP',
    seq(hp(nz(700)) * env(700, 60), np.zeros(500), tone(1568, 1600, 'sin', 22) + hp(nz(1600)) * env(1600, 50)),
    0.7,
)
sf('BUY', seq(tone(1568, 900, 'sin', 14), tone(2093, 3600, 'sin', 9)), 0.6)
# story extras
sf(
    'SWITCH',
    seq(hp(nz(500)) * env(500, 70), np.zeros(700), lp(nz(2600), 0.3) * env(2600, 30) + tone(220, 2600, 'sin', 20)),
    0.9,
)
sf(
    'HUM',
    sum(a * np.sin(2 * np.pi * f * t_(26000)) for f, a in ((220, 1), (330, 0.6), (440, 0.5), (554, 0.35)))
    * np.hanning(26000),
    0.8,
)
sf('THUNDER', lp(nz(26000), 0.07) * env(26000, 2.4) + 0.2 * lp(nz(26000), 0.3) * env(26000, 9), 0.98)
sf(
    'CROWD',
    lp(nz(20000), 0.32) * np.hanning(20000) * (0.7 + 0.3 * np.sin(np.arange(20000) / 900))
    + 0.12
    * sum(tone(f + 40 * np.sin(np.arange(20000) / 700 + f), 20000, 'sin', 1) for f in (520, 660, 810))
    * np.hanning(20000),
    0.8,
)
sf('SPLASH', lp(nz(8000), 0.5) * np.minimum(1, np.arange(8000) / 500) * env(8000, 9), 0.85)
sf(
    'TRAMBELL',
    sum(
        np.pad(tone(1760, 5000, 'sin', 9) + 0.5 * tone(2640, 5000, 'sin', 12), (i * 3200, 6400 - i * 3200))
        for i in range(3)
    ),
    0.7,
)
sf('HORN', (tone(277, 12000, 'saw', 0.5) + tone(349, 12000, 'saw', 0.5)) * np.hanning(12000) ** 0.25, 0.7)
sf(
    'ENGINE',
    lp(tone(62 + 20 * np.sin(np.arange(16000) / 5000), 16000, 'saw', 0.6) + 0.3 * nz(16000), 0.3)
    * np.hanning(16000) ** 0.4,
    0.9,
)
sf('WHISTLE', tone(2300 + 60 * np.sign(np.sin(np.arange(6500) / 90)), 6500, 'sin', 2), 0.6)
sf(
    'BIRD',
    seq(
        chirp(1900, 2700, 1400, 'sin', 9),
        np.zeros(600),
        chirp(2500, 1700, 1700, 'sin', 9),
        np.zeros(500),
        chirp(2000, 2900, 1700, 'sin', 9),
    ),
    0.5,
)
sf('POWERDOWN', chirp(700, 50, 15000, 'saw', 1.6) * np.linspace(1, 0.3, 15000), 0.7)
sf('STATIC', hp(nz(9000)) * (np.sin(np.arange(9000) / 170) > -0.2) * np.hanning(9000) ** 0.4, 0.45)
sf('ICE', hp(hp(nz(3600))) * env(3600, 14) + 0.5 * tone(2637, 3600, 'sin', 12), 0.6)
sf('CLANK', DR['K'], 0.9)
sf('FIZZ', hp(nz(5200)) * np.linspace(1, 0, 5200) ** 2, 0.5)
sf('CHOMP', seq(lp(nz(900), 0.5) * env(900, 40), np.zeros(900), lp(nz(900), 0.5) * env(900, 40)), 0.9)
for i, r in enumerate((1, 4 / 3, 3 / 2, 5 / 3)):
    sf(
        'CHIME%d' % (i + 1),
        sum(
            a * tone(f, 15000, 'sin', d) for f, a, d in ((440, 1, 3.2), (880, 0.5, 5), (1213, 0.35, 8), (2376, 0.2, 13))
        ),
        0.75,
        r,
    )  # the first four notes of the song
SFXN = list(SFX)
# ---- composing ----
MODE = {
    'maj': [0, 2, 4, 5, 7, 9, 11],
    'min': [0, 2, 3, 5, 7, 8, 10],
    'dor': [0, 2, 3, 5, 7, 9, 10],
    'mix': [0, 2, 4, 5, 7, 9, 10],
    'lyd': [0, 2, 4, 6, 7, 9, 11],
}
DUR = {'w': 16, 'h': 8, 'q': 4, 'e': 2, 's': 1}


def dur(s):
    n = 0
    for c in s:
        n = n * 1.5 if c == '.' and len(s) == 2 else n + (last // 2 if c == '.' else DUR[c])
        last = DUR.get(c, 0)
    return int(n)


class Song:
    def __init__(s, name, bpm, key, mode, bar=16):
        s.name, s.bpm, s.key, s.mode, s.bar = name, bpm, key, MODE[mode], bar
        s.ev = [[] for _ in range(6)]
        s.len = 0
        s.loop = 0
        s.vol = [100] * 6

    def deg(s, d, acc=0, octv=0):
        d -= 1
        return s.key + s.mode[d % 7] + 12 * (d // 7 + octv) + acc

    def mel(s, txt, shift=0):
        out = []
        for tk in txt.replace('|', ' ').split():
            m = re.fullmatch(r"([#b]?)([0-7])(['&,]*)([whqes.]+)", tk)
            assert m, (s.name, tk)
            a, d, o, l = m.groups()
            n = dur(l)
            out.append(
                (
                    (
                        None
                        if d == '0'
                        else s.deg(int(d), {'#': 1, 'b': -1, '': 0}[a], o.count("'") - o.count(',')) + shift
                    ),
                    n,
                )
            )
        return out

    def chord(s, tk):
        m = re.fullmatch(r"([1-7])([Mm7s]*)(?:/([1-7]))?", tk)
        assert m, (s.name, tk)
        r = int(m[1])
        q = m[2]
        t = [s.deg(r), s.deg(r + 2), s.deg(r + 4)]
        if 'M' in q:
            t[1] = t[0] + 4
        if 'm' in q:
            t[1] = t[0] + 3
        if 's' in q:
            t[1] = t[0] + 5
        if '7' in q:
            t.append(s.deg(r + 6))
        return t, s.deg(int(m[3])) if m[3] else t[0]

    def part(s, chords, lead=None, alt=None, comp=None, bass=None, drums=None, fill=None, third=None):
        """lead/alt = (instrument, melody[, semitone shift]); comp = (style, instrument); bass = (style, instrument); drums = bar pattern(s)"""
        bars = []
        for tk in chords.split():
            c = [s.chord(q) for q in tk.split('+')]
            bars.append([(a, b, s.bar // len(c)) for a, b in c])
        n = len(bars) * s.bar
        T0 = s.len

        def add(tr, ins, notes, pct=90):
            t = T0
            tot = sum(d for _, d in notes)
            if tot > n:
                notes = notes[:]
                assert False, (s.name, 'too long', tr, tot, n)
            s.ev[tr].append((T0, 'i', INAME[ins], pct))
            for p, d in notes:
                if p is not None:
                    s.ev[tr].append((t, 'n', p, d))
                t += d

        if lead:
            L = s.mel(lead[1], lead[2] if len(lead) > 2 else 0)
            add(0, lead[0], L, 92)
        if alt:
            add(1, alt[0], s.mel(alt[1], alt[2] if len(alt) > 2 else 0), 92)
        if third and lead:  # diatonic harmony a third (or sixth) under the lead
            base = s.mel(lead[1], lead[2] if len(lead) > 2 else 0)
            sc = [s.key + o * 12 + x for o in range(-3, 5) for x in s.mode]
            H = []
            t = 0
            flat = [c for b in bars for c in b]
            pos = 0
            idx = []
            for c in flat:
                idx += [c] * c[2]
            for p, d in base:
                if p is None:
                    H.append((None, d))
                    t += d
                    continue
                ct = [x + o * 12 for x in idx[min(t, len(idx) - 1)][0] for o in range(-3, 4)]
                cand = [x for x in ct if p - 10 <= x <= p - 3] or [x for x in sc if p - 5 <= x <= p - 3] or [p - 5]
                H.append((max(cand), d))
                t += d
            add(1, third, H, 88)
        if comp:
            st, ins = comp[:2]
            up = comp[2] if len(comp) > 2 else 0
            a = []
            b = []
            for br in bars:
                for c, _, ln in br:
                    c = sorted(x + up for x in c)
                    lo = [x - 12 if x > s.key + 9 + up else x for x in c]
                    lo.sort()
                    c = lo
                    if st == 'pad':
                        a.append((c[0], ln))
                        b.append((c[-1] if len(c) > 2 else c[1], ln))
                    elif st == 'pad3':
                        a.append((c[1], ln))
                        b.append((c[2], ln))
                    elif st == 'arp8':
                        a += [([c[0], c[1], c[2], c[0] + 12, c[2], c[1], c[2], c[1]][i % 8], 2) for i in range(ln // 2)]
                        b.append((None, ln))
                    elif st == 'arp16':
                        a += [([c[0], c[1], c[2], c[1]][i % 4] + (12 if i % 8 > 5 else 0), 1) for i in range(ln)]
                        b.append((c[1] - 12, ln))
                    elif st == 'roll':
                        a += [([c[0], c[2], c[1], c[0] + 12, c[2], c[1], c[0] + 12, c[2]][i % 8], 1) for i in range(ln)]
                        b.append((None, ln))
                    elif st == 'off':
                        for _ in range(ln // 4):
                            a += [(None, 2), (c[1], 2)]
                            b += [(None, 2), (c[2], 2)]
                    elif st == 'stab':
                        pt = [(None, 2), 1, (None, 1), 2, (None, 2), 1, (None, 1), 1, (None, 1), 2, (None, 2)][:99]
                        q = ln
                        i = 0
                        while q > 0:
                            e = pt[i % len(pt)]
                            d = e if isinstance(e, int) else e[1]
                            d = min(d, q)
                            a.append((c[1] if isinstance(e, int) else None, d))
                            b.append((c[2] if isinstance(e, int) else None, d))
                            q -= d
                            i += 1
                    elif st == 'waltz':
                        a += [(None, 4), (c[1], 4), (c[1], 4)][: ln // 4]
                        b += [(None, 4), (c[2], 4), (c[2], 4)][: ln // 4]
                    elif st == 'chug':
                        a += [(c[0] - 12, 1), (c[0] - 12, 1), (c[0] - 12, 2)] * (ln // 4)
                        b += [(c[2] - 12, 1), (c[2] - 12, 1), (c[2] - 12, 2)] * (ln // 4)
                    elif st == 'gate':
                        a += [(c[1], 1), (None, 1), (c[1], 1), (c[1], 1)] * (ln // 4)
                        b += [(c[2], 1), (None, 1), (c[2], 1), (c[2], 1)] * (ln // 4)
                    elif st == 'bossa':
                        for d, on in ((3, 1), (1, 0), (2, 1), (2, 0), (3, 1), (1, 0), (2, 1), (2, 0)):
                            a.append((c[1] if on else None, d))
                            b.append((c[2] if on else None, d))
            add(2, ins, a, 86)
            add(3, ins, b, 86)
        if bass:
            st, ins = bass[:2]
            o = []
            for br in bars:
                for c, r, ln in br:
                    r = r - 24 if r - 24 >= 31 else r - 12
                    f = r + 7 if r + 7 < 55 else r - 5
                    f = r + (c[2] - c[0]) % 12 if r == c[0] % 12 + r // 12 * 12 else f
                    f = f if f - r < 9 else f - 12
                    if st == 'long':
                        o.append((r, ln))
                    elif st == 'half':
                        o += [(r, 8), (f, 8)][: max(1, ln // 8)] if ln % 8 == 0 else [(r, ln)]
                    elif st == 'oom':
                        o += [(r, 4), (None, 4), (f, 4), (None, 4)][: ln // 4]
                    elif st == 'eight':
                        o += [(r, 2)] * (ln // 2)
                    elif st == 'oct':
                        o += [(r, 2), (r + 12, 2)] * (ln // 4)
                    elif st == 'drive':
                        o += [([r, r, r + 12, r, r, f, r + 12, f][i % 8], 2) for i in range(ln // 2)]
                    elif st == 'walk':
                        w = [r, r + (c[1] - c[0]) % 12, f, r + 12 if r + 12 < 58 else f]
                        o += [(w[i % 4], 4) for i in range(ln // 4)]
                    elif st == 'funk':
                        pt = [
                            (r, 3),
                            (None, 1),
                            (r, 1),
                            (None, 1),
                            (r + 12, 2),
                            (None, 2),
                            (f, 2),
                            (r + 10, 2),
                            (r + 12, 2),
                        ]
                        o += pt if ln == 16 else [(r, ln)]
                    elif st == 'skank':
                        o += [(r, 3), (None, 3), (r, 2), (f, 4), (r, 4)] if ln == 16 else [(r, ln)]
                    elif st == 'pulse':
                        o += [(r, 1)] * ln
                    elif st == 'waltz':
                        o += [(r, 4), (None, 8)] if ln == 12 else [(r, ln)]
                    elif st == 'bossa':
                        o += [(r, 6), (f, 2), (f, 6), (r, 2)] if ln == 16 else [(r, ln)]
            add(4, ins, o, 84)
        if drums:
            ps = drums if isinstance(drums, (list, tuple)) else [drums]
            o = []
            for i in range(len(bars)):
                p = (fill if fill and i == len(bars) - 1 else ps[i % len(ps)]).replace(' ', '')
                assert len(p) == s.bar, (s.name, p, len(p))
                j = 0
                while j < len(p):
                    k = j + 1
                    while k < len(p) and p[k] == '.':
                        k += 1
                    o.append((None if p[j] == '.' else DN[p[j]], k - j))
                    j = k
            add(5, 'drums', o, 100)
        s.len += n
        return s

    def mark(s):
        s.loop = s.len
        return s

    def compile(s):
        tk = 6
        out = []
        for tr, ev in enumerate(s.ev):
            if not any(e[1] == 'n' for e in ev):
                continue
            b = bytearray([0x82, s.vol[tr]])
            t = 0
            marked = False
            ev = sorted(ev, key=lambda e: (e[0], e[1] != 'i'))

            def rest(n):
                while n > 0:
                    k = min(n, 240)
                    b.extend([0x80, k])
                    n -= k

            def goto(T):
                nonlocal t, marked
                if not marked and T >= s.loop:
                    rest((s.loop - t) * tk)
                    t = s.loop
                    b.append(0x83)
                    marked = True
                    b.extend(cur)
                rest((T - t) * tk)
                t = T

            cur = bytearray()
            pend = 0
            for i, e in enumerate(ev):
                if e[1] == 'i':
                    goto(e[0])
                    cur = bytearray([0x81, e[2], 0x85, e[3]])
                    b.extend(cur)
                    continue
                goto(e[0])
                d = e[3] * tk
                b.extend([e[2] & 127, min(d, 240)])
                t += min(d, 240) // tk
                d -= 240
            goto(s.len)
            b.append(0x84)
            out.append(bytes(b))
        return int(round(s.bpm / 60 * 24 / 59.7275 * 256)), out


SONGS = []


def song(*a):
    s = Song(*a)
    SONGS.append(s)
    return s


HUM = "5e 1'e 2'e 3'q. 2'q | 6e 1'e 5h."
TITLE_A = "5e 1'e 2'e 3'q. 2'q | 6e 1'e 5h. | 5e 1'e 2'e 3'q. 5'q | 4'e 3'e 2'h. | 3'e 4'e 5'e 6'q. 5'q | 3'e 1'e 6h. | 4'q 3'e 2'e 1'q 6q | 2'h. 0q"
TITLE_B = "6q 1'e 4'q. 3'q | 2'e 3'e 2'e 7he | 5q 7e 3'q. 2'q | 1'e 2'e 1'e 6he | 4'q 3'e 1'q. 4'q | 3'e 2'e 1'e 5he | 4e 6e 1'e 4'q. 3'q | 2'h. 0q"
s = song('title', 96, 62, 'maj')
s.part('1 4/1 1 5s', alt=('bell', HUM + " | " + HUM, 12), comp=('pad', 'choir')).mark()
s.part(
    '1 4 6 5 1 4 2 5', ('flute', TITLE_A, 0), comp=('arp8', 'guitar'), bass=('half', 'bass'), drums='k...h...k.k.h...'
)
s.part(
    '4 5 3 6 4 1 2 5',
    ('strings', TITLE_B, 0),
    alt=('bell', "0w | 0h 5'e 4'e 2'q | 0w | 0h 3'e 2'e 1'q | 0w | 0h 5'e 3'e 1'q | 0w | 0h 5e 6e 7e 2'e", 12),
    comp=('arp8', 'guitar'),
    bass=('half', 'bass'),
    drums='k..hs..hk.khs..h',
    fill='k..hs..hk.stTt.C',
)
s.part(
    '1 4 6 5 1 4 2+5 1',
    ('brass', TITLE_A.rsplit('|', 1)[0] + "| 1'h. 0q", 0),
    third='strings',
    comp=('roll', 'guitar'),
    bass=('drive', 'bass'),
    drums='k.hhs.hhk.khs.hh',
)
s = song('home', 92, 60, 'maj').mark()
HA = "3e 5e 1'q 7e 5q. | 3e 5e 6q 5h | 4e 6e 1'q 2'e 1'q. | 5q. 3e 5h | 6e 1'e 3'q 2'e 1'q. | 4'e 3'e 1'q 6h | 5e 6e 1'q 2'q 3'q | 2'h. 0q"
HB = "6q 1'q 6e 1'q. | 7q 2'q 7e 2'q. | 1'e 7e 5q 3'q 2'q | 1'h. 0q | 4'e 3'e 2'e 1'e 2'q 6q | 7e 1'e 2'q 5h | 1'h 5q 3q | 1h. 0q"
s.part('1 1 4 1 6 4 2+5 5', ('accord', HA), comp=('arp8', 'guitar'), bass=('half', 'bass'), drums='k...x.x.k...x.xx')
s.part('4 5 3 6 2 5 1 1', ('flute', HB), comp=('arp8', 'guitar'), bass=('half', 'bass'), drums='k.x.w.x.k.x.w.xx')
s.part(
    '1 1 4 1 6 4 2+5 1',
    ('accord', HA.rsplit('|', 1)[0] + "| 1'h. 0q"),
    alt=('bell', "0w | 0h 5'q 3'q | 0w | 0h 5'q 3'q | 0w | 0h 4'q 6'q | 0w | 5'h. 0q"),
    comp=('arp8', 'guitar'),
    bass=('walk', 'bass'),
    drums='k.x.w.x.k.x.w.xx',
)
s = song('road', 132, 55, 'maj').mark()
RA = "1'q 5e 1'e 2'q 3'q | 4'e 3'e 1'h. | 3'q 3'e 2'e 1'q 6q | 5h. 5e 6e | 1'q 5e 1'e 2'q 3'q | 4'e 6'e 5'h. | 5'e 4'e 3'e 2'e 7q 2'q | 1'h. 0q"
RB = "3'q. 1'e 6q 1'q | 7q. 5e 3h | 4'q. 1'e 6q 4'q | 3'e 2'e 1'e 2'e 3'h | 6'q. 5'e 3'q 1'q | 2'q. 3'e 7h | 1'q 2'q 4'q 6'q | 5'h. 5e 7e"
s.part('1 4 1 5 1 4 5 1', ('flute', RA, 12), comp=('roll', 'banjo', 12), bass=('oom', 'bass'), drums='k.x.s.x.k.x.s.xx')
s.part(
    '6 3 4 1 6 3 4 5',
    ('accord', RB, 12),
    comp=('roll', 'banjo', 12),
    bass=('oom', 'bass'),
    drums='k.h.s.hhk.h.s.h.',
    fill='k.h.s.hhk.s.tTsC',
)
s.part(
    '1 4 1 5 1 4 5 1',
    ('flute', RA, 12),
    third='accord',
    comp=('roll', 'banjo', 12),
    bass=('walk', 'bass'),
    drums='k.h.s.h.kkh.s.hh',
)
s = song('train', 160, 52, 'dor').mark()  # the night train: wheels on the offbeat, a whistle a long way off
TA = "1e 1e 3e 4e 5q 4e 3e | 4q 3e 1e 1h | 1e 1e 3e 4e 5q 7e 5e | 4h. 0q | 1'q 7e 5e 4q 3e 4e | 5q 4e 3e 1h | 2e 2e 3e 4e 5e 4e 3e 2e | 1h. 0q"
TB = "3'h 1'h | 2'h. 0q | 3'h 5'h | 4'h. 3'e 2'e | 1'h 6h | 7q 1'q 2'h | 4'q 3'q 2'q 1'q | 7h 5h"
s.part('1 1 1 4 1 1 5m 1', comp=('chug', 'guitar', 12), bass=('walk', 'bass'), drums='k.hhs.hhk.hhs.hh')
s.part(
    '1 1 1 4 1 1 5m 1',
    ('accord', TA, 12),
    alt=('flute', "0w | 0h 3'h | 0w | 0h 4'h | 0w | 0h 3'h | 0w | 0h 5q. 5e", 12),
    comp=('chug', 'guitar', 12),
    bass=('walk', 'bass'),
    drums='k.hhs.hhk.hhs.hh',
)
s.part(
    '3 7 3 4 4 57 4 57',
    ('strings', TB),
    alt=('bell', "0w | 0h 7'e 5'e 2'q | 0w | 0h 6'e 4'e 1'q | 0w | 0h 5'e 7'e 2''q | 0w | 0w"),
    comp=('chug', 'guitar', 12),
    bass=('walk', 'bass'),
    drums='k.hhs.hhkkhhs.hh',
    fill='k.hhs.hhk.stTts.',
)
s.part(
    '1 1 1 4 1 1 5m 1',
    ('accord', TA, 12),
    third='organ',
    comp=('chug', 'guitar', 12),
    bass=('walk', 'bass'),
    drums='k.hhs.hhkkhhs.hh',
)
s = song('river', 138, 55, 'maj', 12).mark()  # a slow waltz for a big boat
VA = "5q 1'q 3'q | 2'q. 1'e 6q | 5q 1'q 3'q | 5'h. | 6'q 5'q 3'q | 4'q. 3'e 1'q | 2'q 3'q 7q | 1'h."
VB = "4'q 4'q 5'q | 6'h 4'q | 3'q 3'q 4'q | 5'h 1'q | 2'q 2'q 3'q | 4'h 2'q | 1'q 7q 6q | 5h."
s.part('1 4 1 5 4 1 5 1', ('accord', VA, 12), comp=('waltz', 'guitar'), bass=('waltz', 'bass'), drums='k...x...x...')
s.part(
    '4 4 1 1 5 5 4 5',
    ('flute', VB, 12),
    comp=('waltz', 'guitar'),
    bass=('waltz', 'bass'),
    drums='k...x...x.x.',
)
s.part(
    '1 4 1 5 4 1 5 1',
    ('strings', VA, 12),
    alt=('bell', "0h. | 0q 6'q 4'q | 0h. | 0q 5'q 7'q | 0h. | 0q 5'q 3'q | 0h. | 0q 5'q 3'q"),
    comp=('waltz', 'accord'),
    bass=('waltz', 'bass'),
    drums='k...x...x...',
)
s = song('port', 108, 62, 'dor').mark()
PA = "0e 5s 6s 1'e 5e 4e 3e 1q | 0q 3e 4e 5q 3q | 0e 1's 2's 4'e 1'e 6e 5e 4q | 6q. 5e 4h | 0e 5s 6s 1'e 5e 4e 3e 1q | 0q 5e 6e 1'q 3'q | 4'q. 2'e 7q 5q | 6e 5e 4e 3e 1h"
PB = "3'q 5'e 3'e 2'e 1'e 5q | 4'q. 3'e 1'h | 3'q 5'e 3'e 2'e 1'e 6q | 1'w | 3'q 5'e 3'e 2'e 1'e 5q | 4'q 5'e 4'e 3'q 1'q | 2'q. 1'e 7q 5q | 5h. 0q"
s.part('17 17 47 47 17 17 7 4', ('brass', PA), comp=('stab', 'organ'), bass=('funk', 'pick'), drums='k.hhs.hkhk.hs.hh')
s.part(
    '3 4 3 4 3 4 57 57',
    ('square', PB),
    third='organ',
    comp=('off', 'organ'),
    bass=('oct', 'pick'),
    drums='k.h.s.hkk.h.s.ho',
)
s.part(
    '17 17 47 47 17 17 7 4',
    ('brass', PA),
    alt=('bell', "0w | 0h 5'e 3'e 1'q | 0w | 0h 6'e 4'e 1'q | 0w | 0h 5'e 6'e 1''q | 0w | 0w"),
    comp=('stab', 'organ'),
    bass=('funk', 'pick'),
    drums='k.hhs.hkhk.hs.hh',
)
s = song('reef', 96, 65, 'maj').mark()
FA = "3'e 3'e 0e 1'e 5q 6q | 1'q. 6e 4h | 3'e 3'e 0e 4'e 5'q 3'q | 2'h. 0q | 3'e 3'e 0e 1'e 5q 6q | 1'q. 2'e 4'h | 3'e 2'e 0e 1'e 7e 6e 7q | 1'h. 0q"
FB = "6'q 5'e 4'e 5'e 4'e 1'q | 5'q 4'e 3'e 4'e 3'e 7q | 4'q 3'e 2'e 3'e 1'e 6q | 7e 1'e 2'e 3'e 2'h | 6'q 5'e 4'e 5'e 4'e 1'q | 5'q 4'e 3'e 4'e 3'e 7q | 2'e 4'e 6'q 5'e 4'q. | 5'h. 0q"
s.part('1 4 1 5 1 4 5 1', ('marimba', FA), comp=('off', 'organ'), bass=('skank', 'bass'), drums='..h.k.h...h.k.hx')
s.part('4 3 4 5 4 3 2 5', ('flute', FB), comp=('off', 'organ'), bass=('skank', 'bass'), drums='..h.k.hw..h.k.wx')
s.part(
    '1 4 1 5 1 4 5 1',
    ('marimba', FA),
    third='marimba',
    comp=('off', 'organ'),
    bass=('skank', 'bass'),
    drums='x.h.k.hwx.h.k.hw',
)
s = song('forest', 84, 64, 'min', 12).mark()
WA = "1'q. 2'e 3'q | 5'h. | 6'q 5'e 4'e 3'q | 1'h. | 3'q. 4'e 5'q | 4'q 2'q 7q | 1'e 2'e 1'e 7e 5q | 1'h."
WB = "1'q 3'q 6'q | 5'q. 4'e 2'q | 3'q 5'q 7'q | 6'h. | 1''q 7'e 6'e 5'q | 4'q. 5'e 2'q | 3'q 2'e 1'e 7q | 1'h."
s.part('1 1 4 1 3 7 1+5 1', ('flute', WA), comp=('arp8', 'marimba'), bass=('long', 'bass'), drums='x...w...x.w.')
s.part(
    '6 7 3 4 6 7 1 1',
    ('flute', WB),
    alt=('bell', "0h. | 0q 5'e 4'e 2'q | 0h. | 0q 6'e 4'e 1'q | 0h. | 0q 4'e 2'e 7q | 0h. | 5'e 3'e 1'h"),
    comp=('pad', 'choir'),
    bass=('long', 'bass'),
)
s.part('1 1 4 1 3 7 1+5 1', ('strings', WA), comp=('arp8', 'marimba'), bass=('waltz', 'bass'), drums='k...w...x.w.')
s = song('mill', 100, 60, 'min').mark()
MA = "1q 1e 3e 5q. 4e | 3q 2e 1e 7,h | 6,q 1e 3e 6q. 5e | 5h 0q 5q | 1'q 1'e 7e 5q. 4e | 3q 5e 4e 3q 1q | 4q 6e 5e 4e 3e 2e 1e | 2h 5h"
MB = "5'q. 4'e 3'q 5'q | 4'q. 2'e 7h | 3'q. 2'e 1'q 3'q | 2'q. 1'e 5h | 1'q 6e 1'e 4'q. 3'e | 3'e 2'e 1'q 5h | 6q 1'q 3'q 6'q | 5'h. 0q"
s.part('1 1 6 5M 1 1 4 5M', ('brass', MA), comp=('chug', 'dist', 0), bass=('eight', 'pick'), drums='k.K.s.k.K.k.s.KK')
s.part(
    '3 7 6 1 4 1 6 5M',
    ('strings', MB),
    third='brass',
    comp=('arp8', 'synth'),
    bass=('eight', 'pick'),
    drums='k.h.s.K.k.hks.K.',
)
s.part(
    '1 1 6 5M 1 1 4 5M',
    ('brass', MA),
    third='organ',
    comp=('chug', 'dist', 0),
    bass=('drive', 'pick'),
    drums='k.K.s.k.K.k.s.KK',
)
s = song('show', 138, 58, 'maj').mark()
SA = "5e 5e 1'q 3'q 1'q | 5'q 3'e 1'e 5h | 5e 5e 7q 2'q 7q | 4'q 2'e 7e 5h | 5e 5e 7q 2'q 4'q | 6'q 5'e 4'e 2'h | 3'e 4'e 5'e 3'e 1'q 2'q | 1'h. 0q"
SB = "4'q 6q 1'q 4'q | 6'e 5'e 4'e 3'e 4'h | 3'q 5q 1'q 3'q | 5'e 4'e 3'e 2'e 3'h | #4'q 2'q 6q 2'q | #4'e 5'e 6'q 2'h | 5'q 4'e 3'e 2'e 1'e 7e 6e | 5h. 0q"
s.part('1 1 5 5 5 5 1 1', ('brass', SA, 12), comp=('off', 'accord', 12), bass=('oom', 'bass'), drums='k...s...k...s.ss')
s.part(
    '4 4 1 1 2M 2M 5 5',
    ('flute', SB, 12),
    comp=('off', 'accord', 12),
    bass=('oom', 'bass'),
    drums='k.h.s.h.k.h.s.h.',
    fill='k.s.s.ssssssC...',
)
s.part(
    '1 1 5 5 5 5 1 1',
    ('brass', SA, 12),
    third='accord',
    comp=('off', 'organ', 12),
    bass=('walk', 'bass'),
    drums='k.h.s.h.k.h.s.hh',
)
s = song('outback', 74, 62, 'min').mark()
OA = "5q. 1'e 3'h | 2's 3's 2'e 1'h. | 4'q. 3'e 2'q 7q | 1'h. 0q | 4'q 5'e 6'e 4'h | 3'e 4'e 3'e 1'e 5h | 7q. 1'e 2'q 5q | 1'h. 0q"
OB = "1'q 3'q 6'q. 5'e | 5'e 4'e 2'h. | 3'q 1'e 2'e 5h | 0h 5e 7e 1'e 2'e | 3'q. 4'e 6'q 3'q | 4'q. 5'e 2'h | 7e 2'e 5'q 4'e 2'q. | 5'h. 0q"
s.part('1 1 7 1 4 1 5 1', ('guitar', OA), comp=('pad', 'strings', -12), bass=('long', 'bass'))
s.part('6 7 1 1 6 7 5 5', ('accord', OB), comp=('arp8', 'guitar'), bass=('long', 'bass'), drums='t...x...t.t.x...')
s.part(
    '1 1 7 1 4 1 5 1',
    ('guitar', OA),
    alt=('flute', "0w | 0h 5'h | 0w | 0h 3'e 2'e 1'q | 0w | 0h 5'h | 0w | 0w"),
    comp=('pad', 'strings', -12),
    bass=('half', 'bass'),
    drums='t...x...t.t.x.x.',
)
s = song('mine', 82, 55, 'min').mark()
NA = "5e 1'e 2'e 3'e 2'q 1'q | 6h. 5q | 5e 1'e 2'e 3'e 5'q 4'q | 3'h. 0q | 4'e 3'e 1'e 6e 4'q 3'q | 2'e 1'e 7e 5e 2'h | 3'e 2'e 1'e 5e 6q 7q | 1'h. 0q"
NB = "3'q 5'q 7'q. 5'e | 4'q 2'q 7h | 1'q 3'q 6'q. 3'e | 5'h. 0q | 7'q 5'e 3'e 5'h | 4'q 5'e 4'e 2'h | 3'e 1'e 6q 1'e 2'e 3'q | 2'q. 7e 1'h"
s.part(
    '1 6 1 6 4 5 1 1', ('marimba', NA, 12), comp=('pad', 'choir', 0), bass=('half', 'bass'), drums='k.....w.k...w...'
)
s.part(
    '3 7 6 1 3 7 6 1', ('bell', NB, 12), comp=('arp8', 'marimba', 12), bass=('half', 'bass'), drums='k...K...k..w..w.'
)
s.part(
    '1 6 1 6 4 5 1 1',
    ('marimba', NA, 12),
    third='guitar',
    comp=('pad', 'strings', 0),
    bass=('eight', 'bass'),
    drums='k..w..w.k...K.w.',
)
s = song('snow', 96, 57, 'maj', 12).mark()
YA = "5'q 3'q 5'q | 2'h 7q | 1'q 6q 1'q | 5h. | 6q 1'q 4'q | 3'h 1'q | 4'q 3'q 2'q | 2'h."
YB = "6'q. 5'e 4'q | 5'h 2'q | 5'q. 4'e 3'q | 1'h. | 4'q 6'q 2'q | 7q 1'q 2'q | 1'h. | 5h."
s.part('1 5 6 3 4 1 2 5', ('bell', YA, 12), comp=('waltz', 'piano', 12), bass=('waltz', 'bass'))
s.part('4 5 3 6 2 5 1 1', ('flute', YB, 12), comp=('arp8', 'bell', 12), bass=('long', 'bass'), drums='k...x...x.x.')
s.part(
    '1 5 6 3 4 1 2+5 1',
    ('bell', YA.rsplit('|', 1)[0] + "| 1'h.", 12),
    third='strings',
    comp=('waltz', 'piano', 12),
    bass=('waltz', 'bass'),
    drums='k...x...x.x.',
)
s = song('halcyon', 118, 59, 'min').mark()
CA = (
    "1'h 0e 5e 1'e 2'e | 3'h. 2'q | 1'h 0e 3e 6e 1'e | 2'h. 1'q | 4'h 0e 1'e 4'e 5'e | 6'h. 5'q | 5'h 4'q 2'q | #7h. 0q"
)
s.part('1 1 6 6 4 4 5M 5M', None, comp=('arp16', 'synth'), bass=('pulse', 'pick'), drums='k.h.h.h.k.h.hkh.')
s.part('1 1 6 6 4 4 5M 5M', ('strings', CA), comp=('arp16', 'synth'), bass=('pulse', 'pick'), drums='k.h.s.h.k.hks.h.')
s.part(
    '1 7 6 5M 1 7 6 5M',
    (
        'square',
        "5'q. 4'e 3'q 1'q | 4'q. 3'e 2'q 7q | 3'q. 2'e 1'q 6q | 7e 2'e 5'h. | 5'q. 4'e 3'q 1'q | 4'q. 3'e 2'q 7q | 6e 1'e 3'e 6'e 3'h | 2'q #7q 5h",
    ),
    comp=('gate', 'synth'),
    bass=('eight', 'pick'),
    drums='k.h.s.h.k.hks.ho',
)
s = song('battle', 156, 52, 'min').mark()
BA = "1'q 0e 1'e 3'e 2'e 1'e 7e | 1'q 5q 3e 4e 5q | 6q 0e 6e 1'e 7e 6e 5e | 7q 2'q 4'q 2'q | 5'q 0e 5'e 4'e 3'e 2'e 1'e | 2'e 3'e 1'h. | 6e 1'e 3'e 6'e 5'q 3'q | 2'q. #7e 5h"
BB = "4'q. 3'e 1'q 4'q | 3'q. 2'e 1'h | 2'q. 1'e 7q 4'q | 3'q. 4'e 5'h | 6'q. 5'e 4'q 6'q | 5'e 4'e 3'e 1'e 5'h | #7e 2'e 4'e 5'e 7'q 5'q | 5'h. 0q"
s.part(
    '1 1 6 7 1 1 6 5M', ('square', BA, 12), comp=('chug', 'dist', 12), bass=('drive', 'pick'), drums='k.hhs.hkk.hhs.hh'
)
s.part(
    '4 1 7 3 4 1 5M 5M',
    ('brass', BB, 12),
    third='square',
    comp=('gate', 'organ', 12),
    bass=('eight', 'pick'),
    drums='k.hks.hkk.hks.ho',
    fill='k.sks.ssk.stTtsC',
)
s.part(
    '1 1 6 7 1 1 6 5M',
    ('dist', BA, 12),
    third='square',
    comp=('chug', 'dist', 12),
    bass=('drive', 'pick'),
    drums='kkh.s.hkkkh.s.hh',
)
s = song('boss', 168, 50, 'min').mark()
XA = "1's 1's 0e 1'e 0e 3'e 0e 2'e 1'e | 5q 6e 5e 3h | 1's 1's 0e 1'e 0e 5'e 0e 4'e 3'e | 2'q 3'e 2'e 7h | 6'q. 5'e 3'q 1'q | 4'q. 3'e 1'q 6q | 5e 7e 2'e 5'e 4'e 2'e 7e 5e | 1'h. 0q"
XB = "3'h 6'h | 5'q. 4'e 2'h | 1'h 5'h | 4'q. 3'e 1'h | 3'q 4'q 6'q 1''q | 7'q. 6'e 4'q 2'q | 5'q #7'q 2''q #7'q | 5'h. 0q"
s.part('1 1 1 7 6 4 5 1', ('dist', XA, 12), comp=('chug', 'dist', 12), bass=('drive', 'pick'), drums='kkhks.hkkkhks.hh')
s.part(
    '6 7 1 1 6 7 5M 5M',
    ('brass', XB, 12),
    third='strings',
    comp=('arp16', 'synth', 12),
    bass=('eight', 'pick'),
    drums='k.k.s.k.k.k.s.ss',
    fill='s.sss.ssk.ttTtsC',
)
s.part(
    '1 1 1 7 6 4 5 1',
    ('dist', XA, 12),
    third='square',
    comp=('chug', 'dist', 12),
    bass=('pulse', 'pick'),
    drums='kkhks.hkkkhks.hC',
)
s = song('rival', 148, 54, 'min').mark()
VA = "5e 1'q. 2'e 3'q. | 4'e 3'e 1'h. | 3'e 5'q. 4'e 3'q. | 2'h. 5q | 5e 1'q. 2'e 3'q. | 6'e 5'e 3'h. | 4'q 3'e 2'e 1'q 6q | 5q #7q 2'h"
VB = "6'q. 5'e 4'e 3'q. | 4'q. 3'e 2'h | 3'q. 2'e 1'e 5q. | 7h. 0q | 1'q. 2'e 3'e 6'q. | 5'q. 4'e 5'h | 5'q #7'q 5'e 4'e 2'q | 5'h. 0q"
s.part(
    '1 6 3 7 1 6 4 5M',
    ('square', VA, 12),
    comp=('arp16', 'synth', 12),
    bass=('drive', 'pick'),
    drums='k.hhs.hhk.khs.hh',
)
s.part(
    '6 7 1 5 6 7 5M 5M',
    ('brass', VB, 12),
    third='strings',
    comp=('gate', 'organ', 12),
    bass=('oct', 'pick'),
    drums='k.hks.h.k.hks.ho',
)
s.part(
    '1 6 3 7 1 6 4 5M',
    ('dist', VA, 12),
    third='square',
    comp=('arp16', 'synth', 12),
    bass=('drive', 'pick'),
    drums='kkhhs.hhk.khs.hC',
)
s = song('victory', 132, 60, 'maj')
s.part('5', ('brass', "5s 5s 5s 0s 5q 7q 2'q"), third='brass', drums='s.s.s...s...s.ss').mark()
s.part(
    '1 4 5 1 1 4 2+5 1',
    (
        'brass',
        "1'q 3'e 5'e 3'q 1'q | 6q 1'e 4'e 1'q 6q | 7q 2'e 5'e 4'e 3'e 2'q | 1'h. 0q | 1'q 3'e 5'e 3'q 1'q | 6q 1'e 4'e 6'h | 4'q 2'q 7q 2'q | 1'h. 0q",
    ),
    third='accord',
    comp=('off', 'organ'),
    bass=('walk', 'bass'),
    drums='k.h.s.h.kkh.s.hh',
)
s = song('sad', 64, 57, 'min').mark()
DA = "5'q. 3'e 1'h | 6'q. 5'e 3'h | 5'q 3'e 2'e 3'q 7q | 2'h. 0q | 4'q. 3'e 1'h | 3'q. 2'e 5h | 7q 1'q 2'h | 1'h. 0q"
s.part('1 6 3 7 4 1 5 1', ('piano', DA), comp=('arp8', 'guitar'), bass=('long', 'bass'))
s.part(
    '1 6 3 7 4 1 5 1',
    ('strings', DA),
    alt=('bell', "0h 1''e 7'e 5'q | 0w | 0h 7'e 5'e 3'q | 0w | 0h 6'e 5'e 4'q | 0w | 0h 5'q 4'q | 3'h. 0q"),
    comp=('arp8', 'guitar'),
    bass=('long', 'bass'),
)
s = song('hum', 66, 62, 'maj').mark()
GA = "5q 1'q 2'h | 3'h. 2'q | 6q 1'q 5h | 5h. 0q | 5q 1'q 2'h | 3'q 5'h. | 4'q 3'q 2'q 1'q | 2'h. 0q"
s.part('1 5 4 1 6 3 4 5', ('choir', GA), comp=('pad', 'strings'), bass=('long', 'bass'))
s.part(
    '1 5 4 1 6 3 4 5+1',
    ('bell', GA, 12),
    alt=('choir', "3h 5h | 5w | 4h 6h | 5w | 3h 6h | 5w | 6h 4h | 5h 3h"),
    comp=('arp8', 'guitar'),
    bass=('long', 'bass'),
)
s = song('final', 158, 50, 'min').mark()
ZA = TITLE_A.rsplit('|', 1)[0] + "| #7h 2'h"
ZB = "3'q. 2'e 1'q 3'q | 4'q. 3'e 2'h | 5'q. 4'e 3'q 1'q | 7'h 5'h | 6'e 5'e 4'e 1'e 4'q 6'q | 5'e 4'e 3'e 1'e 5h | #7q 2'q 4'q 5'q | #7'h 5'h"
s.part(
    '1 1 1 1',
    None,
    alt=('choir', "5h 1'h | 2'h 3'h | 6h 1'h | 5w", 12),
    comp=('chug', 'dist', 12),
    bass=('pulse', 'pick'),
    drums='k...k...k.k.s.ss',
)
s.part(
    '1 6 3 7 1 6 4 5M',
    ('brass', ZA, 12),
    third='strings',
    comp=('arp16', 'synth', 12),
    bass=('drive', 'pick'),
    drums='k.hks.hkk.hks.hh',
)
s.part(
    '6 7 1 3 4 1 5M 5M',
    ('dist', ZB, 12),
    third='square',
    comp=('gate', 'organ', 12),
    bass=('eight', 'pick'),
    drums='k.hks.hkk.hks.ho',
    fill='k.sks.sskkttTTsC',
)
s.part(
    '1 6 3 7 1 6 4 5M',
    ('strings', ZA, 24),
    third='choir',
    comp=('chug', 'dist', 12),
    bass=('pulse', 'pick'),
    drums='kkhhs.hkkkhhs.hC',
)
s = song('credits', 104, 62, 'maj')
s.part('1 4/1 1 5s', alt=('choir', HUM + ' | ' + HUM), comp=('pad', 'strings'))
s.part(
    '1 4 6 5 1 4 2 5', ('flute', TITLE_A), comp=('arp8', 'guitar'), bass=('half', 'bass'), drums='k...h...k.k.h...'
).mark()
s.part('1 1 4 1 6 4 2+5 5', ('accord', HA), comp=('roll', 'guitar'), bass=('half', 'bass'), drums='k.x.s.x.k.x.s.xx')
s.part(
    '4 5 3 6 4 1 2 5',
    ('strings', TITLE_B),
    third='choir',
    comp=('roll', 'guitar'),
    bass=('drive', 'bass'),
    drums='k.h.s.h.k.hks.h.',
    fill='k.h.s.s.k.stTtsC',
)
s.part(
    '1 4 1 5 1 4 5 1',
    ('brass', RA, 0),
    third='accord',
    comp=('roll', 'banjo'),
    bass=('walk', 'bass'),
    drums='k.h.s.hhk.h.s.hh',
)
s.part(
    '1 4 6 5 1 4 2+5 1',
    ('brass', TITLE_A.rsplit('|', 1)[0] + "| 1'h. 0q"),
    third='strings',
    comp=('roll', 'guitar'),
    bass=('drive', 'bass'),
    drums='k.hhs.hhk.khs.hh',
)
s = song('shop', 116, 65, 'maj').mark()
EA = "5q. 3e 0e 5e 6e 1'e | 6h. 0q | 4q. 2e 0e 4e 5e 6e | 5h. 0q | 5q. 3e 0e 5e 6e 1'e | 3'q 2'e 1'e 6h | 4'e 3'e 2'e 1'e 7e 6e 4q | 5h. 0q"
s.part(
    '17 67 27 57 17 67 27 57',
    ('marimba', EA),
    comp=('bossa', 'guitar'),
    bass=('bossa', 'bass'),
    drums='x.w.x.w.x.xwx.w.',
)
s.part(
    '47 37 27 1 47 37 27 5',
    (
        'flute',
        "1'q. 6e 4q 6q | 7q. 5e 3h | 4e 6e 1'e 2'e 4'q 2'q | 3'h. 0q | 1'q. 6e 4q 6q | 7q. 1'e 2'h | 4'e 2'e 6e 1'e 7q 6q | 5h. 0q",
    ),
    comp=('bossa', 'guitar'),
    bass=('bossa', 'bass'),
    drums='x.w.x.w.x.xwx.w.',
)
s = song('flock', 104, 57, 'min').mark()
KA = "1e 0e 3e 0e 5e #4e 5e 0e | 6e 5e #4e 5e 3q 0q | 7,e 0e 2e 0e 5e 4e 2e 0e | 4e 3e 2e 1e 5,q 0q | 7,e 0e 2e 0e 4e 3e 4e 0e | 6e 5e 4e 2e 7,q 0q | 1e 3e 5e 1'e 7e 5e #4e 5e | 1q 0q 1q 0q"
s.part(
    '1 1 5M 5M 5M 5M 1 1', ('square', KA, 0), comp=('off', 'pick', 12), bass=('oom', 'bass'), drums='k..ws...k..ws.w.'
)
s.part(
    '4 4 1 1 5M 5M 1 1',
    (
        'brass',
        "4q. 6e 1'q 6q | 4'e 3'e 1'e 6e 4h | 5q. 3e 1q 3q | 5e 1'e 3'e 1'e 5h | #7,e 2e 5e 4e 2q 7q | 2'e 1'e #7e 6e 5h | 1'e 7e 6e 5e #4e 5e 3e 2e | 1q 0q 1'q 0q",
    ),
    comp=('off', 'organ', 12),
    bass=('walk', 'bass'),
    drums='k.x.s.x.k.xws.x.',
)
s = song('hope', 122, 55, 'maj').mark()
UA = "1'q. 1'e 2'q 3'q | 2'q. 7e 5h | 1'q. 1'e 2'q 3'q | 5'h 3'h | 4'q. 4'e 3'q 1'q | 2'q. 3'e 2'q 7q | 1'h. 5e 6e | 1'h. 0q"
s.part(
    '4 5 6 6 4 5 1 1', ('piano', UA, 12), comp=('pad', 'strings', 12), bass=('half', 'bass'), drums='k...h...k...h...'
)
s.part(
    '4 5 6 3 4 5 1 1',
    ('strings', UA, 12),
    third='brass',
    comp=('arp16', 'guitar', 12),
    bass=('drive', 'bass'),
    drums='k.h.s.h.k.hks.h.',
)
s.part(
    '2 6 4 5 2 6 4 5s',
    (
        'flute',
        "4'q 2'e 4'e 6'q 4'q | 3'q. 1'e 6h | 6q 1'e 4'e 6'q 5'q | 2'h. 0q | 4'q 2'e 4'e 6'q 4'q | 3'e 4'e 5'e 1''e 6'h | 6'q 5'q 4'q 1'q | 5'w",
        12,
    ),
    comp=('arp16', 'guitar', 12),
    bass=('eight', 'bass'),
    drums='k.h.s.h.k.hks.ho',
)
s = song('deep', 70, 58, 'lyd').mark()
QA = "5'h 3'q 1'q | 4'h. 2'q | 3'h 7q 5q | 6h. 0q | 1'q 3'q 6'h | 5'q. 3'e 1'h | 2'q 3'q 5'h | 2'h. 0q"
s.part('1 2 1 2 6 3 2 5', ('flute', QA), comp=('pad', 'choir'), bass=('long', 'bass'))
s.part('1 2 1 2 6 3 2 5', ('bell', QA), comp=('arp8', 'marimba'), bass=('long', 'bass'), drums='........x.......')


def build():
    """-> samples [(int8, loop, inc60)], instruments, songs [(name, tempo, [bytes])], sfx names, sfx base"""
    base = len(SMP)
    S = SMP + [SFX[k] for k in SFXN]
    return S, INS, [(s.name, *s.compile()) for s in SONGS], SFXN, base


if __name__ == '__main__':
    S, I_, G, N, b = build()
    print(
        len(S),
        'samples',
        sum(len(x[0]) for x in S) // 1024,
        'KB;',
        len(I_),
        'instruments;',
        len(G),
        'songs',
        sum(len(t) for g in G for t in g[2]) // 1024,
        'KB;',
        len(N),
        'sfx',
    )
    for s in SONGS:
        print('%-9s %3d bars  %5.1f s loop' % (s.name, s.len // s.bar, (s.len - s.loop) / 4 * 60 / s.bpm), end=' | ')
