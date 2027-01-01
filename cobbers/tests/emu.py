"""Runs a ROM in the mGBA libretro core without a window:  python3 tests/emu.py rom.gba frames [shot frames,...] [out dir]"""

import ctypes as C, os, re, sys, time
import numpy as np

CORE = os.environ.get('MGBA_CORE', '/usr/lib/x86_64-linux-gnu/libretro/mgba_libretro.so')


class Desc(C.Structure):
    _fields_ = [
        ('flags', C.c_uint64),
        ('ptr', C.c_void_p),
        ('offset', C.c_size_t),
        ('start', C.c_size_t),
        ('select', C.c_size_t),
        ('disconnect', C.c_size_t),
        ('len', C.c_size_t),
        ('space', C.c_char_p),
    ]


class MMap(C.Structure):
    _fields_ = [('d', C.POINTER(Desc)), ('n', C.c_uint)]


class Info(C.Structure):
    _fields_ = [('path', C.c_char_p), ('data', C.c_void_p), ('size', C.c_size_t), ('meta', C.c_char_p)]


ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POL = C.CFUNCTYPE(None)
INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
PAD = {8: 1, 0: 2, 2: 4, 3: 8, 7: 16, 6: 32, 4: 64, 5: 128, 11: 256, 10: 512}  # libretro button -> GBA key bit


class Emu:
    def __init__(s, rom, audio=False, video=True):
        s.L = L = C.CDLL(CORE)
        s.keys = 0
        s.frame = None
        s.pix = 0
        s.sound = [] if audio else None
        s.want = video
        s.mem = {}
        s.dir = C.c_char_p(b'/tmp')

        def env(cmd, data):
            cmd &= 0xFFFF
            if cmd == 10:
                s.pix = C.cast(data, C.POINTER(C.c_uint))[0]
                return True
            if cmd == 36:
                m = C.cast(data, C.POINTER(MMap))[0]
                for i in range(m.n):
                    s.mem[m.d[i].start] = (m.d[i].ptr, m.d[i].offset, m.d[i].len)
                return True
            if cmd in (9, 31):
                C.cast(data, C.POINTER(C.c_char_p))[0] = s.dir
                return True
            return False

        def vid(p, w, h, pitch):
            if p and s.want:
                s.frame = (
                    np.frombuffer(C.string_at(p, pitch * h), np.uint16 if s.pix != 1 else np.uint32)
                    .reshape(h, -1)[:, :w]
                    .copy(),
                    s.pix,
                )

        def aub(p, n):
            if s.sound is not None:
                s.sound.append(C.string_at(p, n * 4))
            return n

        s.cb = (
            ENV(env),
            VID(vid),
            AUD(lambda l, r: None),
            AUB(aub),
            POL(lambda: None),
            INP(lambda port, dev, idx, b: int(bool(s.keys & PAD.get(b, 0))) if port == 0 else 0),
        )
        for n, c in zip(
            ('environment', 'video_refresh', 'audio_sample', 'audio_sample_batch', 'input_poll', 'input_state'), s.cb
        ):
            getattr(L, 'retro_set_' + n)(c)
        L.retro_init()
        d = open(rom, 'rb').read()
        s.buf = C.create_string_buffer(d, len(d))
        i = Info(rom.encode(), C.cast(s.buf, C.c_void_p), len(d), None)
        L.retro_load_game.restype = C.c_bool
        assert L.retro_load_game(C.byref(i)), 'core refused the ROM'
        L.retro_get_memory_data.restype = C.c_void_p
        L.retro_get_memory_size.restype = C.c_size_t

    def run(s, n=1):
        for _ in range(n):
            s.L.retro_run()

    def image(s):
        from PIL import Image

        a, px = s.frame
        if px == 1:
            rgb = np.stack([a >> 16 & 255, a >> 8 & 255, a & 255], -1)
        elif px == 2:
            rgb = np.stack([(a >> 11) * 255 // 31, (a >> 5 & 63) * 255 // 63, (a & 31) * 255 // 31], -1)
        else:
            rgb = np.stack([(a >> 10 & 31) * 255 // 31, (a >> 5 & 31) * 255 // 31, (a & 31) * 255 // 31], -1)
        return Image.fromarray(rgb.astype(np.uint8))

    def ram(s, addr, n):
        for st, (p, o, l) in s.mem.items():
            if p and st <= addr < st + l:
                return C.string_at(p + o + addr - st, n)
        raise ValueError(hex(addr))


def symbol(mapfile, name):
    m = re.search(r'^\s+(0x[0-9a-f]+)\s+%s$' % name, open(mapfile).read(), re.M)
    return int(m[1], 16) if m else None


if __name__ == '__main__':
    rom, n = sys.argv[1], int(sys.argv[2])
    shots = {int(x) for x in sys.argv[3].split(',')} if len(sys.argv) > 3 and sys.argv[3] else set()
    out = sys.argv[4] if len(sys.argv) > 4 else '.'
    e = Emu(rom)
    t = time.time()
    for f in range(1, n + 1):
        e.run()
        if f in shots:
            e.image().save('%s/shot_%06d.ppm' % (out, f))
    print('%d frames in %.1fs (%.0f fps)' % (n, time.time() - t, n / (time.time() - t)))
