#!/usr/bin/env python3
"""Are the stored pictures still what the code draws?  python3 tests/fresh.py [seed]

The build keeps every picture it has drawn and only draws again what it thinks has changed. This draws the title and some
others (different ones every day) in an empty cache, and compares."""

import contextlib
import hashlib
import io
import os
import pickle
import random
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def draw(seed):
    """digests of the chosen pictures, drawn by way of whatever cache this process has"""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    with contextlib.redirect_stdout(io.StringIO()):
        import build
        import content as K

        K.compile_all()
    r = random.Random(seed)
    some = lambda kind, n, xs: [(kind, x) for x in r.sample(sorted(xs), min(n, len(xs)))]
    scenes = build.scenes
    J = [('scene', ('p', [p[0] for p in scenes.PICS].index('title'), 0))]
    J += some('scene', 2, [('b', i, 0) for i in range(len(scenes.BACKS))] + [('p', i, v) for i, v in scenes.pic_jobs()])
    J += some('model', 1, range(len(build.models.ROWS))) + some('walk', 2, [k[2:] for k in K.SPR if k[0] == 'p'])
    J += some('obj', 4, [k[2:] for k in K.SPR if k[0] == 'o'])
    maps = {m['name']: m for m in K.MAPS}
    J += [('map', {k: maps[n][k] for k in ('lay', 'rows', 'opt', 'let', 'name')}) for _, n in some('map', 2, maps)]
    name = lambda j: '%s %s' % (j[0], j[1]['name'] if j[0] == 'map' else j[1])
    return {name(j): hashlib.sha1(pickle.dumps(build.work(j), 4)).hexdigest() for j in J}


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else int(time.time() // 86400)
    with tempfile.TemporaryDirectory() as empty:
        ask = [sys.executable, os.path.abspath(__file__), '--draw', str(seed)]
        two = [subprocess.Popen(ask, env=dict(os.environ, **e), stdout=subprocess.PIPE) for e in ({}, {'COB_CACHE': empty})]
        kept, new = [pickle.loads(p.communicate()[0]) for p in two]
    for k in new:
        print('%-4s %s' % ('ok' if kept[k] == new[k] else 'FAIL', k))
    bad = sum(kept[k] != new[k] for k in new)
    print('%d of %d stored pictures are out of date (seed %d)' % (bad, len(new), seed) + (': the key in tools/build.py misses something' if bad else ''))
    sys.exit(bool(bad))


if __name__ == '__main__':
    if sys.argv[1:2] == ['--draw']:
        sys.stdout.buffer.write(pickle.dumps(draw(int(sys.argv[2]))))
    else:
        main()
