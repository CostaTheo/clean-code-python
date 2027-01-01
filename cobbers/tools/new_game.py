#!/usr/bin/env python3
"""Starts another game with this engine: python3 tools/new_game.py FOLDER TITLE "SUBTITLE"

Copies the engine, the art and sound code, the tests and the guides into a new folder, with the small game from starter/
in place of this one's story and maps. It builds and plays from the first minute:  cd FOLDER && make && make check"""

import os
import re
import shutil
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
COPY = 'src tools tests web starter docs/LANGUAGE.md docs/PLAYBOOK.md Makefile CLAUDE.md .gitignore'.split()
SKIP = shutil.ignore_patterns('gen', '__pycache__', 'balance.json')


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    to, title, sub = sys.argv[1], sys.argv[2].upper(), sys.argv[3].upper()
    if not re.fullmatch('[A-Z]{3,10}', title) or not re.fullmatch('[A-Z ]{1,16}', sub):
        sys.exit('TITLE is 3 to 10 letters, one word; SUBTITLE is up to 16 letters and spaces')
    if os.path.exists(to) and os.listdir(to):
        sys.exit(to + ' is not empty')
    for p in COPY:
        a, b = os.path.join(ROOT, p), os.path.join(to, p)
        os.makedirs(os.path.dirname(b), exist_ok=True)
        if os.path.isdir(a):
            shutil.copytree(a, b, ignore=SKIP)
        else:
            shutil.copy(a, b)
    words = {
        'TITLE': title,
        'SUBTITLE': sub,
        'FILE': re.sub('[^a-z]+', '-', (title + ' ' + sub).lower()),
        'SAVE': (title + sub.replace(' ', '') + 'XX')[:2] + (sub.replace(' ', '') + 'XX')[:2],
        'NAME': '%s: %s' % (title.title(), sub.title()),
        'CART': '%s A%sE' % ((title + sub.replace(' ', ''))[:12], (title + 'XX')[:2]),
    }
    begin = os.path.join(ROOT, 'starter')
    for d, _, fs in os.walk(begin):
        for f in fs:
            p = os.path.join(to, os.path.relpath(d, begin), f)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            t = re.sub('@([A-Z]+)@', lambda m: words[m[1]], open(os.path.join(d, f)).read())
            if f == 'game.txt':  # line the notes up again
                t = re.sub(r'^(\w.*?) +// ', lambda m: m[1].ljust(34) + '// ', t, flags=re.M)
            open(p, 'w').write(t)
    print('%s is ready. Next: cd %s && make && make check' % (title, to))


if __name__ == '__main__':
    main()
