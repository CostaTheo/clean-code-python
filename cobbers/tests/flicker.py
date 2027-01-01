#!/usr/bin/env python3
"""Measures flashing while the game plays itself at a person's pace, at every battle speed, with "Reduce flashing" on and off.

  python3 tests/flicker.py [--seed N]           the first two and a half chapters, six ways (about a minute)
  python3 tests/flicker.py --whole [--seed N]   whole games to the end, and somebody who does everything (about three minutes)

The limit is the W3C's: in any second, no more than a quarter of a 10 degree view may flash more than three times
(https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html, details in src/plat_pc.c).
Every frame is measured; the games are cut into slices that are measured side by side. To look at a bad moment:

  python3 tools/shots.py out.png -c 10 "run | AP_SEED=1 AP_HUMAN=1 AP_SPEED=2 AP_BRIGHT=1 | 812114-60/3"
  AP_SEED=1 AP_HUMAN=1 AP_SPEED=2 AP_BRIGHT=1 GAME_FLICKER=812000-812200-map build/auto 812200"""

import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLICE = 120000
SPEED = ('1x', '2x', '4x')


def play(way, seed, frames, part=''):
    speed, bright, busy = way
    e = dict(os.environ, AP_HUMAN='1', AP_SEED=str(seed), AP_SPEED=str(speed), GAME_FLICKER=part)
    e.update(dict(AP_BRIGHT='1') if bright else {}, **(dict(AP_CURIOUS='1', AP_JOBS='1') if busy else {}))
    p = subprocess.run(['build/auto', str(frames)], cwd=ROOT, env=e, capture_output=True, text=True, errors='replace')
    return p.returncode, p.stdout


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--seed', type=int, default=1)
    a.add_argument('--whole', action='store_true')
    a = a.parse_args()
    if subprocess.run(['make', '-s', 'build/auto'], cwd=ROOT).returncode:
        sys.exit('it does not build: see above')
    ways = [(2, 1, 0), (2, 0, 0), (1, 1, 0), (1, 0, 0), (0, 1, 0), (0, 0, 0)] + [(2, 1, 1)] * a.whole
    limit = 9000000 if a.whole else 240000
    bad = 0
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        first = list(ex.map(lambda w: play(w, a.seed, limit), ways))  # no measuring: how long is it, how many fights?
        jobs = []
        for w, (code, out) in zip(ways, first):
            n = int(re.findall(r'^(\d+) frames', out, re.M)[-1])
            jobs += [(w, n, f) for f in range(0, n, SLICE)]  # slices start a second early, to have something to compare with
        found = {w: set() for w in ways}
        for (w, _, f), (_, out) in zip(jobs, ex.map(lambda j: play(j[0], a.seed, min(j[1], j[2] + SLICE), '%d-%d' % (max(j[2] - 90, 0), j[2] + SLICE)), jobs)):
            found[w] |= {(int(c), int(at), k, int(m), int(s)) for c, at, k, m, s in re.findall(r'FLICKER (\d+) (\d+) (\w+) (\d+) (\d+)', out)}
    for w, (code, out) in zip(ways, first):
        n, fights = re.findall(r'^(\d+) frames', out, re.M)[-1], len(re.findall(r'^(?:WIN|LOSS) ', out, re.M))
        wrong = bool(found[w]) or a.whole and code != 0
        bad += wrong
        what = '%s, Reduce flashing %-3s%s' % (SPEED[w[0]], 'off' if w[1] else 'on', ', doing everything' if w[2] else '')
        print('%-4s %s: %d spells of fast flashing in %s frames and %d fights%s' % ('FAIL' if wrong else 'ok', what, len(found[w]), n, fights, '' if code == 0 or not a.whole else ', never finished'))
        for c, at, k, m, s in sorted(found[w], reverse=True)[:6]:
            print('       %3d cells (%s) at frame %d, map %d, step %d' % (c, k, at, m, s))
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
