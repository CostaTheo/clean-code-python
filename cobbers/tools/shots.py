#!/usr/bin/env python3
"""Any moments of the game as one contact sheet, without touching a button.

  python3 tools/shots.py out.png [-c columns] [-f flag,flag] "where | keys | when" ["where | keys | when" ...]

where  map,x,y or map/Marker, then if you like ,step,level,partner    (the last story step and level 40 if left out)
keys   play            the self-player takes over, and goes after the first open odd job
       a24             tap A every 24 frames
       u22 d22 l22 r22 one step up, down, left or right, then tap A every 22 frames
       60:80,63:0      frame:keys in hex - A 1, B 2, SELECT 4, START 8, RIGHT 10, LEFT 20, UP 40, DOWN 80, RB 100, LB 200
when   8@60+120        eight pictures from frame 60 on, 120 frames apart - or a list: 60,90,400

  python3 tools/shots.py s.png "port_s/8 | u22 | 12@80+150" "mj_town,20,22 | play | 20@100+200" -f mj0
"""

import argparse
import contextlib
import glob
import io
import os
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
    step = p[0] if p else 'pg_final'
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
    a.add_argument('-f', default='')
    a = a.parse_args()
    jobs = [[x.strip() for x in s.split('|')] for s in a.scenes]
    for t in sorted({'build/auto' if j[1] == 'play' else 'build/pc' for j in jobs}):
        subprocess.run(['make', '-s', t], cwd=ROOT, check=True)  # never look at an old build
    with contextlib.redirect_stdout(io.StringIO()):
        K.compile_all()
    runs = []
    for where, keys, when in jobs:
        if '@' in when:
            n, r = when.split('@')
            b, e = map(int, r.split('+'))
            when = [b + e * i for i in range(int(n))]
        else:
            when = [int(x) for x in when.split(',')]
        d = tempfile.mkdtemp()
        end = when[-1] + 2
        env = dict(os.environ, GAME_START=start(where), GAME_SHOTS=','.join(map(str, when)), GAME_OUT=d)
        env['GAME_FLAGS'] = ','.join(str(K.flag(f)) for f in a.f.split(',') if f)
        if keys == 'play':
            env.update(AP_JOBS='1', AP_SEED='1')
        else:
            env['GAME_KEYS'] = taps('u' + keys[1:] if '/' in where and keys[0] == 'a' else keys, end)  # face the marker
        exe = 'build/auto' if keys == 'play' else 'build/pc'
        runs.append((where, d, subprocess.Popen([exe, str(end)], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')))
    cells = []
    for where, d, p in runs:
        out = p.communicate()[0]
        got = sorted(glob.glob(d + '/*.ppm'))
        bad = [x for x in out.splitlines() if 'rror' in x or 'STUCK' in x]
        print('%s: %d pictures%s' % (where, len(got), '' if p.returncode in (0, 3) else ', stopped with code %d' % p.returncode), *bad[:4])
        cells += [(where, f) for f in got] + [None] * (-len(got) % a.c)
    sheet = Image.new('RGB', (a.c * 484, (len(cells) + a.c - 1) // a.c * 334), (255, 0, 255))
    d = ImageDraw.Draw(sheet)
    for i, c in enumerate(cells):
        if c:
            x, y = i % a.c * 484, i // a.c * 334
            sheet.paste(Image.open(c[1]).resize((480, 320), 0), (x, y))
            d.text((x + 4, y + 321), '%s  frame %s' % (c[0], ''.join(filter(str.isdigit, os.path.basename(c[1])))), fill=(0, 0, 0))
    sheet.save(a.out)


if __name__ == '__main__':
    main()
