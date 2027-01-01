"""Counts frames the real ROM misses (work that did not fit in one 60 Hz frame), split by what was on screen."""
import struct, sys
from emu import Emu, symbol
e = Emu(sys.argv[1], video=False); at = symbol(sys.argv[2], 'ap_report'); last = 0; names = ['walking', 'talking', 'choice', 'battle', 'menu', 'name', 'pick', 'title', 'lost']; tot = {}; miss = {}
for f in range(int(sys.argv[3])):
    e.run(); r = struct.unpack('<16I', e.ram(at, 64)); ui = names[min(r[10] & 255, 8)] + (' (script)' if r[10] & 256 and r[10] & 255 == 0 else '') + (' fading/loading' if r[10] >> 16 else ''); tot[ui] = tot.get(ui, 0) + 1
    if r[9] == last: miss[ui] = miss.get(ui, 0) + 1
    last = r[9]
for k in sorted(tot, key=tot.get, reverse=True): print('%-28s %7d frames  %5d missed  %.1f%%' % (k, tot[k], miss.get(k, 0), 100 * miss.get(k, 0) / tot[k]))
