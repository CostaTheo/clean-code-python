"""Where can each of the robot parts be found? Lists any part that no shop, gift, pick-up or beaten team can give you.
With the line "parts all" in game.txt, a single missing one is a failure."""

import os, re, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'tools'))
import content as K
import game

K.compile_all()
M = [r[0] for r in K.models.ROWS]
src = {}


def add(m, s, why):
    src.setdefault((m, s), []).append(why)


text = ''.join(
    open(os.path.join(R, d, f)).read()
    for d in ('story', 'maps')
    for f in sorted(os.listdir(os.path.join(R, d)))
    if f.endswith('.txt')
)
for m, s in re.findall(r'(?:give part |item part:)(\w+)\.([hrlg])', text):
    add(m, s, 'gift')
for l in re.findall(r'^shop .*? : (.*)$', text, re.M):
    for m, s in re.findall(r'(\w+)\.([hrlg*])', l):
        [add(m, x, 'shop') for x in (s if s != '*' else 'hrlg')]
for l in re.findall(r'^team (?!.*money=0 ).*? : (.*)$', text, re.M):
    for m in {w for w in re.findall(r'[A-Z]{3,}', l) if w in M}:
        [add(m, x, 'won') for x in 'hrlg']  # a beaten team lets you choose from its parts
if __name__ == '__main__':
    gone = [f'{m}.{s}' for m in M for s in 'hrlg' if (m, s) not in src]
    only = {m for m in M if all(set(src.get((m, s), [])) <= {'won'} for s in 'hrlg')}
    print(len(M) * 4, 'parts;', 'cannot be found:', ' '.join(gone) or 'none')
    print('only from battles:', ' '.join(sorted(only)) or 'none')
    if gone and game.parts != 'all':
        print('that is fine for now: game.txt says "parts %s"' % game.parts)
    sys.exit(bool(gone) and game.parts == 'all')
