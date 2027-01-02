#!/usr/bin/env python3
"""Plays the whole game by itself, several times at once, and says how each run ended.

  python3 tests/play.py [--story 1,2,3] [--explorer 1,2,3] [--ladder 1] [--shows 1] [--human 1,2] [--safe 1] [--unseen]

story      goes straight from one quest to the next
explorer   talks to everybody, opens every door, does every odd job
ladder     the explorer, and then everything in the Stoush Club
shows      wins all three ribbons at each of the town shows, and gets the prize for having the lot
human      story and explorer at the speed of somebody who reads: prints how long the game takes
safe       the story with memory checks (slower)

Each run has its own log in build/logs. Anything that did not get to the end, or any odd job nobody could finish, is a failure.
So is a scene that walks somebody into a wall, a table or a person, or that lets somebody appear or vanish in plain sight.
--unseen also lists who talks while they're on the map but off the screen: some of that is meant (a voice on the phone)."""

import argparse
import bisect
import collections
import contextlib
import glob
import io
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


def compiled():
    """the story as the compiler sees it: for turning numbers into names"""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import content as K

    if not K.MAPS:
        with contextlib.redirect_stdout(io.StringIO()):
            K.compile_all()
    return K


def staging(logs):
    """what the self-player saw go wrong in scenes: a line for each fault, and one for each speaker out of sight"""
    bad, far = collections.Counter(), collections.Counter()
    for log in logs:
        for l in set(re.findall(r'^(?:STAGE|SAID) .*$', open(log, errors='replace').read(), re.M)):
            (bad if l[1] == 'T' else far)[l] += 1
    if not bad and not far:
        return [], []
    K = compiled()
    at = sorted((a, n) for n, a in K.SADDR.items())
    name = lambda a: at[bisect.bisect_right(at, (int(a), '~')) - 1][1]
    rows, away = collections.Counter(), collections.Counter()
    for l, n in bad.items():
        _, a, m, e, x, y, how = l.split(' ', 6)
        M = K.MAPS[int(m)]
        who = {'255': 'you', '254': 'your partner'}.get(e) or '%s (%s)' % (M['ents'][int(e)]['mark'], M['ents'][int(e)].get('who'))
        rows['%s on %s: %s %s at %s,%s' % (name(a), M['name'], who, how, x, y)] += n
    for l, n in far.items():
        _, a, m, who, *here = l.split()
        M, who = K.MAPS[int(m)], K.CASTL[int(who)][0].split('/')[0]
        mine = [h[-1] for h in here if M['ents'][int(h[:-1])].get('who') == who]
        if mine and '+' not in mine:
            away['%s on %s: %s' % (name(a), M['name'], who)] += n
    return ['%s  (%d games)' % r for r in sorted(rows.items())], sorted(away)


def shows():
    """one kind of run for each town show: in front of its steward, with every ribbon but the ones to be had there"""
    K = compiled()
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
                        'GAME_START': '%d,%d,%d,%d,40' % (K.MAPID[m['name']], e['x'], e['y'] + 1, K.STEPID.get('pg_final', len(K.STEPS) - 1)),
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
    said = [l for l in t.splitlines() if l.startswith('t=')]
    what = '; '.join(stuck[:3] + fault[:2] + last[-1:]) or "didn't reach the end; last seen at: " + ''.join(said[-1:])[:160]
    return ok, '%-5s %s %s: %s%s' % ('ok' if ok else 'FAIL', kind, seed, what, '' if code == 0 else ' (code %s)' % code)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('story', 'explorer', 'ladder', 'shows', 'human', 'safe'):
        p.add_argument('--' + k, default='')
    p.add_argument('--unseen', action='store_true')
    a = vars(p.parse_args())
    unseen = a.pop('unseen')
    if unseen:
        os.environ['AP_STAGE'] = '1'
    if not any(a.values()):
        a.update(story='1,2', explorer='1,2')
    if a['ladder'] and not any(re.search('^key sash ', open(f).read(), re.M) for f in glob.glob(os.path.join(ROOT, 'story', '*.txt'))):
        print('      there is no ladder in this game')
        a['ladder'] = ''
    want = ['build/autosan'] * bool(a['safe']) + ['build/auto'] * any(v for k, v in a.items() if k != 'safe')
    if subprocess.run(['make', '-s', '-j4', *want], cwd=ROOT).returncode:
        sys.exit('it does not build: see above')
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
    bad, away = staging([os.path.join(ROOT, 'build', 'logs', '%s%s.log' % j[:2]) for j in jobs])
    for l in bad:
        print('FAIL  staging, ' + l)
    for l in away:
        print('      out of sight while talking, ' + l)
    sys.exit(0 if all(res) and not bad else 1)


if __name__ == '__main__':
    main()
