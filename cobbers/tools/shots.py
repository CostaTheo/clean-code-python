#!/usr/bin/env python3
"""Any moments of the game as one contact sheet, without touching a button.

  python3 tools/shots.py out.png [-c columns] [-p] [-f flag,flag] "where" ["where | keys" "where | keys | when" ...]

where  map,x,y or map/Marker, then if you like ,step,level,partner    (the last story step and level 40 if left out;
       level 0 is the beginning, without a partner)
       title           switch the game on
       run             the self-player's whole game, for looking at a frame that a test complained about
keys   play            the self-player takes over, and goes after the first open odd job
       a24             tap A every 24 frames
       u22 d22 l22 r22 one step up, down, left or right, then tap A every 22 frames
       60:80,63:0      frame:keys in hex - A 1, B 2, SELECT 4, START 8, RIGHT 10, LEFT 20, UP 40, DOWN 80, RB 100, LB 200
       AP_SEED=2 AP_HUMAN=1    with run: how it plays (see src/autopilot.c)
when   8@60+120        eight pictures from frame 60 on, 120 frames apart - or a list: 60,90,400
       9000-60/4       every 4th of the 60 frames up to frame 9000
Without keys it's one picture of the place; without a when, four pictures in the first six seconds.

-p     for showing to people: no captions, and double-size pixels
  python3 tools/shots.py s.png "port_s/8 | u22 | 12@80+150" "mj_town,20,22 | play | 20@100+200" -f mj0
  python3 tools/shots.py s.png -c 16 "run | AP_SEED=1 AP_HUMAN=1 AP_BRIGHT=1 | 594968-60/4"
"""

import argparse
import contextlib
import glob
import io
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

import content as K

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = dict(u='40', d='80', l='20', r='10')


def start(where):
    p = [x.strip() for x in where.split(',')]
    if '/' in p[0]:
        m, x, y = K.where(p[0], 'shots')[:3]
        if K.ERR:
            sys.exit('no such place: ' + p[0])
        y += 1  # stand in front of it
        p = p[1:]
    else:
        m, x, y = K.MAPID[p[0]], int(p[1]), int(p[2])
        p = p[3:]
    step = p[0] if p else str(K.STEPID.get('pg_final', len(K.STEPS) - 1))
    step = int(step) if step.isdigit() else K.STEPID[step]
    return ','.join(map(str, [m, x, y, step] + (p[1:] or ['40'])))


def taps(keys, end):
    if keys[0] in 'audlr' and ':' not in keys:
        t = ','.join('%d:1,%d:0' % (f, f + 3) for f in range(70, end, int(keys[1:] or 24)))
        return t if keys[0] == 'a' else '50:%s,56:0,%s' % (STEP[keys[0]], t)
    return keys


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('out')
    a.add_argument('scenes', nargs='+')
    a.add_argument('-c', type=int, default=5)
    a.add_argument('-p', action='store_true')
    a.add_argument('-f', default='')
    a = a.parse_args()
    jobs = [([x.strip() for x in s.split('|')] + ['', ''])[:3] for s in a.scenes]
    for t in sorted({'build/auto' if j[0] == 'run' or j[1] == 'play' else 'build/pc' for j in jobs}):
        if subprocess.run(['make', '-s', t], cwd=ROOT).returncode:  # never look at an old build
            sys.exit('it does not build: see above')
    with contextlib.redirect_stdout(io.StringIO()):
        K.compile_all()
    runs = []
    single = True
    for where, keys, when in jobs:
        when = when or ('4@60+90' if keys else '200' if where == 'title' else '60')
        keys = keys or ('50:40,56:0' if '/' in where else '50:0')  # only turn to face the marker
        if '-' in when:
            b, back, e = map(int, re.split('[-/]', when))
            when = list(range(b - back, b + 1, e))
        elif '@' in when:
            n, r = when.split('@')
            b, e = map(int, r.split('+'))
            when = [b + e * i for i in range(int(n))]
        else:
            when = [int(x) for x in when.split(',')]
        single &= len(when) == 1
        d = tempfile.mkdtemp()
        end = when[-1] + 2
        env = dict(os.environ, GAME_START='' if where in ('title', 'run') else start(where), GAME_SHOTS=','.join(map(str, when)), GAME_OUT=d)
        env['GAME_FLAGS'] = ','.join(str(K.flag(f)) for f in a.f.split(',') if f)
        if where == 'run':
            env.update(x.split('=') for x in keys.split())
        elif keys == 'play':
            env.update(AP_JOBS='1', AP_SEED='1')
        else:
            env['GAME_KEYS'] = taps('u' + keys[1:] if '/' in where and keys[0] == 'a' else keys, end)  # face the marker
        exe = 'build/auto' if where == 'run' or keys == 'play' else 'build/pc'
        runs.append((where, d, subprocess.Popen([exe, str(end)], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')))
    cells = []
    for where, d, p in runs:
        out = p.communicate()[0]
        got = sorted(glob.glob(d + '/*.ppm'))
        bad = [x for x in out.splitlines() if 'rror' in x or 'STUCK' in x]
        print('%s: %d pictures%s' % (where, len(got), '' if p.returncode in (0, 3) else ', stopped with code %d' % p.returncode), *bad[:4])
        cells += [(where, f) for f in got] + [None] * (0 if a.p or single else -len(got) % a.c)  # each scene starts a row
    rows = (len(cells) + a.c - 1) // a.c
    if a.p:
        sheet = Image.new('RGB', (a.c * 496 - 16, rows * 336 - 16), (17, 24, 39))
        for i, c in enumerate(cells):
            sheet.paste(Image.open(c[1]).resize((480, 320), 0), (i % a.c * 496, i // a.c * 336))
        return sheet.quantize(255, dither=0).save(a.out, optimize=True)
    sheet = Image.new('RGB', (a.c * 484, rows * 334), (255, 0, 255))
    d = ImageDraw.Draw(sheet)
    for i, c in enumerate(cells):
        if c:
            x, y = i % a.c * 484, i // a.c * 334
            sheet.paste(Image.open(c[1]).resize((480, 320), 0), (x, y))
            d.text((x + 4, y + 321), '%s  frame %s' % (c[0], ''.join(filter(str.isdigit, os.path.basename(c[1])))), fill=(0, 0, 0))
    sheet.save(a.out)


if __name__ == '__main__':
    main()
