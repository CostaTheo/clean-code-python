"""Plays the real ROM from New Game to the last step inside mGBA:  make autorom && python3 tests/fullplay.py [max frames] [pictures dir]
Reads the test player's report straight out of the console's memory, and stops when it is done, stuck, or the game has stopped responding.
"""

import os, struct, sys, time
from emu import Emu, symbol

limit = int(sys.argv[1]) if len(sys.argv) > 1 else 400000
pics = sys.argv[2] if len(sys.argv) > 2 else None
e = Emu('build/auto.gba', video=bool(pics))
at = symbol('build/auto.map', 'ap_report')
t0 = time.time()
last = step = -1
quiet = 0
f = 0
while f < limit:
    e.run(60)
    f += 60
    r = struct.unpack('<16I', e.ram(at, 64))
    if r[0] != 0x434F4221:
        continue
    quiet = quiet + 1 if r[9] == last else 0
    last = r[9]
    if r[1] != step:
        step = r[1]
        print(
            'frame %7d  game frame %7d  step %3d  map %3d  wins %3d  money %6d' % (f, r[9], r[1], r[4], r[5], r[7]),
            flush=True,
        )
        if pics:
            e.image().save('%s/step_%03d.png' % (pics, step))
    if r[6] or r[3] or quiet > 20:
        break
state = 'FINISHED' if r[6] else 'STUCK' if r[3] else 'STOPPED RESPONDING' if quiet > 20 else 'ran out of frames'
print(
    '%s at step %d after %d frames = %.0f minutes of play at 60 a second; %d wins, %d losses; frames missed %.1f%%; took %.0f s'
    % (state, r[1], f, f / 3600, r[5], r[8], 100 * (f - r[9]) / f, time.time() - t0)
)
sys.exit(state != 'FINISHED')
