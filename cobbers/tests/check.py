#!/usr/bin/env python3
"""make check - builds everything, then runs every test there is, side by side, with one line for each.

  python3 tests/check.py [name ...]     only the tests whose names start like that

The full output of each test is in build/logs/<name>.log."""

import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PY = sys.executable
LOGS = 'build/logs'
NEEDS = 'all auto autosan autorom web build/play.wasm'.split()
# name: what it shows, commands that must all succeed one after another
TESTS = {
    'page': (
        'the web page on a phone and on a desktop; a save goes from the page to the ROM and back',
        ['node tests/webpage.js ' + LOGS, PY + ' tests/saves.py %s/web.sav %s/rom.sav' % (LOGS, LOGS), 'SAVE=%s/rom.sav node tests/webpage.js' % LOGS],
    ),
    'rom': ('the real ROM from New Game to the last step in an emulator', [PY + ' tests/fullplay.py']),
    'speed': ('frames the real ROM misses', [PY + ' tests/lag.py build/auto.gba build/auto.map 60000']),
    'wasm': ('the web version from New Game to the last step', ['node tests/webplay.js']),
    'parts': ('where every robot part is to be found', [PY + ' tests/obtain.py']),
    'fresh': ('a dozen of the stored pictures, drawn again from nothing', [PY + ' tests/fresh.py']),
    'play': (
        'stories, explorers, the club, every show, fights fought with the buttons, old and new saves, with memory checks',
        [PY + ' tests/play.py --story 1,2,3,4 --explorer 1,2,3,4,5,6,7,8 --late 1,2,3,4 --ladder 1,2 --shows 1 --tapper 1,2,3 --fumbler 1,2 --resume 14'],
    ),
}


def run(name):
    t0 = time.time()
    log = '%s/%s.log' % (LOGS, name)
    code = 0
    with open(log, 'w') as f:
        for c in TESTS[name][1]:
            code = code or subprocess.run(c, shell=True, stdout=f, stderr=subprocess.STDOUT).returncode
            f.flush()
    out = [l for l in open(log, errors='replace').read().splitlines() if l.strip()]
    bad = [l for l in out if 'FAIL' in l or 'rror' in l][:6]
    last = out[-1][:150] if out else ''
    print('%-5s %-6s %3.0f s  %s%s' % ('FAIL' if code else 'ok', name, time.time() - t0, TESTS[name][0], ''.join('\n        ' + l[:200] for l in bad or [last]) if code else ''), flush=True)
    return not code


def main():
    want = [n for n in TESTS if not sys.argv[1:] or any(n.startswith(a) for a in sys.argv[1:])]
    t0 = time.time()
    if subprocess.run(['make', '-s', '-j4', *NEEDS]).returncode:
        sys.exit('it does not build: see above')
    print('built in %.0f s' % (time.time() - t0), flush=True)
    os.makedirs(LOGS, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        ok = list(ex.map(run, want))
    print('%s in %.0f s' % ('all good' if all(ok) else '%d of %d FAILED' % (ok.count(False), len(ok)), time.time() - t0))
    sys.exit(not all(ok))


if __name__ == '__main__':
    main()
