#!/usr/bin/env python3
"""Plays the whole game many times with two kinds of player and reports how hard every fight is.

main path   does only what the quest asks
explorer    talks to everyone, opens every door, takes every optional fight

python3 tests/balance.py                      report only
python3 tests/balance.py --tune 8             8 rounds of adjusting tools/balance.json towards the targets below
python3 tests/balance.py --seeds 8 --all      list every fight, not just the quest and the odd ones out
"""

import argparse, collections, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BAL = os.path.join(ROOT, 'tools', 'balance.json')
# wanted share of fights won, computer playing for both sides: (main path at least, explorer at least, explorer at most)
WANT = {'boss': (0.55, 0.70, 0.90), 'rival': (0.60, 0.75, 0.94), 'other': (0.72, 0.85, 1.1)}
EASY = {'boss': (0.80, 0.88, 1.1), 'rival': (0.85, 0.90, 1.1), 'other': (0.92, 0.95, 1.1)}  # the first chapter, while people are learning


def play(job):
    style, seed, frames, bal = job
    e = dict(os.environ, AP_CURIOUS=str(style), AP_SEED=str(seed), AP_BALANCE=bal)
    p = subprocess.run(['build/auto', str(frames)], cwd=ROOT, env=e, capture_output=True, text=True, errors='replace')
    return style, seed, p.returncode, p.stdout


def measure(seeds, frames, teams, bal):
    f = os.path.join(ROOT, 'build', 'try_balance.txt')
    with open(f, 'w') as h:
        h.writelines(
            '%d %d\n' % (i, int(t['opt'].get('might', 100)) * bal.get(t['id'], 100) // 100) for i, t in enumerate(teams)
        )
    jobs = [(c, s, frames, f) for s in range(1, seeds + 1) for c in (0, 1)]
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        return list(ex.map(play, jobs))


def tally(runs):
    F = [collections.OrderedDict(), collections.OrderedDict()]
    for style, _, _, out in runs:
        for m in re.finditer(r'^(WIN|LOSS) (\d+) step (\d+) vs (.*?) lv (\d+) ours (\d+) moves (\d+)', out, re.M):
            e = F[style].setdefault(int(m[2]), dict(w=0, l=0, step=int(m[3]), lv=0, mv=0))
            e['w' if m[1] == 'WIN' else 'l'] += 1
            e['lv'] += int(m[6])
            e['mv'] += int(m[7])
            e['step'] = min(e['step'], int(m[3]))
    return F


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--seeds', type=int, default=8)
    a.add_argument('--frames', type=int, default=900000)
    a.add_argument('--tune', type=int, default=0)
    a.add_argument('--all', action='store_true')
    a.add_argument('--quiet', action='store_true')
    a = a.parse_args()
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import content as K

    K.compile_all()
    teams = K.TEAMS
    if subprocess.run(['make', '-s', 'auto'], cwd=ROOT, stdout=subprocess.DEVNULL).returncode:
        sys.exit('it does not build: see above')
    two = min([i for n, i in K.STEPID.items() if n.startswith('c2_')] or [0])
    kind = lambda t: {'boss': 'boss', 'rival': 'rival'}.get(t['opt'].get('music'), 'other')
    for rnd in range(a.tune + 1):
        bal = json.load(open(BAL)) if os.path.exists(BAL) else {}
        runs = measure(a.seeds, a.frames, teams, bal)
        F = tally(runs)
        moved = 0
        bad = 0
        for i, t in enumerate(teams):
            r = [F[c].get(i) for c in (0, 1)]
            early = min([e['step'] for e in r if e] or [99]) < two
            lo0, lo1, hi1 = (EASY if early else WANT)[kind(t)]
            rate = [e['w'] / (e['w'] + e['l']) if e else None for e in r]
            n = [e['w'] + e['l'] if e else 0 for e in r]
            d = 0
            if rate[0] is not None and n[0] >= 3 and rate[0] < lo0:
                d = min(d, -3 - int((lo0 - rate[0]) * 22))
            if rate[1] is not None and n[1] >= 3 and rate[1] < lo1:
                d = min(d, -3 - int((lo1 - rate[1]) * 22))
            if (
                not d
                and rate[1] is not None
                and n[1] >= 4
                and rate[1] > hi1
                and (rate[0] is None or rate[0] > lo0 + 0.2)
            ):
                d = 3
            t['rate'] = rate
            t['r'] = r
            bad += d < 0
            if d:
                v = max(35, min(125, bal.get(t['id'], 100) + d))
                moved += v != bal.get(t['id'], 100)
                t['new'] = v
            else:
                t.pop('new', None)
        L = [[len(re.findall('^LOSS', o, re.M)) for c, _, _, o in runs if c == k] for k in (0, 1)]
        print(
            'round %d: losses per playthrough  main path %.0f  explorer %.0f   fights outside target: %d too hard, %d moved'
            % (rnd, sum(L[0]) / len(L[0]), sum(L[1]) / len(L[1]), bad, moved),
            flush=True,
        )
        if rnd < a.tune:
            for t in teams:
                if 'new' in t:
                    bal[t['id']] = t['new']
            json.dump(dict(sorted(bal.items())), open(BAL, 'w'), indent=0)
            if not moved:
                break
    print()
    for style, seed, code, out in runs:
        st = re.findall(r'^t=(\d+) step (\d+)', out, re.M)
        end = [l.strip()[:110] for l in out.splitlines() if re.match(r'DONE|STUCK|\s+could', l)]
        print(
            '%s seed %d: %s step %s, %s frames, %d won, %d lost  %s'
            % (
                ('main path', 'explorer ')[style],
                seed,
                ('finished', '?', 'STUCK', 'out of time')[code] if 0 <= code < 4 else 'CRASHED (%d)' % code,
                st[-1][1] if st else '?',
                st[-1][0] if st else '?',
                len(re.findall('^WIN', out, re.M)),
                len(re.findall('^LOSS', out, re.M)),
                ' ; '.join(end[:5]),
            )
        )
    if a.quiet:
        return
    print(
        '\n%-12s %-20s %-5s %5s | %-21s | %-21s'
        % ('team', 'name', 'kind', 'might', 'main path won, lv', 'explorer won, lv, moves')
    )
    for i in sorted(
        (i for i in range(len(teams)) if F[0].get(i) or F[1].get(i)),
        key=lambda i: min(F[c][i]['step'] for c in (0, 1) if i in F[c]),
    ):
        t = teams[i]
        e0, e1 = F[0].get(i), F[1].get(i)
        flag = ' <<<' if 'new' in t and t['new'] < bal.get(t['id'], 101) else ''
        if not (a.all or e0 or flag):
            continue
        s0 = (
            '%3.0f%% of %-3d lv %4.1f' % (100 * t['rate'][0], e0['w'] + e0['l'], e0['lv'] / (e0['w'] + e0['l']))
            if e0
            else ''
        )
        s1 = (
            '%3.0f%% of %-3d lv %4.1f  %2.0f'
            % (100 * t['rate'][1], e1['w'] + e1['l'], e1['lv'] / (e1['w'] + e1['l']), e1['mv'] / (e1['w'] + e1['l']))
            if e1
            else ''
        )
        print(
            '%-12s %-20s %-5s %5s | %-21s | %-21s%s'
            % (t['id'], t['name'][:20], kind(t), bal.get(t['id'], 100), s0, s1, flag)
        )


if __name__ == '__main__':
    main()
