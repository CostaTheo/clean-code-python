"""Reference lists that can't go stale, because the build writes them.

docs/NAMES.md     every name the story and maps can use
build/index.txt   everything that exists: who is where, what starts which script, where a flag is set and tested
and a check that docs/LANGUAGE.md mentions every word of the language"""

import glob
import os
import re

import models
import objs
import people
import scenes
import tiles

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def put(path, text):
    """only touches the file if it changed"""
    if not os.path.exists(path) or open(path).read() != text:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w').write(text)


def names(K):
    tick = lambda xs: ' '.join('`%s`' % x for x in xs)
    L = ['# Every name you can use', '', 'Written by `tools/index.py` whenever the game is built. Do not edit.', '']
    L += ['## People', '', 'Everybody can be put on a map and can talk. Those in bold have all five faces; the rest have no angry one.', '']
    L += [', '.join(('**`%s`** %s' if k in people.MAIN else '`%s` %s') % (k, people.NAMES[k]) for k in people.CAST if k in people.NAMES), '']
    L += ['Robots with a voice of their own: ' + ', '.join('`%s` %s' % (k, v[0].title()) for k, v in K.COBS.items()) + '.', '']
    L += ['## Cobbers', '', 'Key, animal, tier (1 early, 5 secret), and the four parts: `h` head, `r` right arm, `l` left arm, `g` legs.', '']
    L += ['| | | | |', '|---|---|---|---|']
    L += ['| `%s` | %s | %d | %s |' % (r[0].lower(), r[1], r[2], ', '.join(r[6].split('|'))) for r in models.ROWS]
    L += ['', '## Opals', '', ', '.join('`%s` %s' % (o['id'], o['name']) for o in K.OPALS), '']
    L += ['## Keepsakes', '', ', '.join('`%s` %s' % (k, K.KEYS[i][0]) for k, i in K.KEYID.items()), '']
    L += ['## Sound and pictures', '']
    L += ['- Songs: ' + tick(s for s in K.SONGID if s not in ('off', 'map'))]
    L += ['- Sounds: ' + tick(s.lower() for s in K.SFXID)]
    L += ['- Pictures (`pic`): ' + tick(K.PICNAMES)]
    L += ['- Backdrops for fights (`bg=`): ' + tick(K.BACKID)]
    L += ['- Weather: ' + tick(K.WEATHER), '']
    L += ['## Themes', '', 'The ground (`.`), path (`:`) and other ground (`^`), then the small letters that differ from these:', '']
    letters = lambda d: ', '.join('`%s` %s' % x for x in sorted(d.items()))
    L += ['- Outdoors and in caves: ' + letters(K.OUT), '- Indoors: ' + letters(K.IN), '']
    for n, t in K.THEME.items():
        d = {c: o for c, o in t['leg'].items() if (K.IN if t['inside'] == 1 else K.OUT).get(c) != o}
        L.append('- **`%s`** %s, %s, %s%s' % (n, t['base'], t['path'], t['alt'], d and '. ' + letters(d) or ''))
    L += ['', '## Things', '', 'For `obj`, `look`, `prop`, `thing`, `door` and `let`. Width x depth in squares; *d* has a door, *w* can be walked over.', '']
    L += [', '.join('`%s` %dx%d%s%s' % (n, o['w'], o['d'], ' *d*' if o['door'] is not None else '', '' if o['solid'] else ' *w*') for n, o in sorted(objs.OBJ.items())), '']
    L += ['## Ground', '', tick(sorted(tiles.TEX)), '']
    return '\n'.join(L)


def index(K):
    L = []
    used = {}  # script -> who starts it
    for m in K.MAPS:
        L.append('map     %-22s "%s"  maps/%s  %dx%d  %s' % (m['name'], m['title'], m['ctx'], m['w'], m['h'], ' '.join('%s=%s' % x for x in m['opt'].items())))
    for m in K.MAPS:
        for e in m['ents']:
            if 'mark' not in e or e['type'] == 'LINK' and e.get('whoname'):  # (the coach goes everywhere)
                continue
            at = '%s/%s' % (m['name'], e['mark'])
            what = e.get('whoname') or e.get('team') or (e.get('tgt') and '-> ' + e['tgt']) or ''
            s = e.get('script') or ''
            if s:
                used.setdefault(s, []).append(at)
            if s.startswith('_i') and s in K.SCRIPTS:
                s = ' / '.join(l[1] for l in K.SCRIPTS[s]['lines'] if ':' in l[1])[:110]
            elif s:
                s = '-> ' + s
            cond = ' '.join(c for c in e['cond'] if isinstance(c, str))
            L.append('at      %-22s (%d,%d) %-5s %s %s %s  maps/%s' % (at, e['x'], e['y'], e['type'].lower(), what, '[%s]' % cond if cond else '', s, e['ctx'].split(' ')[0]))
    for i, s in enumerate(K.STEPS):
        L.append('step    %-22s %3d ch %d  %s  "%s"  story/%s' % (s['id'], i, s['chapter'], s['at'], s['text'], s['ctx']))
    calls = {}
    for n, s in K.SCRIPTS.items():
        for _, l in s['lines']:
            w = l.split()
            if w and w[0] == 'call':
                calls.setdefault(w[1], []).append(n)
    for n, s in K.SCRIPTS.items():
        if n[0] != '_' and s['lines']:
            by = used.get(n, []) + ['script ' + c for c in calls.get(n, [])]
            L.append('script  %-22s @%s  story/%s  started by %s' % (n, s['map'], s['lines'][0][0], ', '.join(by) or '-'))
    for t in K.TEAMS:
        L.append('team    %-22s "%s" %s : %s  %s' % (t['id'], t['name'], ' '.join('%s=%s' % x for x in t['opt'].items()), ', '.join(t['foes']), t['ctx']))
    flags = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'story', '*.txt')) + glob.glob(os.path.join(ROOT, 'maps', '*.txt'))):
        fn = '%s/%s' % tuple(f.split(os.sep)[-2:])
        for n, l in enumerate(open(f), 1):
            if fn[0] == 's':
                for a, x in re.findall(r'^\s+(unflag|flag) (\w+)', l):
                    flags.setdefault(x, {}).setdefault('set' if a == 'flag' else 'cleared', []).append('%s:%d' % (fn, n))
                for x in re.findall(r'(?:^\s+(?:if|elif) |and )!?flag (\w+)', l) + re.findall(r'(?<= )(\w+)=\w+/', l):
                    flags.setdefault(x, {}).setdefault('tested', []).append('%s:%d' % (fn, n))
            else:
                for x in re.findall(r'(?<= )[+-](\w+)', l.split(' : ')[0]) + re.findall(r'\|\| [+-](\w+):', l):
                    flags.setdefault(x, {}).setdefault('tested', []).append('%s:%d' % (fn, n))
    for x, d in sorted(flags.items()):
        L.append('flag    %-22s %s' % (x, '  '.join('%s %s' % (k, ' '.join(dict.fromkeys(v))) for k, v in d.items())))
    return '\n'.join(l.rstrip() for l in L) + '\n'


def undocumented():
    """words that the compiler knows and the guide doesn't"""
    src = open(os.path.join(ROOT, 'tools', 'content.py')).read()
    doc = open(os.path.join(ROOT, 'docs', 'LANGUAGE.md')).read()
    words = set()
    for a, b in (('def cond1', 'def test('), ('def stmt', 'def inline('), ('def parse_story', 'def foe('), ("        if kind == 'npc' and", '# solidity of objects')):
        part = src[src.index(a) : src.index(b, src.index(a))]
        words |= set(re.findall(r"\b(?:k|kind) == '([a-z!]+)'", part))
        for g in re.findall(r"\b(?:k|kind) in \(([^)]*)\)", part):
            words |= set(re.findall(r"'([a-z!]+)'", g))
    blocks = re.findall(r'```(.*?)```', doc, re.S)
    have = set(re.findall(r'[a-z!]+', ' '.join(blocks + re.findall(r'`([^`\n]+)`', re.sub(r'```.*?```', '', doc, flags=re.S)))))
    return sorted(w for w in words if w not in have and w.lstrip('!') not in have)


def write(K):
    put(os.path.join(ROOT, 'docs', 'NAMES.md'), names(K))
    put(os.path.join(ROOT, 'build', 'index.txt'), index(K))
