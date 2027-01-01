#!/usr/bin/env python3
"""Plays the whole game by itself, several times at once, and says how each run ended.

  python3 tests/play.py [--story 1,2,3] [--explorer 1,2,3] [--ladder 1] [--shows 1] [--human 1,2] [--safe 1]

story      goes straight from one quest to the next
explorer   talks to everybody, opens every door, does every odd job
ladder     the explorer, and then everything in the Stoush Club
shows      wins all three ribbons at each of the town shows, and gets the prize for having the lot
human      story and explorer at the speed of somebody who reads: prints how long the game takes
safe       the story with memory checks (slower)

Each run has its own log in build/logs. Anything that did not get to the end, or any odd job nobody could finish, is a failure."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = dict(
    story=({}, 700000),
    explorer=({'AP_CURIOUS': '1', 'AP_LOG': '1'}, 1200000),
    ladder=({'AP_CURIOUS': '1', 'AP_LADDER': '1'}, 2400000),
    human=({'AP_HUMAN': '1'}, 9000000),
    human_explorer=({'AP_HUMAN': '1', 'AP_CURIOUS': '1'}, 9000000),
    safe=({}, 700000),
)


def shows():
    """one kind of run for each town show: in front of its steward, with every ribbon but the ones to be had there"""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import contextlib, io
    import content as K

    with contextlib.redirect_stdout(io.StringIO()):
        K.compile_all()
    names = [r['id'] for r in K.RINGS]
    for m in K.MAPS:
        for e in m['ents']:
            r = (e.get('script') or '')[3:] if str(e.get('script')).startswith('rg_') else None
            if r in names:
                i = names.index(r)
                KINDS['show ' + r] = (
                    {
                        'AP_SHOW': str(i + 1),
                        'GAME_RIB': ','.join('0' if k == i else '3' for k in range(len(names))),
                        'GAME_START': '%d,%d,%d,%d,40' % (K.MAPID[m['name']], e['x'], e['y'] + 1, K.STEPID['pg_final']),
                    },
                    400000,
                )
    return ['show ' + n for n in names]


def run(job):
    kind, seed, exe = job
    env, frames = KINDS[kind]
    log = os.path.join(ROOT, 'build', 'logs', '%s%s.log' % (kind, seed))
    with open(log, 'w') as f:
        try:
            code = subprocess.run([exe, str(frames)], cwd=ROOT, env=dict(os.environ, AP_SEED=seed, **env), stdout=f, stderr=subprocess.STDOUT, timeout=900).returncode
        except subprocess.TimeoutExpired:
            code = 'no end in 15 minutes'
    t = open(log, errors='replace').read()
    last = re.findall(r'^.*(?:DONE|HUMAN).*$', t, re.M)
    stuck = re.findall(r'^.*STUCK.*$', t, re.M)
    fault = re.findall(r'^.*(?:runtime error|ERROR: Address).*$', t, re.M)
    ok = code == 0 and bool(last) and not stuck and not fault
    what = '; '.join(stuck[:3] + fault[:2] + last[-1:]) or 'nothing reached the end'
    return ok, '%-5s %s %s: %s%s' % ('ok' if ok else 'FAIL', kind, seed, what, '' if code == 0 else ' (code %s)' % code)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('story', 'explorer', 'ladder', 'shows', 'human', 'safe'):
        p.add_argument('--' + k, default='')
    a = vars(p.parse_args())
    if not any(a.values()):
        a.update(story='1,2', explorer='1,2')
    want = ['build/autosan'] * bool(a['safe']) + ['build/auto'] * any(v for k, v in a.items() if k != 'safe')
    subprocess.run(['make', '-s', '-j4', *want], cwd=ROOT, check=True)
    os.makedirs(os.path.join(ROOT, 'build', 'logs'), exist_ok=True)
    with tempfile.TemporaryDirectory() as d:  # play a copy, so that the next build can start before this is over
        exe = {w: shutil.copy(os.path.join(ROOT, w), d) for w in want}
        jobs = []
        each = shows() if a['shows'] else []
        for k, v in a.items():
            for s in filter(None, v.split(',')):
                for kind in each if k == 'shows' else [k]:
                    jobs += [(kind, s, exe['build/autosan' if k == 'safe' else 'build/auto'])]
                if k == 'human':
                    jobs += [('human_explorer', s, exe['build/auto'])]
        with ThreadPoolExecutor(os.cpu_count()) as ex:
            res = []
            for ok, line in ex.map(run, jobs):
                print(line, flush=True)
                res.append(ok)
    sys.exit(0 if all(res) else 1)


if __name__ == '__main__':
    main()
