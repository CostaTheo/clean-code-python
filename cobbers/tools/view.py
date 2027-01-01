"""Whole maps in one picture, with the people and things that stand on them - the quickest way to check a new map.

  python3 tools/view.py out.png [-s step] [-f flag,flag] [-z 1] [-n] map [map/Marker ...]

A map with a marker shows only the part around that marker, twice the size.
-s  the story step to show (people come and go); -f  flags that are set; -n  write marker letters next to everybody."""

import argparse
import contextlib
import io
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

import build
import content as K
import models
import tiles

MASTER = np.array([tuple(c)[:3] for c in build.MASTER] + [(0, 0, 0)] * 8, np.uint8)


def look(spr):
    """one picture (palette numbers, 0 = nothing) of a sprite key, and where its feet are"""
    if spr[0] == 'p':
        return people_img(spr[2:])
    if spr[0] == 'o':
        return tiles.obj_img(spr[2:])
    if spr[0] == 'm':
        return build.work(('model', int(spr[2:])))['walk0']
    return None


def people_img(n):
    return build.work(('walk', n))[0]


def job(a):
    m, ents, near = a
    r = K.paint_job(m)
    b = np.frombuffer(r['tiles'], np.uint8).reshape(-1, 8, 4)
    tl = np.stack([b & 15, b >> 4], -1).reshape(-1, 8, 8)
    h, w = m['lay'][1].shape
    k = 2 * w * (2 if 'x2' in m['opt'] else 1)
    lay = [np.frombuffer(r[n], np.uint16).reshape(-1, k) for n in ('ground', 'over')]
    im = Image.fromarray(tiles.unpack(tl, r['pal'], lay[:1]))
    top = Image.fromarray(tiles.unpack(tl, r['pal'], lay))
    hides = np.concatenate([np.concatenate(list(r), 1) for r in flipped(tl, lay[1])], 0) > 0
    marks = []
    for e in sorted(ents, key=lambda e: e[1]):
        x, y, spr, mark = e
        s = look(spr) if spr else None
        if s is not None:
            s = s[0] if isinstance(s, (tuple, list)) else s
            rgb = Image.fromarray(MASTER[s])
            mask = Image.fromarray(((s > 0) * 255).astype(np.uint8))
            im.paste(rgb, (x * 16 + 8 - s.shape[1] // 2, y * 16 + 15 - s.shape[0]), mask)
        if mark:
            marks.append((x * 16, y * 16, mark))
    im.paste(top, (0, 0), Image.fromarray((hides * 255).astype(np.uint8)))  # roofs and tree crowns go over people
    d = ImageDraw.Draw(im)
    for x, y, mark in marks:
        d.rectangle((x + 5, y + 4, x + 11, y + 14), fill=(0, 0, 0))
        d.text((x + 6, y + 3), mark, fill=(255, 255, 0))
    if near:
        x, y = near[0] * 16 + 8, near[1] * 16 + 8
        im = im.crop((x - 120, y - 80, x + 120, y + 80)).resize((480, 320), 0)
    return im


def flipped(tl, cells):
    t = tl[cells & 1023]
    t = np.where((cells & 1024)[..., None, None] > 0, t[..., ::-1], t)
    return np.where((cells & 2048)[..., None, None] > 0, t[..., ::-1, :], t)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out')
    p.add_argument('maps', nargs='+')
    p.add_argument('-s', default='pg_final')
    p.add_argument('-f', default='')
    p.add_argument('-z', type=int, default=1)
    p.add_argument('-n', action='store_true')
    o = p.parse_args()
    with contextlib.redirect_stdout(io.StringIO()):
        K.compile_all()
    on = {K.flag(f) for f in o.f.split(',') if f}
    st = K.STEPID[o.s]
    jobs = []
    sprname = {v: k for k, v in K.SPRID.items()}
    for n in o.maps:
        n, _, mark = n.partition('/')
        m = K.MAPS[K.MAPID[n]]
        vers = [v for a, v in m['vers'] if a is None or a <= st] if 'vers' in m else [m]
        src = vers[-1] if vers else m
        ents = []
        for e in m['ents']:
            lo, hi, a, b = K.CONDS[e['cid']]
            if not lo <= st <= hi or (a and a not in on) or b in on and b:
                continue
            if e['type'] in ('NPC', 'ITEM', 'STRAY') and '+_never' not in e['cond'] and not e.get('hidden'):
                ents.append((e['x'], e['y'], sprname.get(e['spr']), e['mark'] if o.n else ''))
            elif o.n and e['type'] in ('WARP', 'TRIG', 'LINK', 'SIGN', 'BLOCK'):
                ents.append((e['x'], e['y'], None, e['mark']))
        src = dict(src)
        src.setdefault('name', n)
        jobs.append(({k: src[k] for k in ('lay', 'rows', 'opt', 'let', 'name')}, ents, K.where(n + '/' + mark, 'view')[1:3] if mark else None))
    with ProcessPoolExecutor(4) as ex:
        ims = list(ex.map(job, jobs))
    w = max(i.width for i in ims)
    x = y = h = 0
    pos = []
    for i in ims:  # shelves
        if x and x + i.width > max(w, 1100):
            x, y, h = 0, y + h + 8, 0
        pos.append((x, y))
        x, h = x + i.width + 8, max(h, i.height)
    sh = Image.new('RGB', (max(a + i.width for (a, _), i in zip(pos, ims)), y + h), (255, 0, 255))
    for q, i in zip(pos, ims):
        sh.paste(i, q)
    sh.resize((sh.width * o.z, sh.height * o.z), 0).save(o.out)
    print(o.out, sh.size)


if __name__ == '__main__':
    main()
