"""Counts frames the real ROM misses (work that did not fit in one 60 Hz frame), split by what was on screen and by map.
  make autorom && python3 tests/lag.py build/auto.gba build/auto.map 60000 [skip frames]
Frames in which the test player itself was working out a route are left out: nobody else pays for those."""

import os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from emu import Emu, symbol

e = Emu(sys.argv[1], video=False)
at = symbol(sys.argv[2], 'ap_report')
last = think = 0
names = ['walking', 'talking', 'choice', 'battle', 'menu', 'name', 'pick', 'title', 'lost']
tot = {}
miss = {}
mt = {}
mm = {}
own = 0
if len(sys.argv) > 4:
    e.run(int(sys.argv[4]))
for f in range(int(sys.argv[3])):
    e.run()
    r = struct.unpack('<16I', e.ram(at, 64))
    late = r[9] == last
    last = r[9]
    if r[11] != think:
        think = r[11]
        own = 3  # the frame it thought in, and the ones it spilled into
    if own:
        own -= 1
        continue
    ui = names[min(r[10] & 255, 8)] + (' fading/loading' if r[10] >> 16 else '')
    tot[ui] = tot.get(ui, 0) + 1
    miss[ui] = miss.get(ui, 0) + late
    if ui == 'walking':
        mt[r[4]] = mt.get(r[4], 0) + 1
        mm[r[4]] = mm.get(r[4], 0) + late
for k in sorted(tot, key=tot.get, reverse=True):
    print('%-28s %7d frames  %5d missed  %.1f%%' % (k, tot[k], miss[k], 100 * miss[k] / tot[k]))
import content as K

K.compile_all()
w = [k for k in sorted(mt, key=lambda k: -mm[k] / mt[k]) if mt[k] > 100][:12]
print('slowest maps to walk: ' + ', '.join('%s %.0f%%' % (K.MAPS[k]['name'], 100 * mm[k] / mt[k]) for k in w))
