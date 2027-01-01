"""The game's own name and words, from game.txt: game.title, game.subtitle, game.file, game.hero and so on."""

import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
for _l in open(os.path.join(ROOT, 'game.txt')):
    _l = re.split(r'\s*//', _l)[0].split(None, 1)
    if len(_l) == 2:
        globals()[_l[0]] = _l[1].strip()
name = '%s: %s' % (globals()['title'].title(), globals()['subtitle'].title())
assert re.fullmatch('[A-Z]{3,10}', globals()['title']) and re.fullmatch('[A-Z ]{1,16}', globals()['subtitle']), 'game.txt: title or subtitle'
assert re.fullmatch('[A-Z]{4}', globals()['save']), 'game.txt: save'
assert re.fullmatch(r'[a-z0-9-]+', globals()['file']) and re.fullmatch('[A-Z ]{1,12} [A-Z0-9]{4}', globals()['cartridge']), 'game.txt: file or cartridge'
