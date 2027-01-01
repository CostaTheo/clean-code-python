"""python3 tests/saves.py from_browser.sav to_browser.sav [picture.png]
Puts a save made by the web page into the real ROM (in mGBA), continues it, saves again to File 2 there, and writes the
emulator's save chip out so that tests/webpage.js can load it back (SAVE=to_browser.sav node tests/webpage.js)."""

import ctypes as C, os, re, sys
from emu import Emu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B, START, DOWN = 1, 2, 8, 128


def chip(e):
    return e.L.retro_get_memory_data(0), e.L.retro_get_memory_size(0)


def press(e, k, wait=30):
    e.keys = k
    e.run(4)
    e.keys = 0
    e.run(wait)


if __name__ == '__main__':
    word = lambda k: re.search(r'^%s +(\S+)' % k, open(os.path.join(ROOT, 'game.txt')).read(), re.M)[1]
    e = Emu(os.path.join(ROOT, 'dist/%s.gba' % word('file')))
    p, n = chip(e)
    sav = open(sys.argv[1], 'rb').read()
    print('save chip in the emulator: %d bytes, file: %d bytes' % (n, len(sav)))
    C.memmove(p, sav, min(n, len(sav)))
    e.run(200)
    title = e.image()
    press(e, A, 150)
    room = e.image()
    press(e, START, 40)
    for _ in range(3):
        press(e, DOWN, 12)
    press(e, A, 40)
    press(e, DOWN, 12)
    press(e, A, 60)
    slots = e.image()
    out = C.string_at(*chip(e))
    ok = out[3072:3076] == word('save').encode() and out[3088:4600] != b'\xff' * 1512
    open(sys.argv[2], 'wb').write(out)
    if len(sys.argv) > 3:
        from PIL import Image

        w = Image.new('RGB', (720, 160))
        for i, im in enumerate((title, room, slots)):
            w.paste(im, (240 * i, 0))
        w.resize((1440, 320), 0).save(sys.argv[3])
    print('ok    the ROM continued the browser save and saved File 2' if ok else 'FAIL  no File 2 in the emulator save')
    sys.exit(not ok)
