"""Story + map compiler.  maps/*.txt and story/*.txt -> bytecode, text, entity tables, painted tile maps.
Everything is cross-checked: unknown names, unreachable people, blocked doors and over-long text are reported as errors.
"""

import re, os, glob, hashlib, pickle, random, numpy as np
import font, people, models, scenes, music, tiles, objs, game

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ERR = []
WARN = []
ALTS = []


def err(*a):
    ERR.append(' '.join(str(x) for x in a))


def warn(*a):
    WARN.append(' '.join(str(x) for x in a))


DIRS = {'down': 0, 'up': 1, 'right': 2, 'left': 3}
DX = [0, 0, 1, -1]
DY = [1, -1, 0, 0]
MOVE = {'still': 0, 'look': 1, 'wander': 2, 'fixed': 4}
MODEL = {r[0].lower(): i for i, r in enumerate(models.ROWS)}
SLOT = {'head': 0, 'h': 0, 'r': 1, 'l': 2, 'legs': 3, 'g': 3}
SONGID = {s.name: i for i, s in enumerate(music.SONGS)}
SONGID['off'] = 255
SONGID['map'] = 254
SFXID = {n: i for i, n in enumerate(music.SFXN)}
BACKID = {b[0]: i for i, b in enumerate(scenes.BACKS)}
PICNAMES = [p[0] for p in scenes.PICS]
EMO = {n: i for i, n in enumerate(('heart', 'dots', 'huh', 'cross', 'note', 'sweat', 'zzz', 'alert'))}
EXPR = ['open', 'happy', 'angry', 'sad', 'shock']
WEATHER = dict(none=0, rain=1, dust=2, snow=3, mist=4, sea=5, sparks=6, ash=7, lamp=8, lights=9, wind=10)
# who can speak: key -> (shown name, 'person:key' | 'model:idx' | None, voice pitch)
CASTL = [('*', '', None, 0), ('P', '', None, 150), ('me', '', None, 118)]
CID = {}


def cast_add(key, name, src, pitch):
    CID[key] = len(CASTL)
    CASTL.append((key, name, src, pitch))
    return CID[key]


for i, k in enumerate(('*', 'P', 'me')):
    CID[k] = i
for k in ('tully_a', 'tully_b'):
    cast_add(k, people.NAMES[k], 'p:' + k, people.PITCH[k])
for k in ('cassius', 'ruffian', 'digby'):
    cast_add(k, k.upper(), 'm:%d' % MODEL[k], 150)
for k in people.CAST:
    if k not in CID:
        cast_add(k, people.NAMES[k], 'p:' + k, people.PITCH[k])
for k, i in MODEL.items():
    if k not in CID:
        cast_add(k, k.upper(), 'm:%d' % i, 130 + (i * 37) % 70)
COBS = dict(
    biscuit=('BISCUIT', 'kelpa', 170),
    marnie=('MARNIE', 'pip', 190),
    majorc=('MAJOR', 'major', 84),
    kettlec=('KETTLE', 'kettle', 140),
    beacon=('BEACON', 'flutta', 160),
    noahc=('NOAH', 'noah', 60),
    stripec=('STRIPE', 'stripe', 104),
    gulpc=('GULP', 'gulp', 96),
    encorec=('ENCORE', 'encore', 176),
    bolt=('SPROCKET', 'tinnie', 180),
    blank=('???', 'stillform', 70),
)
for k, (n, m, p) in COBS.items():
    cast_add(k, n, 'm:%d' % MODEL[m], p)


def alias(key, name):
    k = key + '/' + name
    if k not in CID:
        _, _, src, p = CASTL[CID[key]]
        cast_add(k, name, src, p)
    return CID[k]


# sprites: people walkers, robot walkers, props, pickups
SPR = []
SPRID = {}


def sprite(key):
    if key not in SPRID:
        SPRID[key] = len(SPR)
        SPR.append(key)
    return SPRID[key]


def spr_of(key):
    if key in COBS:
        return sprite('m:%d' % MODEL[COBS[key][1]])
    if key in MODEL:
        return sprite('m:%d' % MODEL[key])
    if key in people.CAST:
        return sprite('p:' + key)
    return None


sprite('p:tully_a')
sprite('p:tully_b')
for i in range(len(models.ROWS)):
    sprite('m:%d' % i)
# ---------------- symbols ----------------
STEPS = []
STEPID = {}
FLAGS = {}
TEAMS = []
TEAMID = {}
SHOPS = []
SHOPID = {}
KEYS = []
KEYID = {}
SCRIPTS = {}
CHAPTERS = [''] * 32  # 1-14 the story, 15 the epilogue, 16... the mates' own stories
SUBS = []
TRAVEL = []
CREDITS = []
ABSENT = []
JOBS = []
RINGS = []  # the Show Circuit: one show in each town
RINGID = {}
OPALS = []
OPALID = {}
FLASHES = []
CONDS = [(0, 255, 0, 0)]
MAPS = []
MAPID = {}
ROUTE = []


def flag(n):
    if n not in FLAGS:
        FLAGS[n] = len(FLAGS) + 1
    return FLAGS[n]


def step(n, ctx):
    if n not in STEPID:
        err(ctx, 'unknown step', n)
        return 0
    return STEPID[n]


def item_flag(m, mark):
    """the flag that says this thing has been picked up: the same one as in the last release, wherever its line has gone since"""
    n = sum(e['type'] == 'ITEM' and e['mark'] == mark for e in m['ents'])  # items before it with the same letter
    old = [f for f in released().get('flags', []) if re.fullmatch(re.escape('%s_%s_' % (m['name'], mark)) + r'\d+', f)]
    return old[n] if n < len(old) else '%s_%s_%d' % (m['name'], mark, n)


def cond(toks, ctx):
    lo, hi, on, off = 0, 255, 0, 0
    for t in toks:
        if t[0] == '+':
            on = flag(t[1:])
        elif t[0] == '-':
            off = flag(t[1:])
        elif t[0] == '=':
            lo = hi = step(t[1:], ctx)
        elif '..' in t:
            a, b = t.split('..')
            lo = step(a, ctx) if a else 0
            hi = step(b, ctx) - 1 if b else 255
        else:
            err(ctx, 'bad condition', t)
    if lo > hi:
        err(ctx, 'condition can never be true', ' '.join(toks))
    c = (lo, hi, on, off)
    if c not in CONDS:
        CONDS.append(c)
    return CONDS.index(c)


def part(t, ctx):
    try:
        m, s = t.lower().split('.')
        return MODEL[m] * 4 + SLOT[s]
    except Exception:
        err(ctx, 'unknown part', t)
        return 0


# ---------------- text ----------------
TEXT = bytearray(b'\0')
TIDX = {b'': 0}
COLC = dict(g=8, r=9, n=10, c=5)
WORDS = [0]


def clean(s, ctx=''):
    for a, b in (
        ('\u2019', "'"),
        ('\u2018', "'"),
        ('\u201c', '"'),
        ('\u201d', '"'),
        ('\u2014', ' - '),
        ('\u2013', '-'),
        ('\u2026', '...'),
    ):
        s = s.replace(a, b)
    s = re.sub(r'\{([a-z]):([^}]*)\}', lambda m: chr(0x10 + COLC.get(m[1], 1)) + m[2] + '\x11', s)
    if any(ord(c) > 126 for c in s):
        err(ctx, 'non-ascii text', repr(s))
    return s.replace('{P}', '\x01P').replace('{C}', '\x01C').replace('{opal}', '\x06').replace('{star}', '\x0c')


def w_of(s):
    n = 0
    i = 0
    while i < len(s):
        if s[i] == '\x01' and s[i + 1 : i + 2] in ('P', 'C'):
            n += 50
            i += 2
            continue
        n += font.width(s[i]) if not 0x10 <= ord(s[i]) < 0x20 else 0
        i += 1
    return n


def wrap(s, w=221, lines=3):
    pages = []
    for pg in s.split('|'):
        cur = ''
        out = []
        for word in pg.split():
            if w_of(word) > w:
                err('word too wide:', word)
            t = (cur + ' ' + word).strip()
            if w_of(t) > w:
                out.append(cur)
                cur = word
            else:
                cur = t
        out.append(cur)
        for i in range(0, len(out), lines):
            pages.append('\n'.join(out[i : i + lines]))
    return '\x1e'.join(pages)


def enc(s):
    return s.replace('\x01P', '\x1c').replace('\x01C', '\x1d').encode('ascii')


def text(s, ctx='', do_wrap=True):
    WORDS[0] += len(s.split())
    s = clean(s, ctx)
    b = enc(wrap(s) if do_wrap else s)
    if b not in TIDX:
        TIDX[b] = len(TEXT)
        TEXT.extend(b + b'\0')
    return TIDX[b]


# ---------------- bytecode ----------------
OPS = 'END SAY ASK JMP JN STEP FLAG UNFLAG GIVE BATTLE WARP HIDE SHOW WALK FACE LOOK EMOTE HOP MUSIC SFX SHAKE FADE WAIT PIC SHOP REST WORKSHOP PARTNER CHAPTER CALL PAN MEMORY CREDITS SAVE TRAVEL FOLLOW PAY NAME SETLOOK AWAY TUNE WEATHER TITLE RING GO'.split()
OP = {n: i for i, n in enumerate(OPS)}
CODE = bytearray([0])
FIX = []
SADDR = {}
INLINE = {}


def b16(n):
    return [n & 255, n >> 8 & 255]


def b24(n):
    return [n & 255, n >> 8 & 255, n >> 16 & 255]


CALLER = {}  # script -> {person: 'person/Name' of the one on the map who starts it, or None if there are several}


class Comp:
    def __init__(s, name, lines, mp):
        s.name, s.lines, s.map = name, lines, mp
        s.labels = {}
        s.fix = []
        s.stack = []
        s.before = ''
        s.ctx = name
        s.names = {k: n for k, n in CALLER.get(name, {}).items() if n}  # whoever you're talking to goes by the name on the map

    def o(s, *b):
        if any(not -128 <= int(x) <= 255 for x in b):
            err(s.ctx, 'number does not fit in a byte:', b)
        CODE.extend(int(x) & 255 for x in b)

    def ent(s, t, own=False):
        if t == 'me':
            return 255
        if s.map is not None and s.map not in MAPID:
            err(s.ctx, 'no map', s.map)
            return 0
        # P is your partner - but in show and hide it's whoever stands on a P in this map, if anybody does
        if t == 'P' and not (own and s.map and any(e['mark'] == 'P' for e in MAPS[MAPID[s.map]]['ents'])):
            return 254
        if s.map is None:
            err(s.ctx, 'needs @map for', t)
            return 0
        m = MAPS[MAPID[s.map]]
        n = 1
        if '#' in t:
            t, n = t.split('#')
            n = int(n)
        hits = [i for i, e in enumerate(m['ents']) if (e['mark'] == t or e.get('who') == t) and e['type'] in ('NPC', 'ITEM', 'STRAY')]
        if len(hits) < n:
            err(s.ctx, 'no such actor', t, 'on', s.map)
            return 0
        return hits[n - 1]

    def place(s, t):
        """a person, or any other marker on this map, as two bytes"""
        m = MAPS[MAPID[s.map]] if s.map in MAPID else None
        if m and t in m['box'] and not any(e['mark'] == t and e['type'] == 'NPC' for e in m['ents']):
            b = m['box'][t]
            return b[0] + (b[2] - 1) // 2, b[1] + (b[3] - 1) // 2
        return 253, s.ent(t, True)

    def cond1(s, c):
        t = c.split()
        k = t[0]
        if k.isdigit():
            return 4, int(k)
        if k == 'flag':
            return 0, flag(t[1])
        if k == '!flag':
            return 7, flag(t[1])
        if k == 'step':
            return {'<': 1, '>=': 2, '=': 3}[t[1]], step(t[2], s.ctx)
        if k in ('starter', '!starter'):
            return 5, ('cassius', 'ruffian', 'digby').index(t[1]) + (3 if k[0] == '!' else 0)
        if k == 'won':
            return 6, 0
        if k == 'money':
            return 8, int(t[1]) // 10
        if k == 'look':
            return 9, int(t[1])
        if k == 'own':
            return 10, part(t[1], s.ctx)
        if k == 'opal':
            return 11, OPALID.get(t[1], 0)
        if k == 'memory':
            return 12, int(t[1])
        if k == 'scrap':
            return 13, int(t[1])
        if k == 'chance':
            return 14, int(t[1])
        if k == 'parts':
            return 15, int(t[1])
        if k == 'wins':
            return 16, int(t[1])
        if k in ('key', '!key'):
            if t[1] not in KEYID:
                err(s.ctx, 'unknown key item', t[1])
            return (0 if k == 'key' else 7), flag('key_' + t[1])
        if k == 'away':
            return 17, 0
        if k == 'ribbons':  # won in the ring that the script is standing in
            return 18, int(t[1])
        if k == 'allribbons':
            return 19, int(t[1])
        err(s.ctx, 'bad test', c)
        return 0, 0

    def test(s, c):
        for q in c.split(' and '):
            k, a = s.cond1(q.strip())
            s.o(OP['JN'], k, *b16(a))
            s.stack[-1]['f'].append(len(CODE))
            s.o(0, 0, 0)

    def patch(s, at, v):
        CODE[at : at + 3] = bytes(b24(v))

    def run(s):
        SADDR[s.name] = len(CODE)
        for ln, raw in s.lines:
            s.ctx = '%s:%s' % (s.name, ln)
            t = raw.strip()
            if t and not t.startswith('//'):
                s.stmt(t)
        if s.stack:
            err(s.ctx, 'missing end')
        s.o(OP['END'])
        for at, l in s.fix:
            if l not in s.labels:
                err(s.name, 'no label', l)
            else:
                s.patch(at, s.labels[l])

    def stmt(s, t):
        m = re.match(r"^(\*|[A-Za-z_][\w]*(?:/[^:]{1,22}?)?)(?: (open|happy|angry|sad|shock))?: (.*)$", t)
        if m and (m[1] in CID or '/' in m[1]):
            k = m[1]
            if '/' in k:
                b, n = k.split('/', 1)
                k = b
                c = alias(b, n) if b in CID else 0
            else:
                c = alias(*s.names[k].split('/', 1)) if k in s.names else CID[k]
            # more than 256 people talk in this game
            s.o(OP['SAY'], c & 255, EXPR.index(m[2] or 'open') | c >> 8 << 4, *b24(text(m[3], s.ctx)))
            return
        if t.startswith(':'):
            s.labels[t[1:].strip()] = len(CODE)
            return
        a = t.split()
        k = a[0]
        a = a[1:]
        rest = t[len(k) :].strip()
        if k == 'warp' and s.before == 'light':
            err(s.ctx, 'put light after warp: every map starts with its own light')
        s.before = k
        if k == 'ask':
            o = [x.strip() for x in rest.split('|')]
            if not 2 <= len(o) <= 5:
                err(s.ctx, 'ask needs 2-5 options')
            for x in o:
                if w_of(clean(x)) > 190:
                    err(s.ctx, 'option too wide', x)
            s.o(OP['ASK'], len(o))
            [s.o(*b24(text(x, s.ctx, False))) for x in o]
        elif k == 'if':
            s.stack.append(dict(f=[], e=[], map=s.map))
            s.test(rest)
        elif k in ('elif', 'else', 'end'):
            if not s.stack:
                err(s.ctx, k, 'without if')
                return
            S = s.stack[-1]
            s.map = S['map']
            if k != 'end':
                s.o(OP['JMP'])
                S['e'].append(len(CODE))
                s.o(0, 0, 0)
            for at in S['f']:
                s.patch(at, len(CODE))
            S['f'] = []
            if k == 'elif':
                s.test(rest)
            if k == 'end':
                [s.patch(at, len(CODE)) for at in S['e']]
                s.stack.pop()
        elif k == 'goto':
            s.o(OP['JMP'])
            s.fix.append((len(CODE), a[0]))
            s.o(0, 0, 0)
        elif k == 'stop':
            s.o(OP['END'])
        elif k == 'step':
            s.o(OP['STEP'], step(a[0], s.ctx))
        elif k in ('flag', 'unflag'):
            s.o(OP[k.upper()], *b16(flag(a[0])))
        elif k == 'give':
            g = ('part', 'money', 'scrap', 'opal', 'key', 'exp').index(a[0])
            n = int(a[2]) if len(a) > 2 else 1
            v = (
                part(a[1], s.ctx)
                if g == 0
                else OPALID.get(a[1]) if g == 3 else KEYID.get(a[1]) if g == 4 else int(a[1])
            )
            if v is None:
                err(s.ctx, 'unknown', a)
                v = 0
            if g == 4 and n == 1:
                n = 1
            s.o(OP['GIVE'], g, *b16(v), n)
        elif k == 'ring':  # ring ID (walk in) | ring rank 0-2 | ring award
            if a[0] == 'rank':
                s.o(OP['RING'], 1, int(a[1]))
            elif a[0] == 'award':
                s.o(OP['RING'], 2, 0)
            elif a[0] in RINGID:
                RINGS[RINGID[a[0]]]['used'] = True
                s.o(OP['RING'], 0, RINGID[a[0]])
            else:
                err(s.ctx, 'unknown ring', a[0])
        elif k == 'battle' and a[0] == 'ring':
            s.o(OP['BATTLE'], 255, 255, 1 if 'may' in a[1:] else 0)
        elif k == 'battle':
            if a[0] not in TEAMID:
                err(s.ctx, 'unknown team', a[0])
                return
            TEAMS[TEAMID[a[0]]]['used'] = True
            s.o(OP['BATTLE'], *b16(TEAMID[a[0]]), 1 if 'may' in a[1:] else 0)
        elif k == 'warp':
            dark = a[-1] == 'dark'  # until the next 'fade in'
            a = a[: len(a) - dark]
            p = where(a[0], s.ctx)
            d = DIRS[a[1]] if len(a) > 1 else p[3]
            s.o(OP['WARP'], p[0], p[1], p[2], d | (4 if dark else 0))
            s.map = MAPS[p[0]]['name']
        elif k == 'hop':
            s.o(OP['HOP'], s.ent(a[0]))
        elif k in ('hide', 'show'):  # on foot, from or to a place; 'now' is for ghosts, and for whatever drops from the ceiling
            w = a[1:]
            at = {}
            while w:
                if w[0] == 'now':
                    at['from'] = (254, 0)
                    w = w[1:]
                elif w[0] in ('from', 'to')[k == 'hide' :] and len(w) > 1:
                    at[w[0]] = s.place(w[1])
                    w = w[2:]
                else:
                    err(s.ctx, 'what is this?', t)
                    break
            if k == 'hide':
                s.o(OP['HIDE'], s.ent(a[0], True), *at.get('to', at.get('from', (255, 0))))
            else:
                s.o(OP['SHOW'], s.ent(a[0], True), *at.get('from', (255, 0)), *at.get('to', (255, 0)))
                if at.get('to') == (253, 255):  # you turn to whoever comes up to you
                    s.o(OP['LOOK'], 255, s.ent(a[0], True))
        elif k == 'walk' and a[1:2] == ['to']:
            if len(a) not in (3, 4) or a[3:] not in ([], ['&']):
                err(s.ctx, 'walk WHO to WHERE [&]')
                return
            s.o(OP['GO'], s.ent(a[0]), *s.place(a[2]), 1 if a[3:] else 0)
            if a[2] == 'me' and not a[3:]:
                s.o(OP['LOOK'], 255, s.ent(a[0]))
        elif k == 'walk':
            bg = a[-1] == '&'
            a = a[:-1] if bg else a
            mv = []
            for x in a[1:]:
                m = re.fullmatch(r'([RNF]?)([udlr])(\d*)', x)
                if not m:
                    err(s.ctx, 'bad walk', x)
                    continue
                kd = {'': 0, 'R': 1, 'F': 2, 'N': 3}[m[1]]
                mv += ['durl'.index(m[2]) | kd << 2] * int(m[3] or 1)
            e = s.ent(a[0])
            while mv:
                q, mv = mv[:20], mv[20:]
                s.o(OP['WALK'], e, len(q), 1 if bg else 0, *q)
        elif k == 'face':
            s.o(OP['FACE'], s.ent(a[0]), DIRS[a[1]])
        elif k == 'look':
            s.o(OP['LOOK'], s.ent(a[0]), s.ent(a[1]))
        elif k == 'emote':
            s.o(OP['EMOTE'], s.ent(a[0]), EMO[a[1]])
        elif k == 'music':
            if a[0] not in SONGID:
                err(s.ctx, 'unknown song', a[0])
                return
            s.o(OP['MUSIC'], SONGID[a[0]])
        elif k == 'sfx':
            if a[0].upper() not in SFXID:
                err(s.ctx, 'unknown sfx', a[0])
                return
            s.o(OP['SFX'], SFXID[a[0].upper()])
        elif k in ('shake', 'wait'):
            s.o(OP[k.upper()], int(a[0]))
        elif k == 'fade':
            s.o(OP['FADE'], ('in', 'out', 'white').index(a[0]), int(a[1]) if len(a) > 1 else 16)
        elif k == 'pic':
            if a[0] != 'off' and a[0] not in PICNAMES:
                err(s.ctx, 'unknown picture', a[0])
                return
            s.o(OP['PIC'], 255 if a[0] == 'off' else PICNAMES.index(a[0]))
        elif k == 'shop':
            if a[0] not in SHOPID:
                err(s.ctx, 'unknown shop', a[0])
                return
            s.o(OP['SHOP'], SHOPID[a[0]])
        elif k in ('rest', 'workshop', 'partner', 'credits', 'save', 'travel', 'memory', 'title', 'setlook'):
            s.o(OP[k.upper()])
        elif k == 'name':
            s.o(OP['NAME'], ('me', 'partner').index(a[0]))
        elif k in ('chapter', 'follow', 'away', 'weather'):
            s.o(OP[k.upper()], int(a[0]) if a[0].isdigit() else WEATHER[a[0]])
        elif k == 'light':
            s.o(OP['WEATHER'], 16 + ('day', 'night', 'dusk').index(a[0]))
        elif k == 'tune':
            s.o(OP['TUNE'], int(a[0]))
        elif k == 'pay':
            s.o(OP['PAY'], *b16(int(a[0])))
        elif k == 'call':
            s.o(OP['CALL'])
            FIX.append((len(CODE), a[0], s.ctx))
            s.o(0, 0, 0)
        elif k == 'pan':
            s.o(OP['PAN'], int(a[0]), int(a[1]), int(a[2]) if len(a) > 2 else 30)
        else:
            err(s.ctx, 'what is this?', t)


def inline(body, who, ctx, mapname):
    """'text || step_x: later text || +flag: text' spoken by who -> script name"""
    key = (body, who)
    if key in INLINE:
        return INLINE[key]
    name = '_i%d' % len(INLINE)
    INLINE[key] = name
    cases = []
    for c in body.split('||'):
        m = re.match(r'^\s*(?:(\w+)|([+-])(\w+)):\s+(.*)$', c)
        if m and m[1] and re.match(r'c\d+_|pg_', m[1]) and m[1] not in STEPID:
            err(ctx, 'unknown step', m[1])
            continue
        if m and (m[1] in STEPID or m[2]):
            cases.append((('step >= ' + m[1]) if m[1] else ('flag ' if m[2] == '+' else '!flag ') + m[3], m[4]))
        else:
            cases.append((None, c.strip()))
    L = []
    first = True
    for c, t in reversed(cases):
        if c:
            L.append(('if ' if first else 'elif ') + c)
        elif not first:
            L.append('else')
        L.append('%s: %s' % (who, t))
        first = False if c or not first else first
        if c is None:
            break
    if any(c for c, _ in cases):
        L.append('end')
    SCRIPTS[name] = dict(lines=[(ctx, l) for l in L], map=mapname)
    return name


# ---------------- maps ----------------
OUT = {
    't': 'gum',
    'y': 'gum2',
    'w': 'wattle',
    'b': 'banksia',
    's': 'bush',
    'j': 'fern',
    'o': 'rock',
    'g': 'boulder',
    'p': 'palm',
    'd': 'deadtree',
    'a': 'grasstree',
    'k': 'log',
    'f': 'fence',
    'n': 'fencev',
    'l': 'lamp',
    'i': 'bin',
    'e': 'bench',
    'c': 'crate',
    'q': 'barrel',
    'h': 'hay',
    'm': 'mushrooms',
    'r': 'tank',
    'u': 'ute',
    'x': 'bollard',
    'z': 'termite',
    'v': 'crystal',
}
IN = {
    'b': 'bed',
    't': 'table',
    'c': 'chair',
    'h': 'shelf',
    'f': 'fridge',
    's': 'stove',
    'o': 'sofa',
    'v': 'tv',
    'a': 'plant',
    'n': 'counter',
    'd': 'desk',
    'r': 'rack',
    'u': 'tube',
    'm': 'machine',
    'w': 'workbench',
    'y': 'display',
    'z': 'opalcase',
    'x': 'crate',
    'q': 'barrel',
    'k': 'stool',
    'g': 'arcade',
    'i': 'bin',
    'l': 'lamp',
    'e': 'bench',
    'p': 'bollard',
    'j': 'hay',
}


def TH(base, path, wall, leg=OUT, inside=0, alt=None, bg='paddock', tall='tall', **k):
    return dict(base=base, path=path, wall=wall, leg=dict(leg, **k), inside=inside, alt=alt or path, bg=bg, tall=tall)


THEME = {
    'coast': TH('grass', 'dirt', 'cliff'),
    'beach': TH(
        'sand', 'boards', 'duncliff', alt='grass', bg='beach', a='spinifex', t='palm', y='palm', b='spinifex', s='bush'
    ),
    'city': TH('paver', 'asphalt', 'cityw', alt='grass', bg='city', g='fountain', r='statue'),
    'reef': TH(
        'sand', 'boards', 'duncliff', alt='grass', bg='beach', t='palm', y='palm', b='coral1', s='bush', a='coral2'
    ),
    'undersea': TH(
        'coralf',
        'dirt',
        'reefw',
        alt='deepf',
        bg='deep',
        t='kelp',
        y='kelp',
        b='coral1',
        s='coral2',
        a='kelp',
        d='coral2',
        g='boulder',
    ),
    'forest': TH(
        'jungle',
        'dirt',
        'jcliff',
        alt='litter',
        bg='forest',
        tall='tallj',
        t='rain',
        y='treefern',
        s='fern',
        w='treefern',
        a='fern',
        b='bush',
    ),
    'mill': TH('dirt', 'asphalt', 'redcliff', alt='mud', bg='mill', t='deadtree', y='gum2', s='bush', g='silo'),
    'outback': TH(
        'earth',
        'dirt',
        'redcliff',
        alt='dry',
        bg='outback',
        tall='tallr',
        o='redrock',
        g='redboulder',
        s='spinifex',
        a='spinifex',
        y='deadtree',
        b='spinifex',
    ),
    'snow': TH(
        'snow',
        'dirt',
        'greycliff',
        alt='ice',
        bg='snow',
        t='snowpine',
        y='snowgum',
        s='rock',
        w='snowgum',
        b='bush',
        a='snowpine',
    ),
    'salt': TH(
        'salt', 'dirt', 'redcliff', alt='earth', bg='salt', tall='tallr', o='redrock', g='redboulder', s='spinifex'
    ),
    'rainy': TH('grass', 'mud', 'cliff', bg='rainpad'),
    'cave': TH('cavef', 'dirt', 'cave', inside=2, alt='boards', bg='cave', o='rock', t='stalag', s='stalag'),
    'redcave': TH(
        'redcave',
        'dirt',
        'redcave',
        inside=2,
        alt='boards',
        bg='mine',
        o='redrock',
        t='stalag',
        s='stalag',
        g='redboulder',
    ),
    'icecave': TH('snow', 'ice', 'icecave', inside=2, alt='ice', bg='icecave', t='stalag', s='stalag'),
    'heart': TH('deepf', 'glow', 'cave', inside=2, alt='glow', bg='heart', t='crystal', s='stalag'),
    'home': TH('woodf', 'carpet', 'home', IN, 1, 'kitchen', 'house'),
    'homeb': TH('boards', 'bluec', 'homeb', IN, 1, 'kitchen', 'house'),
    'wood': TH('boards', 'greenc', 'woodw', IN, 1, 'carpet', 'house'),
    'shopin': TH('tilef', 'greenc', 'shopw', IN, 1, 'kitchen', 'house'),
    'lab': TH('labf', 'bluec', 'lab', IN, 1, 'metal', 'lab'),
    'tech': TH('metal', 'bluec', 'tech', IN, 1, 'grate', 'lab'),
    'dtech': TH('dmetal', 'grate', 'dtech', IN, 1, 'glow', 'engine'),
    'rust': TH('dmetal', 'grate', 'rustw', IN, 1, 'metal', 'mill'),
    'museum': TH('marble', 'carpet', 'museumw', IN, 1, 'bluec', 'house'),
    'hallin': TH('woodf', 'purplec', 'home', IN, 1, 'carpet', 'show'),
    'train': TH(
        'woodf',
        'carpet',
        'trainw',
        IN,
        1,
        'bluec',
        'carriage',
        s='seat',
        e='seatb',
        t='dtable',
        b='bunk',
        j='trunk',
        g='mailbag',
        m='boiler',
        y='pav',
        i='coal',
        p='divider',
    ),
    'roof': TH('rush', 'roofm', 'cliff', bg='roof', v='rvent', s='skylt', h='funnelr'),
    'deck': TH('flow', 'boards', 'cliff', bg='river', c='crate', b='barrel', h='shipwheel', f='rail', n='railv', u='funnelr'),
}
TERR = {
    '%': 'sand',
    '~': 'water',
    '-': 'boards',
    '=': 'asphalt',
    '_': 'paver',
    '+': 'ice',
    '>': 'convr',
    '<': 'convl',
    '{': 'convu',
    '}': 'convd',
    '@': 'glow',
}
ATTR = {'ice': 3, 'convr': 4, 'convl': 5, 'convu': 6, 'convd': 7, 'currr': 4, 'currl': 5, 'curru': 6, 'currd': 7, 'gustl': 5}
ORDER = [
    'grass',
    'dry',
    'jungle',
    'litter',
    'mud',
    'dirt',
    'earth',
    'sand',
    'snow',
    'salt',
    'coralf',
    'cavef',
    'redcave',
    'asphalt',
    'track',
    'paver',
    'brick',
    'water',
    'deepf',
    'metal',
    'dmetal',
    'grate',
    'tilef',
    'labf',
    'kitchen',
    'marble',
    'woodf',
    'carpet',
    'bluec',
    'greenc',
    'purplec',
    'ice',
    'glow',
    'boards',
    'convr',
    'convl',
    'convu',
    'convd',
    'currr',
    'currl',
    'curru',
    'currd',
    'flow',
    'rush',
    'roofm',
    'gustl',
]


def parse_maps():
    for fn in sorted(glob.glob(os.path.join(ROOT, 'maps', '*.txt'))):
        cur = None
        mode = None
        for n, raw in enumerate(open(fn), 1):
            ln = raw.rstrip('\n')
            ctx = '%s:%d' % (os.path.basename(fn), n)
            if ln.startswith('map '):
                m = re.match(r'map (\w+) "([^"]*)"(.*)$', ln)
                o = dict(x.split('=') if '=' in x else (x, '1') for x in m[3].split())
                if o.get('theme') not in THEME:
                    err(ctx, 'bad theme', o.get('theme'))
                    o['theme'] = 'coast'
                cur = dict(
                    name=m[1],
                    title=m[2],
                    opt=o,
                    rows=[],
                    lines=[],
                    let={},
                    alts=[],
                    things=[],
                    ctx=ctx,
                    ents=[],
                    marks={},
                )
                MAPID[m[1]] = len(MAPS)
                MAPS.append(cur)
                mode = 'rows'
                continue
            if cur is None or ln.startswith('//'):
                continue
            if mode == 'rows':
                if ln.startswith('let '):
                    m = re.match(r'let (\S) = (\w+)(?: on (\w+))?$', ln)
                    cur['let'][m[1]] = (m[2], m[3])
                    continue
                if ln.strip() == '--':
                    mode = 'ents'
                    continue
                if ln or cur['rows']:
                    cur['rows'].append(ln)
            elif ln.startswith('let '):
                m = re.match(r'let (\S) = (\w+)(?: on (\w+))?$', ln)
                cur['let'][m[1]] = (m[2], m[3])
            elif ln.startswith('alt '):
                cur['alts'].append((ctx, ln.split()[1:]))
            elif ln.strip():
                cur['lines'].append((ctx, ln.strip()))


WILD = {
    'grass',
    'dry',
    'jungle',
    'litter',
    'mud',
    'dirt',
    'earth',
    'sand',
    'snow',
    'salt',
    'coralf',
    'cavef',
    'redcave',
}


def split_away(cd, k, where):
    """somebody who has gone off to help is not at home as well: cuts their usual story range in two"""
    out = [cd]
    for who, rng, maps in ABSENT:
        if k not in who or where in maps:
            continue
        lo, hi = (STEPID[x] for x in rng.split('..'))
        new = []
        for c in out:
            r = next((t for t in c if '..' in t or t[0] == '='), '..')
            rest = [t for t in c if t != r]
            a, b = (r[1:], None) if r[0] == '=' else r.split('..')
            i = STEPID[a] if a else 0
            j = i + 1 if b is None else STEPID[b] if b else len(STEPS)
            for p, q in ((i, min(j, lo)), (max(i, hi), j)):
                if p < q:
                    new.append(
                        rest + ['%s..%s' % (STEPS[p]['id'] if p else '', STEPS[q]['id'] if q < len(STEPS) else '')]
                        if (p, q) != (0, len(STEPS))
                        else rest
                    )
        out = new
    return out


def layout(m):
    """characters -> terrain, objects, collision, marker boxes"""
    T = THEME[m['opt']['theme']]
    rows = m['rows']
    while rows and not rows[-1].strip():
        rows.pop()
    if 'pad' in m['opt']:
        n = max(len(r) for r in rows)
        rows[:] = [r + r[-1] * (n - len(r)) for r in rows]  # open country: the last character carries on to the edge
    L = [len(r) for r in rows]
    W = max(set(L), key=L.count)
    for i, n in enumerate(L):
        if n != W:
            err(m['ctx'], m['name'], 'row %d is %d wide, the others are %d:' % (i + 1, n, W), rows[i])
    w = max(len(r) for r in rows)
    rows = [r.ljust(w, r[-1] if r and r[-1] in 'ty#~%.-j' and not T['inside'] else ' ') for r in rows]
    x2 = 'x2' in m['opt']
    if x2:
        out = []
        cnt = ''.join(rows)
        for r in rows:
            up = ''
            dn = ''
            for c in r:
                if c == 'f':
                    up += '\x02\x02'
                    dn += 'ff'
                elif c == 'n':
                    up += 'n\x02'
                    dn += 'n\x02'
                elif c in 'ty':
                    up += '\x03' + c
                    dn += c + '\x03'  # trees grow in pairs
                elif c.isalnum() and (c.islower() or cnt.count(c) == 1):
                    up += '\x02\x02'
                    dn += c + '\x02'
                else:
                    up += c * 2
                    dn += c * 2
            out += [up, dn]
        rows = out
        w *= 2
    h = len(rows)
    cells = np.full((h, w), None, object)
    walls = np.zeros((h, w), bool)
    void = np.zeros((h, w), bool)
    attr = np.zeros((h, w), np.uint8)
    obs = []
    dec = []
    pend = []
    m.update(w=w, h=h)
    marks = {}
    wild = set()

    def terr(c):
        if c in m['let']:
            a, on = m['let'][c]
            return a if a in tiles.TEX else None
        return (
            {
                '.': T['base'],
                ':': T['path'],
                '^': T['alt'],
                ',': T['base'],
                '*': T['base'],
                "'": T['base'],
                '!': T['base'],
            }.get(c)
            or (TERR.get(c) or '').replace('conv', 'curr' if m['opt']['theme'] == 'undersea' else 'conv')
            or None
        )

    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == '#':
                walls[y, x] = 1
                attr[y, x] = 1
                continue
            if c == ' ':
                void[y, x] = 1
                attr[y, x] = 1
                continue
            t = terr(c)
            if t:
                cells[y, x] = t
                attr[y, x] = 1 if t in ('water', 'flow', 'rush') or c == '!' else ATTR.get(t, 0)
            if c == ',':
                dec.append((x, y, T['tall']))
            elif c == '*':
                dec.append((x, y, 'flower'))
            elif c == "'":
                dec.append((x, y, 'shell' if T['base'] in ('sand', 'coralf') else 'crack'))
            if t:
                continue
            pend.append((x, y))
            on = None
            if c in 'tyd\x03' and not T['inside'] and c not in m['let']:
                wild.add((x, y))  # roads don't run under trees
            if c in m['let']:
                nm, on = m['let'][c]
            elif c.islower():
                nm = T['leg'].get(c)
            elif c.isalnum() or c in '$&?/()[]|':  # spare marker letters for very busy maps
                marks.setdefault(c, []).append((x, y))
                continue
            elif c in '\x02\x03':
                continue
            else:
                err(m['ctx'], 'odd map character', repr(c))
                continue
            if nm in objs.OBJ:
                obs.append([nm, x, y])
            else:
                err(m['ctx'], 'no object for', c, nm)
            if on:
                cells[y, x] = on
                pend.pop()
    B = 2 if x2 else 1  # on doubled maps, decide for whole 2x2 blocks
    for _ in range(3):  # ground under objects and markers follows its surroundings
        nxt = []
        new = {}
        for bx, by in dict.fromkeys((x // B, y // B) for x, y in pend):
            at = lambda a, b: cells[b * B, a * B] if 0 <= a * B < w and 0 <= b * B < h else None
            own = [
                (x, y)
                for y in range(by * B, by * B + B)
                for x in range(bx * B, bx * B + B)
                if cells[y, x] is None and not walls[y, x] and not void[y, x]
            ]
            ex, ey = bx * B + B >= w, by * B + B >= h
            near = [
                t
                for t in (
                    at(bx - 1 if bx else 1, by),
                    at(bx - 1 if ex else bx + 1, by),
                    at(bx, by - 1 if ey else by + 1),
                    at(bx, by - 1 if by else 1),
                )
                if t
            ]
            nb = near.count('boards')
            v = [t for t in near if t not in ('water', 'boards', 'flow', 'rush') and not t.startswith(('conv', 'curr'))]
            if v and any(c in wild for c in own):
                v = [a for a in v if a in WILD and a != T['path']] or [T['base']]
            if nb >= 3 or (nb == 2 and not v):
                t = 'boards'
            elif v:
                k = max(map(v.count, v))
                t = sorted((t for t in set(v) if v.count(t) == k), key=lambda t: ((t == T['base']) == (k > 1), t))[
                    0
                ]  # one road cell next door doesn't make it a road; two do
            else:
                nxt += own
                continue
            for x, y in own:
                new[x, y] = t
        for (x, y), t in new.items():
            cells[y, x] = t
        pend = nxt
    for x, y in pend:
        cells[y, x] = T['base']
    return T, cells, walls, void, attr, obs, dec, marks


def footprint(n, x, y):
    o = objs.OBJ[n]
    return [(x + i, y - j) for i in range(o['w']) for j in range(o['d'])]


def parse_ents(m):
    T, cells, walls, void, attr, obs, dec, marks = m['lay'] = layout(m)
    w, h = m['w'], m['h']
    box = {}
    crowd = {l.split()[0] for _, l in m['lines'] if l.split()[1:2] == ['npc']}
    for k, pts in marks.items():
        if k in crowd and len(pts) > 1:
            pts = pts[:1]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if (x1 - x0 + 1) * (y1 - y0 + 1) != len(pts):
            err(m['ctx'], m['name'], 'marker', k, 'is not a solid rectangle')
        if 'x2' in m['opt'] and len(pts) == 1 and (x0 <= 1 or y0 <= 1 or x0 >= w - 2 or y0 >= h - 2):
            x0 &= ~1
            y0 &= ~1
            x1 = x0 + 1
            y1 = y0 + 1
        box[k] = [x0, y0, x1 - x0 + 1, y1 - y0 + 1]
    m['box'] = box
    used = set()

    def add(mark, type, **k):
        b = box[mark]
        e = dict(
            type=type,
            x=b[0],
            y=b[1],
            w=b[2],
            h=b[3],
            spr=0,
            dir=0,
            move=0,
            cond=[],
            script=None,
            a=0,
            b=0,
            c=0,
            d=0,
            e=0,
            mark=mark,
            ctx=ctx,
        )
        e.update(k)
        m['ents'].append(e)
        return e

    for ctx, ln in m['lines']:
        ctx = ctx + ' ' + m['name']
        body = scr = None
        g = re.search(r' -> (\w+)$', ln)
        if g:
            scr = g[1]
            ln = ln[: g.start()]
            if ' : ' in ln:
                err(ctx, ln.split()[0], "has both ': words' and '-> script'; put the words in the script")
                continue
            if scr in SCRIPTS and not SCRIPTS[scr]['map']:
                SCRIPTS[scr]['map'] = m['name']
        else:
            g = re.search(r' : (.*)$', ln)
            if g:
                body = g[1]
                ln = ln[: g.start()]
        g = re.search(r'"([^"]*)"', ln)
        nick = g[1] if g else None
        ln = re.sub(r'"[^"]*"', '', ln)
        tk = ln.split()
        mark, kind = tk[0], tk[1]
        a = tk[2:]
        cd = []
        if 'if' in a:
            i = a.index('if')
            cd = a[i + 1 :]
            a = a[:i]
        peek = 'behind' in a  # meant to be half hidden
        if peek:
            a.remove('behind')
        if 'hidden' in a:
            a.remove('hidden')
            cd = cd + ['+_never']
        if mark not in box:
            err(ctx, 'marker not on map:', mark)
            continue
        used.add(mark)
        d = [x for x in a if x in DIRS]
        mv = [x for x in a if x in MOVE]
        a = [x for x in a if x not in DIRS and x not in MOVE]
        D = DIRS[d[0]] if d else 0
        x, y = box[mark][:2]

        def who_script(who):
            return scr or (inline(body, who, ctx, m['name']) if body else None)

        if kind == 'npc' and '+_never' not in cd:
            k = a[0]
            cds = split_away(cd, k, m['name'])
        elif kind == 'npc':
            k = a[0]
            cds = [cd]
        if kind == 'npc':
            if k not in CID or spr_of(k) is None:
                err(ctx, 'unknown person', k)
                continue
            who = '%s/%s' % (k, nick) if nick else k
            sc = who_script(who)
            for cd in cds:
                for px, py in (marks[mark] if len(marks[mark]) > 1 else [(x, y)]):
                    add(
                        mark,
                        'NPC',
                        spr=spr_of(k),
                        dir=D,
                        move=MOVE[mv[0]] if mv else 0,
                        cond=cd,
                        script=sc,
                        who=k,
                        whoname=who,
                    ).update(
                        x=px, y=py, behind=peek
                    )  # several cells with one letter: one of them on each
        elif kind == 'stoush':  # friendly challenger: 'X stoush person dir team : before || after'
            k = a[0]
            t = a[1]
            who = '%s/%s' % (k, nick) if nick else k
            if t not in TEAMID:
                err(ctx, 'unknown team', t)
                continue
            pre, _, post = (body or '').partition(' || ')
            n = 'duel_' + t
            TEAMS[TEAMID[t]]['opt'].setdefault('cast', k)
            TEAMS[TEAMID[t]]['name'] = TEAMS[TEAMID[t]]['name'] or nick or CASTL[CID[k]][1]
            SCRIPTS[n] = dict(
                map=m['name'],
                lines=[
                    (ctx, l)
                    for l in (
                        'if flag beat_' + t,
                        '%s: %s' % (who, post or 'Good %s!' % game.fight),
                        'else',
                        '%s: %s' % (who, pre),
                        "ask You're on! | Not right now",
                        'if 1',
                        'battle ' + t,
                        'if won',
                        'flag beat_' + t,
                        'end',
                        'end',
                        'end',
                    )
                ],
            )
            add(mark, 'NPC', spr=spr_of(k), dir=D, move=MOVE[mv[0]] if mv else 0, cond=cd, script=n, who=k, whoname=who)
        elif kind in ('prop', 'sign', 'look', 'obj') and a and a[0] not in objs.OBJ:
            err(ctx, 'no object called', a[0])
        elif kind == 'prop':
            if objs.OBJ[a[0]]['w'] > 1:
                err(ctx, 'only things one tile wide can come and go', a[0])
            for i in range(box[mark][2]):
                for j in range(box[mark][3]):
                    e = add(mark, 'NPC', spr=sprite('o:' + a[0]), dir=D, move=4, cond=cd, script=who_script('*'))
                    e.update(x=x + i, y=y + j, w=1, h=1)
        elif kind == 'sign' or kind == 'look':
            if kind == 'sign' or a:
                obs.append([a[0] if a else 'sign', x, y])
            add(mark, 'SIGN', cond=cd, script=who_script('*'))
        elif kind == 'obj':
            obs.append([a[0], x, y])
        elif kind == 'thing':
            c = CONDS[cond(cd, ctx)]
            m['things'].append((a[0], x, y, c, ctx))
            if a[0] not in objs.OBJ or c[2] or c[3]:
                err(ctx, 'scenery comes and goes with story steps only, and has to exist')
        elif kind == 'trig':
            add(mark, 'TRIG', cond=cd, script=who_script('*'))
        elif kind == 'block':
            add(mark, 'BLOCK', cond=cd, script=who_script('*'))
        elif kind == 'item':
            g, v = a[0].split(':')
            add(
                mark,
                'ITEM',
                spr=sprite('i:gold' if g in ('opal', 'key') else 'i:tool'),
                cond=cd,
                give=(g, v),
                a=('item', item_flag(m, mark)),
            )
        elif kind == 'stray':
            add(mark, 'STRAY', team=a[0], cond=cd)
        elif kind in ('door', 'exit'):
            if kind == 'door':
                o = objs.OBJ.get(a[0])
                if not o:
                    err(ctx, 'no building', a[0])
                    continue
                obs.append([a[0], x - (o['door'] or 0), y])
                tgt = a[1] if len(a) > 1 else None
            else:
                tgt = a[0] if a else None
            m['marks'][mark] = kind
            if tgt:
                add(
                    mark,
                    'WARP',
                    cond=cd,
                    tgt=tgt,
                    dirf=DIRS[d[0]] if d else None,
                    e=1 if kind == 'door' and a[0] != 'stairs' else 0,
                )
            elif kind == 'door':
                add(
                    mark,
                    'SIGN',
                    cond=cd,
                    script=who_script('*') or inline("It's locked. Nobody's home.", '*', ctx, m['name']),
                )
                m['marks'][mark] = 'shut'
        elif kind == 'spot':
            m['marks'][mark] = 'spot'
        elif kind == 'link':  # 'scene': the story takes you there by itself, so there's nobody for the arrow to point at
            who = next((l[1].split()[2] for l in m['lines'] if l[1].split()[:2] == [mark, 'npc']), None)
            for c in split_away(cd, who, m['name']):  # no driver, no lift
                add(mark, 'LINK', cond=c + ['+_never'] * ('scene' in a), tgt=a[0], dirf=None)
        else:
            err(ctx, 'unknown entity kind', kind)
    for k in box:
        if k not in used:
            m['marks'].setdefault(k, 'auto')
    # solidity of objects
    for n, x, y in obs:
        o = objs.OBJ[n]
        dc = (x + o['door'], y) if o['door'] is not None else None
        for cx, cy in footprint(n, x, y):
            if not (0 <= cx < w and 0 <= cy < h):
                continue
            if (cx, cy) == dc:
                mk = next((k for k, b in box.items() if b[0] == cx and b[1] == cy), None)
                attr[cy, cx] = 0 if mk and m['marks'].get(mk) == 'door' else 1
                continue
            if o['solid']:
                attr[cy, cx] = 2 if n == 'counter' else 1
            for k, b in box.items():
                if (
                    b[0] <= cx < b[0] + b[2]
                    and b[1] <= cy < b[1] + b[3]
                    and o['solid']
                    and not any(
                        l[1].split()[0] == k and l[1].split()[1] in ('sign', 'door', 'obj', 'look') for l in m['lines']
                    )
                ):
                    err(m['ctx'], m['name'], 'marker', k, 'is covered by', n)


def link():
    """resolve exits; a bare marker in the target map becomes the way back"""
    for m in MAPS:
        for e in list(m['ents']):
            if e['type'] not in ('WARP', 'LINK') or 'tgt' not in e:
                continue
            if '/' not in e['tgt']:
                err(e['ctx'], 'exit needs map/marker', e['tgt'])
                continue
            t, k = e['tgt'].split('/')
            if t not in MAPID:
                err(e['ctx'], 'no map', t)
                continue
            M = MAPS[MAPID[t]]
            if k not in M['box']:
                err(e['ctx'], 'no marker', k, 'on', t)
                continue
            if e['type'] == 'LINK':
                if M['marks'].get(k) == 'auto':
                    M['marks'][k] = 'spot'
                continue
            if M['marks'].get(k) == 'auto':
                b = M['box'][k]
                M['ents'].append(
                    dict(
                        type='WARP',
                        x=b[0],
                        y=b[1],
                        w=b[2],
                        h=b[3],
                        spr=0,
                        dir=0,
                        move=0,
                        cond=[],
                        script=None,
                        a=0,
                        b=0,
                        c=0,
                        d=0,
                        e=0,
                        mark=k,
                        tgt=m['name'] + '/' + e['mark'],
                        dirf=None,
                        ctx=e['ctx'] + '(back)',
                    )
                )
                M['marks'][k] = 'exit'
    for m in MAPS:
        for k, v in m['marks'].items():
            if v == 'auto':
                warn(m['name'], 'marker', k, 'has no meaning')
        if THEME[m['opt']['theme']]['inside'] == 1:
            for e in m['ents']:
                if e['type'] == 'WARP' and e['y'] >= m['h'] - 2 and e['e'] == 0:
                    for i in range(e['w']):
                        m['lay'][5].append(['mat', e['x'] + i, e['y']])


def where(ref, ctx, arrive=True):
    """'map/Marker' -> (map index, x, y, facing on arrival)"""
    try:
        t, k = ref.split('/')
    except ValueError:
        err(ctx, 'needs map/marker:', ref)
        return 0, 0, 0, 0
    if t not in MAPID or k not in MAPS[MAPID[t]].get('box', {}):
        err(ctx, 'no such place', ref)
        return 0, 0, 0, 0
    M = MAPS[MAPID[t]]
    b = M['box'][k]
    x, y = b[0] + b[2] // 2, b[1] + b[3] // 2
    d = 0
    if M['marks'].get(k) != 'door':
        d = (
            1
            if b[1] + b[3] >= M['h'] - (1 if THEME[M['opt']['theme']]['inside'] == 1 else 0)
            else 0 if b[1] <= 0 else 2 if b[0] <= 0 else 3 if b[0] + b[2] >= M['w'] else 0
        )
    if M['marks'].get(k) not in ('door', 'spot') and (
        b[2] > 1 or b[3] > 1
    ):  # arrive on the edge nearest the map, so the first step does not lead straight back out
        if d == 0 and b[1] <= 0:
            y = b[1] + b[3] - 1
        if d == 1:
            y = b[1]
        if d == 2:
            x = b[0] + b[2] - 1
        if d == 3:
            x = b[0]
    return MAPID[t], x, y, d


# ---------------- story files ----------------
def parse_story():
    chap = 0
    cur = None
    for fn in sorted(glob.glob(os.path.join(ROOT, 'story', '*.txt'))):
        for n, raw in enumerate(open(fn), 1):
            ln = raw.rstrip()
            ctx = '%s:%d' % (os.path.basename(fn), n)
            if not ln or ln.lstrip().startswith('//'):
                continue
            if ln[0] in ' \t':
                if cur is None:
                    err(ctx, 'stray line')
                    continue
                cur((ctx, ln.strip()))
                continue
            k = ln.split()[0]
            q = re.findall(r'"([^"]*)"', ln)
            tk = re.sub(r'"[^"]*"', '', ln).split()
            cur = None
            if k == 'chapter':
                chap = int(tk[1])
                CHAPTERS[chap] = q[0]
            elif k == 'step':
                if tk[1] in STEPID:
                    err(ctx, 'duplicate step', tk[1])
                STEPID[tk[1]] = len(STEPS)
                STEPS.append(
                    dict(
                        id=tk[1],
                        text=q[0],
                        chapter=chap,
                        at=next((t for t in tk[2:] if '/' in t and '=' not in t), None),
                        via=([t for t in tk[2:] if '/' in t and '=' not in t] + [None, None])[1],
                        subs=[t.split('=') for t in tk[2:] if '=' in t],
                        light=1 if 'night' in tk[2:] else 2 if 'dusk' in tk[2:] else 0,
                        ctx=ctx,
                    )
                )
            elif k == 'script':
                L = []
                mp = next((t[1:] for t in tk[2:] if t[0] == '@'), None)
                if tk[1] in SCRIPTS:
                    err(ctx, 'duplicate script', tk[1])
                SCRIPTS[tk[1]] = dict(lines=L, map=mp)
                cur = L.append
            elif k == 'team':
                head, foes = ln.split(' : ', 1)
                o = dict(t.split('=') for t in re.sub(r'"[^"]*"', '', head).split()[2:])
                T = dict(
                    id=tk[1],
                    name=q[0],
                    opt=o,
                    foes=[f.strip() for f in foes.split(',')],
                    ctx=ctx,
                    hail='',
                    lose='',
                    used=False,
                )
                if tk[1] in TEAMID:
                    err(ctx, 'duplicate team', tk[1])
                TEAMID[tk[1]] = len(TEAMS)
                TEAMS.append(T)

                def cur(l, T=T):
                    s = l[1].split(' ', 1)
                    T[s[0]] = s[1].strip('"')

            elif k == 'ring':
                head, pool = ln.split(' : ', 1)
                T = dict(
                    id=tk[1],
                    name=q[0],
                    opt=dict(t.split('=') for t in re.sub(r'"[^"]*"', '', head).split()[2:]),
                    pool=pool.split(),
                    who=[],
                    ctx=ctx,
                    used=False,
                )
                if tk[1] in RINGID:
                    err(ctx, 'duplicate ring', tk[1])
                RINGID[tk[1]] = len(RINGS)
                RINGS.append(T)

                def cur(l, T=T):  # a regular: sprite "Name" "what they say first" "what they say after"; the last one's the champion
                    T['who'].append((l[1].split()[0], re.findall(r'"([^"]*)"', l[1]), l))

            elif k == 'shop':
                SHOPID[tk[1]] = len(SHOPS)
                SHOPS.append(dict(name=q[0], items=ln.split(' : ', 1)[1].split(), chapter=chap, ctx=ctx))
            elif k == 'key':
                KEYID[tk[1]] = len(KEYS)
                KEYS.append((q[0], q[1] if len(q) > 1 else ''))
            elif k == 'job':
                rest = [t for t in tk[3:] if t != 'slow']
                wait = rest[rest.index('after') + 1] if 'after' in rest else None
                rest = rest[: rest.index('after')] if wait else rest
                JOBS.append((tk[1].split('+'), tk[2], q[0], q[1], rest, wait, ctx, 'slow' in tk))
                if len(JOBS[-1][0]) > 5 or any('/' not in t for t in rest):
                    err(ctx, 'job A[+B..., five at most] TO "title" "line" [map/Marker ...] [after STEP] [slow]')
                [err(ctx, 'too wide for the quest log:', x) for x in q if w_of(x) > 204]
            elif k == 'stop':
                TRAVEL.append((q[0], tk[1], tk[2], ctx))
            elif k == 'absent':
                t = tk[1:]
                i = next(i for i, x in enumerate(t) if '..' in x)
                ABSENT.append(
                    (set(t[:i]), t[i], set(t[i + 1 :]))
                )  # away from home: who, when, and the maps where they really are
            elif k == 'credits':
                cur = lambda l: CREDITS.append(l[1].strip('"'))
            elif k == 'flash':
                FLASHES.append(dict(id=tk[1], name=q[0], desc=q[1], kind=tk[2], cost=int(tk[3]), pow=int(tk[4])))
            elif k == 'opal':
                o = dict(t.split('=') for t in tk[2:])
                OPALID[tk[1]] = len(OPALS)
                OPALS.append(
                    dict(
                        id=tk[1],
                        name=q[0],
                        desc=q[1],
                        gem=models.GEMS.index(o['gem']),
                        grow=[int(x) for x in o['grow'].split('/')],
                        flash=o['flash'].split('/'),
                        temper=['none', 'hothead', 'steady', 'quick', 'careful', 'kind', 'lucky', 'stubborn'].index(
                            o['temper']
                        ),
                    )
                )
            else:
                err(ctx, 'unknown directive', ln)


def foe(t, T):
    """MODEL[+MODEL.slot...][@opal][^lv]"""
    m = re.fullmatch(r'(\w+)((?:\+\w+\.\w+)*)(?:@(\w+))?(?:\^(-?\d+))?', t)
    if not m or m[1].lower() not in MODEL:
        err(T['ctx'], 'bad fighter', t)
        return dict(opal=0, lv=1, part=[12, 13, 14, 15])
    b = MODEL[m[1].lower()] * 4
    p = [b, b + 1, b + 2, b + 3]
    for x in m[2].split('+')[1:]:
        v = part(x, T['ctx'])
        p[v & 3] = v
    o = m[3] or ('wild' if 'cast' not in T['opt'] else 'show')
    if o not in OPALID:
        err(T['ctx'], 'unknown opal', o)
    return dict(opal=OPALID.get(o, 0), lv=max(1, int(T['opt'].get('lv', 3)) + int(m[4] or 0)), part=p)


# ---------------- painting ----------------
def paint_job(m):
    T, cells, walls, void, attr, obs, dec, marks = m['lay']
    key = hashlib.sha1(
        pickle.dumps(
            (
                m['rows'],
                cells.tolist(),
                sorted(map(tuple, obs)),
                sorted(dec),
                m['opt'].get('theme'),
                sorted(m['let'].items()),
                'x2' in m['opt'],
                open(os.path.join(os.path.dirname(__file__), 'tiles.py')).read(),
                [tiles.obj_key(n) for n in sorted({o[0] for o in obs})],
                open(os.path.join(os.path.dirname(__file__), 'sdf.py')).read(),
            )
        )
    ).hexdigest()
    fn = os.path.join(objs.CACHE, 'map_' + key + '.pkl')
    if os.path.exists(fn):
        return pickle.load(open(fn, 'rb'))
    used = {c for c in cells.ravel() if c} - {T['base']}
    order = [o for o in ORDER if o in used]
    log = []
    for u in used - set(ORDER):
        err(m['name'], 'material without paint order', u)
    g, o = tiles.paint(
        np.where(cells == T['base'], None, cells),
        T['base'],
        None,
        walls,
        T['wall'],
        void,
        [tuple(x) for x in obs],
        dec,
        order,
        2 if T['inside'] else 1,
    )
    tl, pl, mp = tiles.pack([g, o], log=log)
    anim = []
    for p, cs in enumerate(pl):
        for i, c in enumerate(cs):
            if c >= tiles.ANIM0:
                k = c - tiles.ANIM0
                anim += [p * 16 + i, k]
    r = dict(
        tiles=b''.join(pack4(t) for t in tl),
        n=len(tl),
        pal=pl,
        ground=mp[0].tobytes(),
        over=mp[1].tobytes(),
        anim=bytes([len(anim) // 2] + anim),
        log=log,
    )
    pickle.dump(r, open(fn + '.%d' % os.getpid(), 'wb'))
    os.replace(fn + '.%d' % os.getpid(), fn)
    return r


def pack4(t):
    b = np.asarray(t, np.uint8).reshape(-1, 2)
    return (b[:, 0] | b[:, 1] << 4).astype(np.uint8).tobytes()


# ---------------- checks ----------------
CD = [2, 3, 1, 0]


def make_alts():
    """'alt step a>b ... key=value bloom=12': from that story step on, the same map in a new coat (the creek runs, the desert flowers).
    'X thing object if a..b': scenery that comes and goes with the story. Every change of scene becomes one more version of the map.
    """
    at = lambda t: 1 if t == 'water' else ATTR.get(t, 0)

    def build(m, st):
        T, cells, walls, void, attr, obs, dec, marks = m['raw']
        cells = cells.copy()
        attr = attr.copy()
        obs = [list(o) for o in obs]
        dec = list(dec)
        opt = dict(m['opt'])
        for ctx, tk in m['alts']:
            if STEPID[tk[0]] > st:
                continue
            sw = dict(x.split('>') for x in tk[1:] if '>' in x)
            op = dict(x.split('=') for x in tk[1:] if '=' in x)
            bloom = int(op.pop('bloom', 0))
            opt.update(op)
            T = dict(T, base=sw.get(T['base'], T['base']))
            for o in obs:
                if sw.get(o[0]) == 'none':  # packed up and taken away
                    for a, b in footprint(*o[:3]):
                        attr[b, a] = at(cells[b, a])
            obs = [[sw.get(o[0], o[0])] + o[1:] for o in obs if sw.get(o[0]) != 'none']
            dec = [(x, y, sw.get(n, n)) for x, y, n in dec if sw.get(n) != 'none']
            busy = {(x, y) for x, y, _ in dec} | {p for k in marks.values() for p in k}
            r = random.Random(len(m['name']) + st)
            for y in range(m['h']):
                for x in range(m['w']):
                    t = cells[y, x]
                    if t in sw:
                        attr[y, x] = at(sw[t]) if attr[y, x] == at(t) else attr[y, x]
                        cells[y, x] = sw[t]
                    if (
                        cells[y, x] == T['base']
                        and not attr[y, x]
                        and not walls[y, x]
                        and (x, y) not in busy
                        and r.randrange(100) < bloom
                    ):
                        dec.append((x, y, 'flower'))
        for n, x, y, c, ctx in m['things']:
            if not c[0] <= st <= c[1]:
                continue
            obs.append([n, x, y])
            o = objs.OBJ[n]
            for a, b in footprint(n, x, y):
                if 0 <= a < m['w'] and 0 <= b < m['h'] and o['solid']:
                    attr[b, a] = 2 if n == 'counter' else 1
        return opt, (T, cells, walls, void, attr, obs, dec, marks)

    for m in MAPS:
        for ctx, tk in m['alts']:
            if tk[0] not in STEPID:
                err(ctx, 'unknown step', tk[0])
                return
            for a, b in (x.split('>') for x in tk[1:] if '>' in x):
                if (
                    a in objs.OBJ
                    and b != 'none'
                    and (b not in objs.OBJ or any(objs.OBJ[a][k] != objs.OBJ[b][k] for k in ('w', 'd', 'solid')))
                ):
                    err(ctx, 'not the same size:', a, b)
                elif (
                    a not in objs.OBJ
                    and a not in tiles.TEX
                    and a not in ('tall', 'tallj', 'tallr', 'flower', 'crack', 'shell')
                ):
                    err(ctx, 'no such thing:', a)
        cuts = sorted(
            c
            for c in {STEPID[tk[0]] for _, tk in m['alts']} | {b for t in m['things'] for b in (t[3][0], t[3][1] + 1)}
            if 0 < c < len(STEPS)
        )
        m['raw'] = m['lay']
        m['vers'] = [(0, m)]
        u = m['raw'][4].copy()
        if m['things']:
            m['lay'] = build(dict(m, alts=[]), 0)[1]
            u = m['lay'][4].copy()
        for c in cuts:
            o, l = build(m, c)
            v = dict(m, name='%s~%d' % (m['name'], len(ALTS)), base=m, opt=o, lay=l)
            m['vers'].append((c, v))
            ALTS.append((MAPID[m['name']], c, v))
            k = ((u == 1) | (u == 2)) & (l[4] != 1) & (l[4] != 2)
            u[k] = l[4][k]
        m['any'] = dict(
            m, lay=m['lay'][:4] + (u,) + m['lay'][5:]
        )  # open wherever any version is: good enough for planning a trip


def reach(m, starts, npc=()):
    """every cell the player can stand on or slide across from the given starts (ice and conveyors included)"""
    w, h, at = m['w'], m['h'], m['lay'][4]
    seen = set(starts)
    st = list(starts)
    stop = set(starts)
    free = lambda x, y: 0 <= x < w and 0 <= y < h and at[y, x] not in (1, 2) and (x, y) not in npc
    while st:
        x, y = st.pop()
        for d in range(4):
            a, b, e = x + DX[d], y + DY[d], d
            if not free(a, b):
                continue
            for _ in range(200):
                t = at[b, a]
                if 4 <= t <= 7:
                    e = CD[t - 4]
                elif t != 3:
                    break
                if not free(a + DX[e], b + DY[e]):
                    break
                seen.add((a, b))
                a += DX[e]
                b += DY[e]
            if (a, b) not in stop:
                stop.add((a, b))
                seen.add((a, b))
                st.append((a, b))
    return seen


def touches(S, e, at):
    for y in range(e['y'], e['y'] + e['h']):
        for x in range(e['x'], e['x'] + e['w']):
            if (x, y) in S or e['type'] == 'LINK' and any((x + DX[d], y + DY[d]) in S for d in range(4)):
                return True
            if e['type'] == 'LINK' and any(
                (x + 2 * DX[d], y + 2 * DY[d]) in S and at[y + DY[d], x + DX[d]] == 2 for d in range(4)
            ):
                return True  # somebody behind a counter
    return False


def most(act):
    """the most different sprites that can be on a map at once: flags rule some of them out, and an odd job's flags come in order"""
    fl = sorted({f for e in act for f in CONDS[e['cid']][2:] if f})
    if len(fl) > 14:
        return len({e['spr'] for e in act})
    before = {}
    for j in JOBS:
        before.setdefault(flag(j[1]), set()).update(map(flag, j[0]))
    after = {}  # flag -> every flag that must have come first
    for f in fl:
        seen, todo = set(), [f]
        while todo:
            for b in before.get(todo.pop(), ()):
                if b not in seen:
                    seen.add(b)
                    todo.append(b)
        after[f] = {b for b in seen if b in fl}
    best = 0
    for k in range(1 << len(fl)):
        on = {f for i, f in enumerate(fl) if k >> i & 1}
        if any(after[f] - on for f in on):
            continue
        sp = {
            e['spr'] for e in act if all((c[2] in on or not c[2]) and c[3] not in on for c in [CONDS[e['cid']]])
        }
        best = max(best, len(sp))
    return best


def routes():
    """graph over every exit: which exits can be reached after arriving through this one"""
    first = []
    ways = []
    links = []
    src = []
    for m in MAPS:
        first.append(len(ways))
        m['ways'] = [e for e in m['ents'] if e['type'] in ('WARP', 'LINK')]
        ways += m['ways']
    memo = {}

    def R(mi, x, y):
        if (mi, x, y) not in memo:
            m = MAPS[mi]
            memo[mi, x, y] = reach(
                m['any'],
                [(x, y)],
                {
                    (e['x'], e['y'])
                    for e in m['ents']
                    if e['type'] == 'NPC' and not e['cond'] and e['move'] in (0, 1, 4)
                },
            )
        return memo[mi, x, y]

    out = []
    for e in ways:
        S = R(e['a'], e['b'], e['c'])
        T = MAPS[e['a']]
        l = [first[e['a']] + i for i, v in enumerate(T['ways']) if touches(S, v, T['any']['lay'][4])]
        out.append((e['cid'], len(links), len(l), e['a'], e['b'], e['c']))
        links += l
    for s in STEPS + SUBS:
        for k in ('', '2'):
            s['src' + k] = len(src)
            s['nsrc' + k] = 0
            if 'pos' + k not in s:
                continue
            mi, x, y = s['pos' + k]
            near = (
                [(x, y)]
                + [(x + DX[d], y + DY[d]) for d in range(4)]
                + [(x + 2 * DX[d], y + 2 * DY[d]) for d in range(4)]
            )
            n = [i for i, e in enumerate(ways) if e['a'] == mi and any(p in R(mi, e['b'], e['c']) for p in near)]
            src += n
            s['nsrc' + k] = len(n)
            if not n and s is not STEPS[0]:
                err(s['ctx'], 'no route leads to quest target', s['at'])
    if len(ways) > 1020:
        err('too many exits', len(ways))
    return first, out, links, src


def takes(script, to, seen=()):
    """does this script carry you to that map, by itself or through another one?"""
    L = [l.split() for _, l in SCRIPTS.get(script, {}).get('lines', [])]
    return any(
        t[0] == 'travel'
        or t[0] == 'warp' and t[1].split('/')[0] == to
        or t[0] == 'call' and t[1] not in seen and takes(t[1], to, seen + (script,))
        for t in L
    )


def check_jobs():
    """whoever an odd job sends you to has to be there, from the day it's asked until the end: somebody might do it last of all"""
    first = {}  # flag -> the first step on which a script can set it
    for m in MAPS:
        for e in m['ents']:
            todo, seen = [e.get('script')], set()
            while todo:
                n = todo.pop()
                if n in seen or n not in SCRIPTS:
                    continue
                seen.add(n)
                for t in (l.split() for _, l in SCRIPTS[n]['lines']):
                    if t[0] == 'call':
                        todo.append(t[1])
                    if t[0] == 'flag':
                        first[t[1]] = min(first.get(t[1], 999), CONDS[e['cid']][0])
    for src, to, title, text, sub, places, step_, slow in JOBS:
        who = []
        for s in SUBS[sub : sub + places]:
            mi, x, y = s['pos']
            at = [
                CONDS[e['cid']]
                for e in MAPS[mi]['ents']
                if e['type'] not in ('WARP', 'LINK', 'BLOCK') and 0 <= x - e['x'] < e['w'] and 0 <= y - e['y'] < e['h']
            ]
            who += at or [(0, 255)]  # only a place to go to
        gap = 0
        for s in range(max([step_] + [first.get(f, 0) for f in src]), len(STEPS)):
            gap = 0 if any(c[0] <= s <= c[1] for c in who) or not places else gap + 1
            if gap > 6 or gap and s == len(STEPS) - 1:
                err('job "%s"' % title, 'nobody at', ' or '.join(t['at'] for t in SUBS[sub : sub + places]), 'from step', STEPS[s + 1 - gap]['id'])
                break


def check_links():
    """the arrow leads to a link and stops there, so somebody on the spot has to be able to take you on"""
    for m in MAPS:
        for e in m['ents']:
            if e['type'] != 'LINK' or '+_never' in e['cond']:
                continue
            here = [f for f in m['ents'] if f.get('script') and (f['x'], f['y']) == (e['x'], e['y']) and takes(f['script'], e['tgt'].split('/')[0])]
            lo, hi = CONDS[e['cid']][:2]
            bad = [s for s in range(lo, min(hi, len(STEPS) - 1) + 1) if not any(CONDS[f['cid']][0] <= s <= CONDS[f['cid']][1] for f in here)]
            if bad:
                err(e['ctx'], m['name'] + '/' + e['mark'], 'the arrow leads here, but nobody here takes you to', e['tgt'], 'on step', STEPS[bad[0]]['id'])


def check_maps():
    for m in MAPS:
        w, h, at = m['w'], m['h'], m['lay'][4]
        ws = [e for e in m['ents'] if e['type'] == 'WARP']
        cells = [(x, y) for e in ws for x in range(e['x'], e['x'] + e['w']) for y in range(e['y'], e['y'] + e['h'])]
        for x, y in cells:
            if m['any']['lay'][4][y, x] in (1, 2):
                err(m['name'], 'exit is inside something solid at', x, y)
        entry = [
            tuple(where(m['name'] + '/' + k, m['ctx'])[1:3])
            for k, v in m['marks'].items()
            if v in ('door', 'exit', 'spot')
        ]
        if not entry:
            warn(m['name'], 'has no way in')
            continue
        fixed = {(e['x'], e['y']) for e in m['ents'] if e['type'] == 'NPC' and not e['cond'] and e['move'] in (0, 1, 4)}
        S = reach(m['any'], [entry[0]], fixed)
        for e in entry[1:]:
            if e not in S and not m['opt'].get('split'):
                warn(m['name'], 'parts of the map are not connected:', entry[0], e)
        vers = [
            (a, b, v['lay'][4], reach(v, entry, fixed))
            for (a, v), b in zip(m['vers'], [c for c, _ in m['vers'][1:]] + [999])
        ]
        if m['w'] > 64 or m['h'] > 64:
            err(m['name'], 'map too big', m['w'], m['h'])
        if len(m['ents']) > 120:
            err(m['name'], 'too many entities')
        for e in m['ents']:
            pts = [(x, y) for x in range(e['x'], e['x'] + e['w']) for y in range(e['y'], e['y'] + e['h'])]
            lo, hi = CONDS[e['cid']][:2]
            had = False
            mine = [v for v in vers if v[0] <= hi and v[1] > lo]
            if '+_never' in e['cond']:
                mine = vers[:1]
            for a, b, at, allr in mine:  # in every landscape this thing exists in
                if e['type'] in ('NPC', 'ITEM', 'STRAY') and at[e['y'], e['x']] in (1, 2):
                    err(e['ctx'], e['mark'], 'stands inside something solid')
                if e['type'] in ('TRIG', 'WARP'):
                    ok = any(p in allr for p in pts)
                elif e['type'] == 'LINK':
                    ok = touches(allr, e, at)
                elif e['type'] == 'BLOCK' or not e['script'] and e['type'] in ('NPC',):
                    ok = True
                else:
                    ok = any(
                        (x + DX[d], y + DY[d]) in allr
                        or (
                            0 <= x + DX[d] < w
                            and 0 <= y + DY[d] < h
                            and at[y + DY[d], x + DX[d]] == 2
                            and (x + 2 * DX[d], y + 2 * DY[d]) in allr
                        )
                        for x, y in pts
                        for d in range(4)
                    )
                if had and not ok:
                    err(e['ctx'], e['type'], e['mark'], 'cannot be reached once the land has changed')
                had |= ok
            if not had:
                err(e['ctx'], e['type'], e['mark'], 'cannot be reached')
        for s in range(len(STEPS) + 1):
            act = [
                e
                for e in m['ents']
                if e['type'] in ('NPC', 'ITEM', 'STRAY')
                and '+_never' not in e['cond']
                and CONDS[e['cid']][0] <= s <= CONDS[e['cid']][1]
            ]
            n = len({e['spr'] for e in act})
            if n > 11 and most(act) > 11:
                err(m['name'], 'too many different sprites at step', s, most(act))
                break
            if len(act) > 24:
                err(m['name'], 'too many actors at step', s, len(act))
                break


# ---------------- driver ----------------
# Saved games remember flags, steps, maps and so on by number, and the numbers come from the order of the names in the story.
# saves.txt holds the names of the last release, in order, so that a later version can keep their numbers.
SAVES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'saves.txt')


def released():
    if not os.path.exists(SAVES):
        return {}
    return {l.split()[0]: l.split()[1:] for l in open(SAVES) if l.strip() and l[:2] != '//'}


def remembered():
    return dict(
        flags=list(FLAGS),
        steps=[s['id'] for s in STEPS],
        maps=[m['name'] for m in MAPS],
        keys=list(KEYID),
        robots=[r[0] for r in models.ROWS],
        opals=[o['id'] for o in OPALS],
        shows=[r['id'] for r in RINGS],
    )


def saves_lost():
    """what has changed in a way that would make a released game's saves go wrong"""
    old, now = released(), remembered()
    lost = [k for k in now if k in old and now[k][: len(old[k])] != old[k]]
    return lost + ['keys'] * ('keys' not in lost and any(FLAGS['key_' + k] != 1 + i for i, k in enumerate(KEYID)))


def release():
    """python3 tools/build.py --release: from now on, saves of this version have to keep working"""
    v = int(released().get('version', ['0'])[0]) + bool(saves_lost() or not released())
    with open(SAVES, 'w') as f:
        f.write('// What saved games remember by number, as of the last release. Written by "tools/build.py --release"; do not edit.\n')
        f.write('version %d\n' % v + ''.join('%s %s\n' % (k, ' '.join(x)) for k, x in remembered().items()))
    print('saves.txt: save version %d' % v)


def compile_all():
    [flag(f) for f in released().get('flags', [])]
    # key items own flags 1..n
    parse_story()
    parse_maps()
    at = {n: i for i, n in enumerate(released().get('maps', []))}
    MAPS.sort(key=lambda m: at.get(m['name'], len(at)))  # new ones go to the end
    MAPID.update({m['name']: i for i, m in enumerate(MAPS)})
    [flag('key_' + k) for k in KEYID]
    for m in MAPS:
        parse_ents(m)
    for m in MAPS:  # the coach goes everywhere you've been, and the guide arrow knows it
        for e in [e for e in m['ents'] if e['type'] == 'NPC' and e['script'] == 'coach']:
            for name, at, been, ctx in TRAVEL:
                if at.split('/')[0] != m['name']:
                    m['ents'].append(dict(e, type='LINK', cond=e['cond'] + ['+' + been], tgt=at, dirf=None, script=None))
    link()
    for m in MAPS:
        for e in m['ents']:
            e['cid'] = cond(e['cond'], e['ctx'])
            if e['type'] in ('WARP', 'LINK'):
                if '/' not in e['tgt']:
                    continue
                p = where(e['tgt'], e['ctx'])
                e.update(a=p[0], b=p[1], c=p[2], d=e['dirf'] if e.get('dirf') is not None else p[3])
            if e['type'] == 'STRAY':
                if e['team'] not in TEAMID:
                    err(e['ctx'], 'unknown team', e['team'])
                    continue
                T = TEAMS[TEAMID[e['team']]]
                T['used'] = True
                T.setdefault('maps', []).append(m['title'])
                e['a'] = TEAMID[e['team']]
                f = foe(T['foes'][0], T)
                e['spr'] = sprite('m:%d' % (f['part'][0] // 4))
            if e['type'] == 'ITEM':
                g, v = e['give']
                e['a'] = flag(e['a'][1])
                i = ('part', 'money', 'scrap', 'opal', 'key', 'exp').index(g)
                n = part(v, e['ctx']) if i == 0 else OPALID.get(v, 0) if i == 3 else KEYID.get(v) if i == 4 else int(v)
                if n is None:
                    err(e['ctx'], 'unknown key', v)
                    n = 0
                e.update(b=i, c=n & 255, d=n >> 8)
    for m in MAPS:
        for e in m['ents']:
            if e.get('script') and '/' in (e.get('whoname') or ''):
                c = CALLER.setdefault(e['script'], {})
                c[e['who']] = e['whoname'] if c.get(e['who'], e['whoname']) == e['whoname'] else None
    for s in STEPS:
        if s['at']:
            p = where(s['at'], s['ctx'])
            s['pos'] = p[:3]
        if s['via']:
            p = where(s['via'], s['ctx'])
            s['pos2'] = p[:3]
        for f, at in s['subs']:  # 'flag=map/M': the arrow goes there first, until the flag is set
            SUBS.append(dict(step=STEPID[s['id']], flag=flag(f), at=at, ctx=s['ctx'], pos=where(at, s['ctx'])[:3]))
    for i, j in enumerate(JOBS):  # an odd job with a place on it can be followed with the arrow too
        if j[5] and j[5] not in STEPID:
            err(j[6], 'no such step', j[5])
        JOBS[i] = j[:4] + (len(SUBS) if j[4] else 255, len(j[4]), STEPID.get(j[5], 0), j[7])
        for at in j[4]:
            SUBS.append(dict(step=255, flag=0, at=at, ctx=j[6], pos=where(at, j[6])[:3]))
    if len(SUBS) > 254:
        err('jobs', 'too many places for the arrow')
    enter = {m['name']: m['opt']['enter'] for m in MAPS if 'enter' in m['opt']}
    for n, e in enter.items():
        if e in SCRIPTS and not SCRIPTS[e]['map']:
            SCRIPTS[e]['map'] = n
    for m in MAPS:  # 'been=flag' remembers that a town was visited (coach stops)
        if 'been' in m['opt']:
            n = m['name']
            SCRIPTS['_been_' + n] = dict(
                map=n,
                lines=[(m['ctx'], 'flag been_' + m['opt']['been'])]
                + ([(m['ctx'], 'call ' + enter[n])] if n in enter else []),
            )
            enter[n] = '_been_' + n
    enter = dict(enter)
    refs = (
        set(enter.values()) | {e['script'] for m in MAPS for e in m['ents'] if e['script']} | {'intro', 'partner_chat'}
    )
    todo = sorted(refs)
    done = set()
    for n in list(SCRIPTS):
        todo.append(n)
    for n in todo:
        if n in done:
            continue
        if n not in SCRIPTS:
            err('missing script', n)
            continue
        done.add(n)
        Comp(n, SCRIPTS[n]['lines'], SCRIPTS[n]['map']).run()
    called = {c for _, c, _ in FIX}
    for at, n, ctx in FIX:
        if n not in SADDR:
            err(ctx, 'call to missing script', n)
        else:
            CODE[at : at + 3] = bytes(b24(SADDR[n]))
    for n in SCRIPTS:
        if n[0] == '_':
            continue
        if n not in refs and n not in called:
            warn('script never used:', n)
    for T in TEAMS:
        if not T['used']:
            warn('team never used:', T['id'])
        T['f'] = [foe(f, T) for f in T['foes']]
        for x in (T['name'], T['hail'], T['lose']):
            if w_of(clean(x)) > 220:
                err(T['ctx'], 'too wide for the fight window:', x, w_of(clean(x)) - 220, 'over')
    for r in RINGS:
        if not r['used']:
            warn('ring never used:', r['id'])
        r['pool'] = [MODEL.get(m.lower(), err(r['ctx'], 'unknown model', m) if m.lower() not in MODEL else 0) for m in r['pool']]
        r['prize'] = part(r['opt']['prize'], r['ctx'])
        if not 4 <= len(r['pool']) <= 12 or not 4 <= len(r['who']) <= 12:
            err(r['ctx'], 'a ring needs 4-12 models and 4-12 people', r['id'])
        for c, q, l in r['who']:
            if c not in CID or len(q) != 3:
                err(l[0], 'ring people look like this: sprite "Name" "before" "after"')
            for x in q:
                if w_of(clean(x)) > 220:
                    err(l[0], 'too wide for the fight window:', x, w_of(clean(x)) - 220, 'over')
    make_alts()
    check_maps()
    check_links()
    check_jobs()
    ROUTE[:] = routes()
    for s in STEPS:
        if w_of(clean(s['text'])) > 204 * 2.8:
            err(s['ctx'], 'quest text too long')
    if len(STEPS) > 250:
        err('too many steps', len(STEPS))
    if len(FLAGS) > 760:
        err('too many flags', len(FLAGS))
    return enter
