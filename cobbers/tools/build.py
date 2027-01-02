"""Builds every asset and generated table:  python3 tools/build.py   ->  src/gen/{ids.h,data.c}, build/assets.bin"""

import json, os, sys, time, struct, numpy as np
from concurrent.futures import ProcessPoolExecutor
import content as K, models, people, fx, music, scenes, tiles, objs, font, index, game
from sdf import RNAMES, pixelize, master_palette

ROOT = K.ROOT
BALANCE = os.path.join(ROOT, "tools", "balance.json")
GEN = os.path.join(ROOT, 'src', 'gen')
BLD = os.path.join(ROOT, 'build')
MASTER = np.array(tiles.MASTER, np.int32)
BLOB = bytearray(b'COB1' + bytes(12))
SEEN = {}


def put(b):
    b = bytes(b)
    o = SEEN.get(b)
    if o is not None and len(b) > 16:
        return o
    while len(BLOB) % 4:
        BLOB.append(0)
    o = SEEN[b] = len(BLOB)
    BLOB.extend(b)
    return o


def c15(c):
    r, g, b = c
    return (int(r) >> 3) | (int(g) >> 3) << 5 | (int(b) >> 3) << 10


def pal16(cs, n=16):
    cs = [c15(c) for c in cs][:n]
    return struct.pack('<%dH' % n, *(cs + [0] * (n - len(cs))))


def tile4(a):
    h, w = a.shape
    b = a.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 2).astype(np.uint8)
    return (b[:, 0] | b[:, 1] << 4).astype(np.uint8).tobytes()


def tile8(a):
    h, w = a.shape
    return a.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).astype(np.uint8).tobytes()


def reduce(ims, n=15):
    """fewest-visible-change reduction of master indices to n colours -> (images 0..n, palette)"""
    v, c = np.unique(np.concatenate([i.ravel() for i in ims]), return_counts=True)
    cnt = {int(a): float(b) for a, b in zip(v, c) if a > 0}
    lut = {a: a for a in cnt}
    ks = sorted(cnt)
    w = np.array([cnt[k] for k in ks])
    M = np.asarray(MASTER)[ks].astype(np.float64)
    C = (((M[:, None] - M[None]) ** 2) * (2, 4, 3)).sum(-1)
    np.fill_diagonal(C, np.inf)
    left = len(ks)
    while left > n:
        i, j = divmod(int((C * w[:, None]).argmin()), len(ks))
        w[j] += w[i]
        C[i, :] = C[:, i] = np.inf
        left -= 1
        a, b = ks[i], ks[j]
        cnt.pop(a)
        for k in lut:
            if lut[k] == a:
                lut[k] = b
    pal = sorted(cnt)
    T = np.zeros(len(MASTER) + 1, np.uint8)
    for k, q in lut.items():
        T[k] = 1 + pal.index(q)
    return [T[i] for i in ims], [(0, 0, 0)] + [tuple(MASTER[p]) for p in pal]


# ---------------- workers ----------------
POSE = [
    (-46, 6, 2.35, 11.6, 59.5),
    (-30, -7, 2.3, 11.8, 58.5),
    (-24, 9, 2.62, 9.6, 58),
    (-56, 25, 2.35, 10.5, 60),
    (-12, 4, 2.5, 12.4, 58),
]  # calm, happy, cross, sad, startled


def face_poses(i):
    return [models.pixelize(*models.whole_scene(i).gbuf(64, 64, p, y, t, cx, cy, 3), ss=3) for y, t, p, cx, cy in POSE]


import ast, hashlib, pickle, re

_src = {
    k: ''.join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f)).read() for f in fs)
    for k, fs in dict(
        model=('models.py', 'parts.py', 'sdf.py', 'sdf.c'),
        people=('people.py', 'sdf.py', 'sdf.c'),
        scene=('models.py', 'parts.py', 'people.py', 'sdf.py', 'sdf.c'),
    ).items()
}
def _split_scenes(src):
    """scenes.py cut into: the drawing functions, the rows of the two picture lists, and everything else"""
    fn, rows, rest = {}, {}, []
    for node in ast.parse(src).body:
        text = ast.get_source_segment(src, node)
        name = getattr(getattr(node, 'targets', [None])[0], 'id', '')
        if isinstance(node, ast.FunctionDef) and node.name[:2] in ('b_', 'p_'):
            fn[node.name] = text
        elif name in ('BACKS', 'PICS'):
            rows.update({(name, r.elts[0].value): ast.get_source_segment(src, r) for r in node.value.elts})
        elif name != 'VARY':
            rest.append(text)
    return fn, rows, '\n'.join(rest)


_fn, _rows, _common = _split_scenes(open(scenes.__file__).read())


def scene_key(a):
    """source of this picture and everything it draws with, so adding a picture doesn't redraw the others"""
    which = 'BACKS' if a[0] == 'b' else 'PICS'
    row = _rows[which, getattr(scenes, which)[a[1]][0]]
    todo = re.findall(r'\b[bp]_\w+', row)
    got = {}
    while todo:
        f = todo.pop()
        if f in _fn and f not in got:
            got[f] = _fn[f]
            todo += re.findall(r'\b[bp]_\w+', _fn[f])
    t = ''.join(got[k] for k in sorted(got))
    drawn = sorted(set(re.findall(r"'(\w+)'", t)) & set(objs.OBJ))
    name = game.title + game.subtitle if 'logo(' in t else ''
    return repr((row, a[2])) + name + t + _common + _src['scene'] + ''.join(tiles.obj_key(o) for o in drawn)


def work(j):
    """render one picture, remembering the result until the code that draws it changes"""
    k, a = j
    if k in ('map', 'obj'):
        return draw(j)
    fn = os.path.join(
        objs.CACHE,
        'job_%s.pkl'
        % hashlib.sha1(
            (
                scene_key(a) if k == 'scene' else repr(j) + _src[dict(walk='people', port='people').get(k, 'model')]
            ).encode()
        ).hexdigest(),
    )
    if os.path.exists(fn):
        return pickle.load(open(fn, 'rb'))
    r = draw(j)
    pickle.dump(r, open(fn + str(os.getpid()), 'wb'))
    os.replace(fn + str(os.getpid()), fn)
    return r


def draw(j):
    k, a = j
    if k == 'model':
        return models.model_images(a)
    if k == 'faces':
        return face_poses(a)
    if k == 'torso':
        return models.torso_images()
    if k == 'walk':
        p = people.CAST[a]
        return [people.walker(p, f, ph) for f in (0, 1, 2) for ph in (0, 1, -1)]
    if k == 'port':
        n, e = a
        return people.portrait(people.CAST[n], e)
    if k == 'obj':
        return tiles.obj_img(a)
    if k == 'scene':
        return scenes.job(a)
    if k == 'map':
        return K.paint_job(a)


def cs(s):
    if isinstance(s, str):
        s = K.enc(K.clean(s))
    o = ''
    prev = False
    for b in s:
        if b in (34, 92):
            o += '\\' + chr(b)
            prev = False
        elif 32 <= b < 127:
            o += chr(b) if not (prev and chr(b) in '01234567') else '\\%03o' % b
            prev = False
        else:
            o += '\\%03o' % b
            prev = False
    return '"%s"' % o.replace('??', '?\\?')


def arr(f, decl, rows, per=1):
    f.write('const %s = {\n' % decl)
    for i in range(0, len(rows), per):
        f.write(' ' + ', '.join(str(x) for x in rows[i : i + per]) + ',\n')
    f.write('};\n')


def say(*a):  # details, with -v
    if '-v' in sys.argv:
        print(*a)


def main():
    t0 = time.time()
    enter = K.compile_all()
    tc = time.time() - t0
    print(
        'content: %d steps, %d scripts, %d maps, %d teams, %d shops, %d flags, %d words, %.0f KB text, %.0f KB code  (%.1fs)'
        % (
            len(K.STEPS),
            len([s for s in K.SCRIPTS if s[0] != '_']),
            len(K.MAPS),
            len(K.TEAMS),
            len(K.SHOPS),
            len(K.FLAGS),
            K.WORDS[0],
            len(K.TEXT) / 1024,
            len(K.CODE) / 1024,
            tc,
        )
    )
    for w in index.undocumented():
        K.err('docs/LANGUAGE.md says nothing about the word', w)
    index.write(K)
    if '--release' in sys.argv and not K.ERR:
        K.release()
    for k in K.saves_lost():
        K.err('saves of the released game would go wrong, because the order of the %s has changed.' % k, 'Put new ones after all the others, or give up old saves with: python3 tools/build.py --release')
    for w in K.WARN:
        print('  note:', w)
    for e in K.ERR:
        print('  ERROR:', e)
    if K.ERR:
        print(len(K.ERR), 'errors')
        sys.exit(1)
    if '--check' in sys.argv:
        return
    os.makedirs(GEN, exist_ok=True)
    os.makedirs(BLD, exist_ok=True)
    objs_needed = sorted({k[2:] for k in K.SPR if k[0] == 'o'})
    N = len(models.ROWS)
    ports = [
        (n, e)
        for k, _, src, _ in K.CASTL
        if src and src[0] == 'p' and '/' not in k
        for n in [src[2:]]
        for e in (K.EXPR if n in people.MAIN else ('open', 'happy', 'sad', 'shock'))
    ]
    named = sorted(
        {
            int(src[2:])
            for k, _, src, _ in K.CASTL
            if src and src[0] == 'm' and (k in K.COBS or k in ('cassius', 'ruffian', 'digby'))
        }
    )
    J = (
        [('model', i) for i in range(N)]
        + [('torso', 0)]
        + [('faces', i) for i in named]
        + [('walk', k[2:]) for k in K.SPR if k[0] == 'p']
        + [('port', p) for p in ports]
        + [('obj', o) for o in objs_needed]
        + [('scene', ('b', i, 0)) for i in range(len(scenes.BACKS))]
        + [('scene', ('p', i, v)) for i, v in scenes.pic_jobs()]
    )
    LAND = K.MAPS + [a[2] for a in K.ALTS]
    J += [('map', {k: m[k] for k in ('lay', 'rows', 'opt', 'let', 'name')}) for m in LAND]
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(tiles.obj_img, sorted({o[0] for m in LAND for o in m['lay'][5]} | {'gum'})))  # things first: maps are painted with them
        R = {}
        [R.__setitem__((k, a['name'] if k == 'map' else a), r) for (k, a), r in zip(J, ex.map(work, J, chunksize=2))]
    say('rendered %d jobs  (%.1fs)' % (len(J), time.time() - t0))
    D = open(os.path.join(GEN, 'data.c'), 'w')
    D.write('// Generated by tools/build.py - do not edit.\n#include "../data.h"\n')
    # ---- robots (8bpp, shared palette; tone = (index-1) % 6) ----
    TI = R[('torso', 0)]
    keys = ('head', 'arm00', 'arm01', 'arm10', 'arm11', 'legs0', 'legs1', 'icon')
    allim = [R[('model', i)][k] for i in range(N) for k in keys] + TI
    ramps = sorted({(int(v) - 1) // 6 for im in allim for v in np.unique(im) if v > 0})
    assert len(ramps) <= 39, len(ramps)
    new = {r: i for i, r in enumerate(ramps)}
    L = np.zeros(len(MASTER) + 1, np.uint8)
    for r in ramps:
        for t in range(6):
            L[1 + r * 6 + t] = 1 + new[r] * 6 + t
    mp = [(0, 0, 0)] + [tuple(MASTER[1 + r * 6 + t]) for r in ramps for t in range(6)]
    mp += [(0, 0, 0)] * (256 - len(mp))

    def img(im):
        ys, xs = np.nonzero(im.any(1))[0], np.nonzero(im.any(0))[0]
        if not len(ys):
            return '{0,0,0,0,0}'
        q = L[im[ys[0] : ys[-1] + 1, xs[0] : xs[-1] + 1]]
        return '{%d,%d,%d,%d,%d}' % (q.shape[1], q.shape[0], xs[0], ys[0], put(q.tobytes()))

    table = models.build_table()
    rows = []
    for i in range(N):
        o = R[('model', i)]
        t = table[i]
        rows.append(
            '{%s,%s,%s,%s,{{%s,%s},{%s,%s}},{%s,%s},%d,%d}'
            % (
                cs(t['name']),
                cs(t['animal']),
                cs(t['blurb']),
                *[img(o[k]) for k in keys[:7]],
                put(tile8(L[o['icon']])),
                K.SPRID['m:%d' % i],
            )
        )
    arr(D, 'Model models[]', rows)
    arr(D, 'Img torsos[]', [img(t) for t in TI])
    arr(D, 'u16 master_pal[256]', [c15(c) for c in mp], 16)
    say('robots: %d ramps, %d KB' % (len(ramps), len(BLOB) // 1024))
    arr(
        D,
        'Part parts[]',
        [
            '{%s,%d,%d,%d,%d,%d,%d,%d,%d,%d}'
            % (
                cs(p['name']),
                p['hp'],
                p['act'],
                p['pow'],
                p['acc'],
                p['wind'],
                p['rec'],
                p['uses'],
                p['tier'],
                p['price'],
            )
            for t in table
            for p in t['parts']
        ],
    )
    assert all(p[k] < 256 for t in table for p in t['parts'] for k in ('hp', 'pow', 'acc', 'wind', 'rec', 'uses'))
    arr(
        D,
        'Action actions[]',
        [
            '{%s,%s,%d,%d,%d,%d}' % (cs(a[9]), cs(a[10]), i, a[6 - 0] if False else a[6], a[8], a[7])
            for i, a in enumerate(models.ACT)
        ],
    )
    arr(D, 'char *const leg_names[]', [cs(x) for x in models.LEGT])
    arr(D, 'char *const leg_desc[]', [cs(x) for x in models.LEGD])
    arr(D, 'char *const terrain_names[]', [cs(x) for x in models.TERR])
    arr(D, 's8 terrain_fit[8][8]', ['{%s}' % ','.join(map(str, r)) for r in models.FIT])
    FL = {f['id']: i for i, f in enumerate(K.FLASHES)}
    FK = 'WAVE FREEZE TIDE MENDALL RUSH WALL LANCE'.split()
    arr(
        D,
        'Flash flashes[]',
        [
            '{%s,%s,%d,%d,%d}' % (cs(f['name']), cs(f['desc']), FK.index(f['kind'].upper()), f['cost'], f['pow'])
            for f in K.FLASHES
        ],
    )
    arr(
        D,
        'OpalKind opal_kinds[]',
        [
            '{%s,%s,%d,{%s},{%s},%d}'
            % (
                cs(o['name']),
                cs(o['desc']),
                o['gem'],
                ','.join(map(str, o['grow'])),
                ','.join(str(FL[x]) for x in o['flash']),
                o['temper'],
            )
            for o in K.OPALS
        ],
    )
    # ---- sprites + portraits ----
    pals = []
    sp = []

    def addpal(p):
        q = [c15(c) for c in p] + [0] * (16 - len(p))
        if q not in pals:
            pals.append(q)
        return pals.index(q)

    for k in K.SPR:
        if k[0] == 'm':
            fr = [R[('model', int(k[2:]))]['walk%d' % f] for f in range(9)]
            w, h = 32, 32
        elif k[0] == 'p':
            fr = R[('walk', k[2:])]
            w, h = 16, 32
        elif k[0] == 'i':
            fr = fx.toolbox(k == 'i:gold')
            sp.append('{%d,%d,16,16}' % (put(b''.join(tile4(f) for f in fr)), addpal(fx.ITPAL)))
            continue
        else:
            a = R[('obj', k[2:])]
            f = np.zeros((32, 16), np.int16)
            x = max(0, a.shape[1] // 2 - 8)
            b = a[-32:, x : x + 16]
            f[32 - b.shape[0] :, : b.shape[1]] = b
            fr = [f] * 9
            w, h = 16, 32
        q, p = reduce(fr)
        sp.append('{%d,%d,%d,%d}' % (put(b''.join(tile4(f) for f in q)), addpal(p), w, h))
    arr(D, 'Sprite sprites[]', sp)
    arr(D, 'u16 sprite_pals[][16]', ['{%s}' % ','.join(map(str, p)) for p in pals])
    done = {}
    rows = []
    for k, n, src, pitch in K.CASTL:
        if not src:
            rows.append('{%s,{0,0,0,0,0},0,%d}' % (cs(n), pitch))
            continue
        if src not in done:
            if src[0] == 'p':
                ims = [R.get(('port', (src[2:], e))) for e in K.EXPR]
            else:
                i = int(src[2:])
                ims = R[('faces', i)] if ('faces', i) in R else [R[('model', i)]['face']] + [None] * 4
            q, p = reduce([i for i in ims if i is not None])
            q = iter(q)
            done[src] = ([put(tile4(next(q))) if i is not None else 0 for i in ims], put(pal16(p)))
        f, p = done[src]
        rows.append('{%s,{%s},%d,%d}' % (cs(n), ','.join(map(str, f)), p, pitch))
    arr(D, 'Person cast[]', rows)
    say('people: %d KB' % (len(BLOB) // 1024))
    # ---- pictures ----
    bk = [R[('scene', ('b', i, 0))][3] for i in range(len(scenes.BACKS))]
    arr(D, 'Back backs[]', ['{%d,0,%d}' % (put(tile8(ix)), put(pal16(p, 224))) for ix, p in bk])
    arr(D, 'u8 back_terrain[]', [b[1] for b in scenes.BACKS], 32)
    base = []
    pr = []
    for i, v in scenes.pic_jobs():
        if v == 0:
            base.append(len(pr))
        ix, p = R[('scene', ('p', i, v))][3]
        pr.append('{%d,%d}' % (put(tile8(ix)), put(pal16(p, 224))))
    arr(D, 'Pic pics[]', pr)
    arr(D, 'u8 pic_base[]', base, 32)
    arr(D, 'u8 pic_vary[]', [int(n in scenes.VARY) for n, _ in scenes.PICS], 32)
    say('pictures: %d KB' % (len(BLOB) // 1024))
    d, tab, ids = fx.fx_build()
    a_fx, a_fxp, a_em, a_emp = put(d), put(pal16(fx.FXPAL)), put(fx.emotes()), put(pal16(fx.EMPAL))
    arr(D, 'Fx fxs[]', ['{%d,%d,%d,%d,%d}' % t for t in tab])
    W = fx.weather()
    arr(D, 'u32 weather_off[]', [put(w[0]) if w[0] else 0 for w in W], 16)
    arr(D, 'u16 weather_mix[]', [w[1] for w in W], 16)
    arr(D, 's8 weather_dx[]', [w[2] for w in W], 16)
    arr(D, 's8 weather_dy[]', [w[3] for w in W], 16)
    arr(D, 'u16 anim_cols[12]', [c15(c) for c in tiles.MASTER[tiles.ANIM0 : tiles.ANIM0 + 12]], 12)
    fw, fr = font.build()
    arr(D, 'u8 font_w[128]', fw, 32)
    arr(D, 'u8 font_r[128][9]', ['{%s}' % ','.join(map(str, r)) for r in fr], 4)
    # ---- audio ----
    S, I_, G, sn, sb = music.build()
    arr(
        D, 'Sample samples[]', ['{%d,%d,%d,%d}' % (put(s[0].tobytes() + bytes(4)), len(s[0]), s[1], s[2]) for s in S], 4
    )
    arr(D, 'Instr instrs[]', ['{%s}' % ','.join(map(str, i)) for i in I_])
    arr(D, 'Song songs[]', ['{%d,%d,{%s}}' % (t, len(tr), ','.join(str(put(x)) for x in tr)) for _, t, tr in G])
    arr(D, 'u32 note_inc[129]', [int(round(65536 * 2 ** ((n - 60) / 12))) for n in range(129)], 12)
    say('audio: %d KB' % (len(BLOB) // 1024))
    # ---- maps ----
    rows = []
    log = []
    unseen = []
    FLAGBIT = dict(home=1, nofollow=2, night=8, maze=32, moving=64)
    for mi, m in enumerate(LAND):
        r = R[('map', m['name'])]
        log.append((r['n'], m['name'], r['log']))
        ents = []
        ENT = ['NPC', 'SIGN', 'TRIG', 'ITEM', 'WARP', 'STRAY', 'BLOCK', 'LINK']
        o = m['opt']
        old = m.get('base')
        for e in m['ents']:
            ents.append(
                '{%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d}'
                % (
                    ENT.index(e['type']),
                    e['x'],
                    e['y'],
                    e['w'],
                    e['h'],
                    e['spr'],
                    e['dir'],
                    e['move'],
                    e['cid'],
                    K.SADDR[e['script']] if e['script'] else 0xFFFFFF,
                    e['a'],
                    e['b'],
                    e['c'],
                    e['d'],
                    e['e'],
                )
            )
        if not old:
            arr(D, 'Ent ents_%d[]' % mi, ents or ['{0}'])
        T = K.THEME[o['theme']]
        fl = (
            sum(FLAGBIT[f] for f in (o.get('flags') or '').split(',') if f)
            | (4 if not T['inside'] and o['theme'] not in ('undersea', 'snow') else 0)
            | (16 if not T['inside'] else 0)
        )
        ov = np.frombuffer(r['over'], '<u2').reshape(m['h'] * 2, m['w'] * 2) & 1023
        solid = [
            np.count_nonzero(
                np.unpackbits(np.frombuffer(r['tiles'][i * 32 : i * 32 + 32], np.uint8)).reshape(-1, 4).any(1)
            )
            for i in range(r['n'])
        ]
        for e in m['ents']:  # people and pickups must not stand hidden behind a roof or a tree
            if e['type'] in ('NPC', 'ITEM', 'STRAY') and e.get('mark') and '+_never' not in e['cond']:
                x, y = e['x'] * 2, e['y'] * 2
                c = sum(
                    solid[ov[b, a]]
                    for a in (x, x + 1)
                    for b in ((y - 1, y, y + 1) if y else (y, y + 1))
                    if b < m['h'] * 2
                )
                if c > (250 if T['inside'] else 170) and not e.get('behind'):
                    unseen.append('%s/%s is hidden behind scenery (%d%%)' % (m['name'], e['mark'], c * 100 // 384))
        rows.append(
            '{%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,0,ents_%d}'
            % (
                cs(m['title']),
                m['w'],
                m['h'],
                len(r['pal']),
                K.SONGID[o.get('music', 'road')],
                K.BACKID[o.get('bg', T['bg'])],
                K.WEATHER[o.get('weather', 'none')],
                fl,
                len(m['ents']),
                r['n'],
                put(r['tiles']),
                put(b''.join(pal16([tiles.MASTER[c] for c in p]) for p in r['pal'])),
                put(r['ground']),
                put(r['over']),
                put(m['lay'][4].tobytes()),
                put(r['anim']),
                K.MAPID[old['name']] if old else mi,
            )
        )
    assert len(rows) < 256
    arr(D, 'Map maps[]', rows)
    arr(
        D,
        'MapAlt map_alts[]',
        ['{%d,%d,%d}' % (a, b, len(K.MAPS) + i) for i, (a, b, _) in enumerate(K.ALTS)] or ['{255,255,0}'],
    )
    D.write('const int n_map_alts = %d;\n' % len(K.ALTS))
    if unseen:  # nothing has been written yet, so the last good build stays as it was
        sys.exit('ERROR: ' + '\nERROR: '.join(unseen) + '\nlook with: python3 tools/view.py out.png map/Marker')
    say('maps: %d KB; busiest: %s' % (len(BLOB) // 1024, sorted(log, reverse=True)[:4]))
    arr(D, 'u32 enter_scripts[]', [K.SADDR[enter[m['name']]] if m['name'] in enter else 0xFFFFFF for m in K.MAPS], 12)
    arr(D, 'Cond conds[]', ['{%d,%d,%d,%d}' % c for c in K.CONDS], 12)
    arr(D, 'u8 scripts[]', list(K.CODE), 40)
    arr(D, 'char texts[]', list(K.TEXT), 40)
    arr(
        D,
        'Step steps[]',
        [
            '{%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d}'
            % (
                cs(s['text']),
                s['chapter'],
                *(s.get('pos') or (255, 0, 0)),
                s['src'],
                s['nsrc'],
                s['light'],
                *(s.get('pos2') or (255, 0, 0)),
                s['nsrc2'],
                s['src2'],
            )
            for s in K.STEPS
        ],
    )
    arr(
        D,
        'Sub subs[]',
        ['{%d,%d,%d,%d,%d,%d,%d}' % (s['flag'], s['src'], s['step'], *s['pos'], s['nsrc']) for s in K.SUBS] or ['{0}'],
    )
    D.write('const int n_subs = %d;\n' % len(K.SUBS))
    wf, ws, wl, sr = K.ROUTE
    arr(D, 'Way ways[]', ['{%d,%d,%d,%d,%d,%d}' % w for w in ws], 16)
    arr(D, 'u16 way_first[]', wf, 24)
    arr(D, 'u16 way_links[]', wl or [0], 24)
    arr(D, 'u16 step_src[]', sr or [0], 24)
    arr(D, 'char *const chapter_names[]', [cs(c) for c in K.CHAPTERS])
    bal = json.load(open(BALANCE)) if os.path.exists(BALANCE) else {}  # written by tests/balance.py --tune
    arr(
        D,
        'Team teams[]',
        [
            '{%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,{%s},%s,%s}'
            % (
                cs(t['name']),
                K.CID.get(t['opt'].get('cast', '*'), 0),
                K.BACKID[t['opt'].get('bg', 'paddock')],
                K.SONGID[t['opt'].get('music', 'battle')],
                len(t['f']),
                int(t['opt'].get('ai', 1)),
                int(t['opt'].get('tune', 0)),
                int(t['opt'].get('might', 100)) * bal.get(t['id'], 100) // 100,
                int(t['opt'].get('you', -99)),
                int(t['opt'].get('money', 0)),
                ','.join('{%d,%d,{%s}}' % (f['opal'], f['lv'], ','.join(map(str, f['part']))) for f in t['f']),
                cs(t['lose']) if t['lose'] else '0',
                cs(t['hail']) if t['hail'] else '0',
            )
            for t in K.TEAMS
        ],
    )
    who = [(w, r) for r in K.RINGS for w in r['who']]
    arr(
        D,
        'RingWho ring_who[]',
        ['{%s,%s,%s,%d}' % (cs(q[0]), cs(q[1]), cs(q[2]), K.CID[c]) for (c, q, _), _ in who] or ['{0}'],
    )
    arr(
        D,
        'Ring rings[]',
        [
            '{%s,%d,%d,%d,%d,{%s},%d,%d}'
            % (
                cs(r['name']),
                K.BACKID[r['opt']['bg']],
                K.SONGID[r['opt'].get('music', 'show')],
                len(r['pool']),
                len(r['who']),
                ','.join(map(str, r['pool'])),
                r['prize'],
                [x[1] for x in who].index(r),
            )
            for r in K.RINGS
        ]
        or ['{0}'],
    )
    D.write('const int n_rings = %d;\n' % len(K.RINGS))
    shops = []
    for s in K.SHOPS:
        it = []
        for x in s['items']:
            it += (
                [K.part(x.replace('*', 'h'), s['ctx']) + i for i in range(4)]
                if x.endswith('.*')
                else [K.part(x, s['ctx'])]
            )
        assert len(it) <= 16, s['name']
        s['ids'] = it
        shops.append('{%s,%d,%d,{%s}}' % (cs(s['name']), len(it), s['chapter'], ','.join(map(str, it))))
    arr(D, 'Shop shops[]', shops or ['{0}'])
    D.write('const int n_shops = %d;\n' % len(shops))
    arr(D, 'char *const key_names[]', [cs(k[0]) for k in K.KEYS] or ['0'])
    arr(D, 'char *const key_desc[]', [cs(k[1]) for k in K.KEYS] or ['0'])
    arr(
        D,
        'Job jobs[]',
        [
            '{{%s},%d,%d,%d,%d,%d,%s,%s}' % (','.join(str(K.flag(x)) for x in a), K.flag(b), u, w, n, slow, cs(t), cs(d))
            for a, b, t, d, u, n, w, slow in K.JOBS
        ]
        or ['{{0}}'],
    )
    D.write('const int n_jobs = %d;\n' % len(K.JOBS))
    wh = []
    for i in range(N):
        w = []
        st = [
            m
            for t in K.TEAMS
            if 'cast' not in t['opt'] and any(f['part'][0] // 4 == i for f in t['f'])
            for m in t.get('maps', [])
        ]
        tr = [t['name'] for t in K.TEAMS if 'cast' in t['opt'] and any(p // 4 == i for f in t['f'] for p in f['part'])]
        sh = [s['name'] for s in K.SHOPS if any(p // 4 == i for p in s['ids'])]
        if st:
            w.append('Strays: ' + st[0])
        if sh:
            w.append('Shop: ' + sh[0])
        if tr and len(w) < 2:
            w.append('Seen with ' + tr[0])
        wh.append(cs('. '.join(w) or 'Nobody has seen one lately.'))
    arr(D, 'char *const model_where[]', wh)
    tp = []
    for n, at, fl, ctx in K.TRAVEL:
        p = K.where(at, ctx)
        tp += [p[0], p[1], p[2], p[3]]
    arr(D, 'u8 travel_pts[]', tp or [0], 16)
    arr(D, 'u16 travel_flag[]', [K.flag(t[2]) for t in K.TRAVEL] or [0], 16)
    arr(D, 'char *const travel_name[]', [cs(t[0]) for t in K.TRAVEL] or ['0'])
    cr = [
        ('@' + chr(65 + K.PICNAMES.index(c[1:].strip()))) if c[0] == '@' else c.replace('/', '\n') for c in K.CREDITS
    ] or ['THE END']
    arr(D, 'char *const credit_lines[]', [cs(c) for c in cr])
    D.write('const u16 n_credits = %d;\n' % len(cr))
    D.close()
    # ---- ids.h ----
    st = K.where(K.SCRIPTS['intro']['map'] + '/0', 'intro') if K.SCRIPTS['intro']['map'] else (0, 5, 5, 0)
    with open(os.path.join(GEN, 'ids.h'), 'w') as f:
        f.write('// Generated by tools/build.py - do not edit.\n#pragma once\n')
        d = dict(
            N_STEPS=len(K.STEPS),
            N_MAPS=len(K.MAPS),
            N_PARTS=N * 4,
            N_MODELS=N,
            N_KEYS=len(K.KEYS),
            N_TRAVEL=len(K.TRAVEL),
            N_TEAMS=len(K.TEAMS),
            N_SONGS=len(G),
            KEYFLAG=1,
            SAVE_MAGIC='0x%Xu' % int.from_bytes(game.save.encode(), 'little'),
            SAVE_VER=int(K.released().get('version', ['1'])[0]),
            OPAL_SHOW=K.OPALID['show'],
            OPAL_ACE=K.OPALID['ace'],
            START_MAP=st[0],
            START_X=st[1],
            START_Y=st[2],
            SCR_INTRO=K.SADDR['intro'],
            SCR_PARTNER_CHAT=K.SADDR['partner_chat'],
            PIC_TITLE=K.PICNAMES.index('title'),
            SFX_BASE=sb,
            FX_TILES=sum(t[2] * t[3] // 64 for t in tab),
            A_FX=a_fx,
            A_FXPAL=a_fxp,
            A_EMOTES=a_em,
            A_EMOTEPAL=a_emp,
            WHO_PARTNER=1,
            WHO_ME=2,
            WHO_TULLY_A=3,
            WHO_TULLY_B=4,
            WHO_CASSIUS=5,
            SPR_TULLY_A=0,
            SPR_TULLY_B=1,
            STEP_RAIN=K.STEPID.get('rain', 255),
            ASSET_BYTES=len(BLOB),
            T_HERO='"%s"' % game.hero,
            T_FIGHT='"%s"' % game.fight,
            T_COACH='"%s"' % game.coach,
        )
        # puzzle solutions for the test player
        o = [
            '{%d,%d,%s}'
            % (
                mi,
                len(m['opt']['order']),
                ','.join(str(next(i for i, e in enumerate(m['ents']) if e['mark'] == c)) for c in m['opt']['order']),
            )
            for mi, m in enumerate(K.MAPS)
            if 'order' in m['opt']
        ]
        d['AP_ORDERS'] = '{%s}' % ','.join(o or ['{255}'])
        for s in music.SONGS:
            d['MUS_' + s.name.upper()] = K.SONGID[s.name]
        for n in sn:
            d['SFX_' + n] = K.SFXID[n]
        for n, v in K.KEYID.items():
            d['KEY_' + n.upper()] = v
        for n in ('SASH', 'QUILT'):  # two prizes the test player looks out for; where they don't exist, nobody ever has them
            d.setdefault('KEY_' + n, K.flag('_never') - d['KEYFLAG'])
        for n, v in ids.items():
            d['FX_' + n] = v
        for n, v in d.items():
            f.write('#define %s %s\n' % (n, v))
        f.write('enum { %s };\n' % ', '.join('OP_' + o for o in K.OPS))
        f.write('enum { %s };\n' % ', '.join('AK_' + a[0] for a in models.ACT))
        f.write('enum { %s };\n' % ', '.join('FK_' + x for x in FK))
        f.write(
            'typedef struct { u8 shape, size, w, h; u16 tile; } Fx;\nextern const Fx fxs[]; extern const u32 weather_off[]; extern const u16 weather_mix[]; extern const s8 weather_dx[], weather_dy[]; extern const u16 anim_cols[12]; extern const u8 travel_pts[]; extern const u16 travel_flag[]; extern const char *const travel_name[]; extern const char *const credit_lines[]; extern const u16 n_credits; extern const char *const model_where[]; extern const u8 pic_base[], pic_vary[];\n'
        )
    while len(BLOB) % 4:
        BLOB.append(0)
    open(os.path.join(BLD, 'assets.bin'), 'wb').write(BLOB)
    print('assets %.2f MB, done in %.1fs' % (len(BLOB) / 1048576, time.time() - t0))


if __name__ == '__main__':
    main()
