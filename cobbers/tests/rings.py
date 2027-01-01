#!/usr/bin/env python3
"""How hard are the town shows? Plays the story and stops at the start of each chapter to fight every show hundreds of times.

  python3 tests/rings.py [seeds]      prints the share of rounds won by Novice, Open and Champion entrants, chapter by chapter
Wanted: Novice over 85%, Open 70-90%, Champion 45-80% of rounds (three in a row make a ribbon)."""

import collections
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def play(job):
    style, seed = job
    env = dict(os.environ, AP_RINGS='1', AP_CURIOUS=str(style), AP_SEED=str(seed))
    return job, subprocess.run(['build/auto', '700000'], cwd=ROOT, env=env, capture_output=True, text=True, errors='replace').stdout


def main():
    if subprocess.run(['make', '-s', 'build/auto'], cwd=ROOT).returncode:
        sys.exit('it does not build: see above')
    jobs = [(c, s) for s in range(1, int((sys.argv[1:] or ['2'])[0]) + 1) for c in (0, 1)]
    t = collections.defaultdict(lambda: collections.defaultdict(list))
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        for (style, _), out in ex.map(play, jobs):
            for m in re.finditer(r'RINGS chapter (\d+) lv (\d+) rank (\d): (\d+)%', out):
                t[int(m[1])][style, int(m[3])].append((int(m[2]), int(m[4])))
    print('chapter   story: level  novice open champion     explorer: level  novice open champion')
    for c in sorted(t):
        if c > 1:
            a = lambda k, i: sum(x[i] for x in t[c][k]) // max(1, len(t[c][k]))
            print('%7d %13d %7d %4d %8d %20d %7d %4d %8d' % (c, a((0, 0), 0), a((0, 0), 1), a((0, 1), 1), a((0, 2), 1), a((1, 0), 0), a((1, 0), 1), a((1, 1), 1), a((1, 2), 1)))


if __name__ == '__main__':
    main()
