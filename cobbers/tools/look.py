#!/usr/bin/env python3
"""See anything by its name: people, robots, things, ground, pictures, backdrops. The names are in docs/NAMES.md.

  python3 tools/look.py out.png mum mum:angry cassius bigtap rain river grass

A name that means several things shows all of them. People: portrait and walking; robots: portrait, standing, walking."""

import contextlib
import io
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

import build
import content as K
import models
import objs
import people
import scenes
import tiles

PAL = np.array([tuple(c)[:3] for c in build.MASTER], np.uint8)


def over(*layers):
    a = np.zeros_like(layers[0])
    for l in layers:
        a = np.where(l > 0, l, a)
    return a


def paint(im, pal=PAL, back=(120, 168, 96)):
    a = pal[im % len(pal)][..., :3].copy()
    if back:
        a[im <= 0] = back
    return Image.fromarray(a.astype(np.uint8))


def find(arg):
    """every picture with this name: (what it is, image)"""
    n, _, face = arg.lower().partition(':')
    r = []
    if n in people.CAST:
        r.append(('%s %s' % (n, face or 'open'), paint(build.work(('port', (n, face or 'open'))))))
        r.append(('walking', paint(np.hstack([build.work(('walk', n))[i] for i in (0, 3, 6)]))))
    keys = [x[0].lower() for x in models.ROWS]
    if n in keys:
        d = build.work(('model', keys.index(n)))
        r.append((n, paint(d['face'])))
        r.append(('in a stoush', paint(over(d['arm10'], d['legs0'], d['head'], d['arm00']))))
        r.append(('walking', paint(np.hstack([d['walk%d' % i] for i in (0, 3, 6)]))))
    if n in objs.OBJ:
        r.append((n + ' (thing)', paint(tiles.obj_img(n))))
    if n in tiles.TEX:
        r.append((n + ' (ground)', paint(np.tile(tiles.TEX[n], (2, 2))[:64, :64], back=None)))
    for kind, names, word in (('p', [p[0] for p in scenes.PICS], 'picture'), ('b', [b[0] for b in scenes.BACKS], 'backdrop')):
        if n in names:
            im, pal = build.work(('scene', (kind, names.index(n), 2 if kind == 'p' else 0)))[3]
            r.append(('%s (%s)' % (n, word), paint(im, np.array(pal, np.uint8), None)))
    return r or [(n + '?', Image.new('RGB', (64, 64), (200, 0, 0)))]


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    with contextlib.redirect_stdout(io.StringIO()):
        K.compile_all()
    with ProcessPoolExecutor() as ex:
        cells = [c for r in ex.map(find, sys.argv[2:]) for c in r]
    spots, x, y, tall = [], 0, 0, 0
    for n, im in cells:
        im = im.resize((im.width * 2, im.height * 2), 0)
        w = max(im.width, 90) + 6
        if x and x + w > 1480:
            x, y, tall = 0, y + tall + 20, 0
        spots.append((x, y, n, im))
        x, tall = x + w, max(tall, im.height)
    sheet = Image.new('RGB', (max(s[0] + max(s[3].width, 90) for s in spots), y + tall + 18), (24, 28, 40))
    d = ImageDraw.Draw(sheet)
    for x, y, n, im in spots:
        sheet.paste(im, (x, y))
        d.text((x + 2, y + im.height + 2), n, fill=(255, 255, 255))
    sheet.save(sys.argv[1])
    print(sheet.size, ', '.join(s[2] for s in spots))


if __name__ == '__main__':
    main()
