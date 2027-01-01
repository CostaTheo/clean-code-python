#!/usr/bin/env python3
"""Move one-square markers on a map: all of them, or none if anything is wrong.

  python3 tools/move.py bay 'C>37,9' 'Z>36,10'

Squares count from 0,0 at the top left of the map's picture. The old square gets the ground that is next to it."""

import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUND = '.:%,*^-=_\'+'


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    name, moves = sys.argv[1], [re.fullmatch(r'(.)>(\d+),(\d+)', a) or sys.exit('not a move: ' + a) for a in sys.argv[2:]]
    for fn in sorted(glob.glob(os.path.join(ROOT, 'maps', '*.txt'))):
        L = open(fn).read().split('\n')
        top = [i for i, l in enumerate(L) if re.match(r'map %s\b' % re.escape(name), l)]
        if top:
            break
    else:
        sys.exit('no map called ' + name)
    a = top[0] + 1
    rows = [list(r) for r in L[a : L.index('--', a)]]
    old = {}
    for m in moves:
        at = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == m[1]]
        if len(at) != 1:
            sys.exit('%s is on %d squares' % (m[1], len(at)))
        old[m[1]] = at[0]
    for x, y in old.values():
        near = [rows[y + dy][x + dx] for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= y + dy < len(rows) and 0 <= x + dx < len(rows[y + dy])]
        rows[y][x] = next((c for c in near if c in GROUND), '.')
    for m in moves:
        x, y = int(m[2]), int(m[3])
        if y >= len(rows) or x >= len(rows[y]) or rows[y][x] not in GROUND:
            sys.exit('%d,%d is taken: %s. Nothing was moved' % (x, y, rows[y][x] if y < len(rows) and x < len(rows[y]) else 'off the map'))
        rows[y][x] = m[1]
    L[a : a + len(rows)] = [''.join(r) for r in rows]
    open(fn, 'w').write('\n'.join(L))
    print(os.path.relpath(fn, ROOT), *('%s %d,%d -> %s,%s' % (m[1], *old[m[1]], m[2], m[3]) for m in moves))


if __name__ == '__main__':
    main()
