"""python3 tools/web.py [page|play]  - the same C source as the GBA file, compiled to WebAssembly

page: dist/cobbers-opalheart.html, one file that holds the whole game (phone, tablet or computer browser)
play: build/play.wasm, a self-playing version for tests/webplay.js

Needs clang and wasm-ld (LLVM 15 or later) and Binaryen's wasm-opt, which is fetched with npx unless WASM_OPT names one."""

import base64, io, os, re, shlex, subprocess, sys, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SRC = re.search(r'^SRC = (.*)', open('Makefile').read(), re.M)[1].split() + ['src/ppu.c', 'src/plat_web.c']
CC = (
    'clang --target=wasm32 -std=gnu11 -O2 -ffreestanding -fno-builtin -fno-strict-aliasing -nostdlib -Wall -Wextra '
    '-Wno-unused-function -Wno-misleading-indentation -Wno-unused-parameter -Dmain=game_main '
    '-Wl,--no-entry -Wl,-z,stack-size=262144 -Wl,--export=game_main'
).split()
OPT = shlex.split(os.environ.get('WASM_OPT', 'npx --yes -p binaryen@134.0.0 wasm-opt'))


def compile_game(out, extra=()):
    raw = out + '.raw'
    subprocess.run(CC + SRC + list(extra) + ['-o', raw], check=True)
    # the game is one endless loop; Asyncify lets it be paused inside env.yield while the browser shows the picture
    subprocess.run(OPT + [raw, '-O2', '--asyncify', '--pass-arg=asyncify-imports@env.yield', '-o', out], check=True)
    os.remove(raw)
    return open(out, 'rb').read()


def packed(b):
    z = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    return base64.b64encode(z.compress(b) + z.flush()).decode()


def png(im):
    f = io.BytesIO()
    im.save(f, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(f.getvalue()).decode()


def pictures():
    """the title lettering and three Cobbers with a white sticker edge, drawn by the game's own art code"""
    sys.path.insert(0, 'tools')
    import numpy as np
    from PIL import Image
    import scenes

    def cut(draw, w, h):  # draw on two backgrounds: pixels that agree belong to the picture
        a, b = (np.full((h, w, 3), v, np.uint8) for v in ((0, 0, 0), (255, 255, 255)))
        draw(a), draw(b)
        im = np.dstack([a, np.where((a == b).all(2), 255, 0)]).astype(np.uint8)
        ys, xs = np.nonzero(im[..., 3])
        return im[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]

    def sticker(name, yaw):
        im = np.pad(cut(lambda c: scenes.put(c, scenes.bot(name, yaw, 62), 6, 6), 90, 80), ((2, 2), (2, 2), (0, 0)))
        edge = im[..., 3] > 0
        for _ in range(2):
            edge = edge | np.roll(edge, 1, 0) | np.roll(edge, -1, 0) | np.roll(edge, 1, 1) | np.roll(edge, -1, 1)
        im[edge & (im[..., 3] == 0)] = 255
        return Image.fromarray(im)

    def title(c):
        scenes.logo(c, 12, 8)
        scenes.subtitle(c, 'OPALHEART', 68, 55)

    crew = [sticker(*r) for r in (('RUFFIAN', -38), ('CASSIUS', -50), ('DIGBY', -142))]
    return png(Image.fromarray(cut(title, 240, 80))), crew, png(crew[1].crop((8, 0, 40, 32)).resize((64, 64), 0))


if __name__ == '__main__':
    os.makedirs('dist', exist_ok=True)
    if 'play' in sys.argv[1:]:
        compile_game('build/play.wasm', ['-DAUTOPILOT', 'src/autopilot.c'])
        sys.exit()
    code, data = compile_game('build/game.wasm'), open('build/assets.bin', 'rb').read()
    logo, crew, icon = pictures()
    page = open('web/page.html').read()
    for k, v in {
        'ICON': icon,
        'LOGO': logo,
        'CREW': ''.join('<img src="%s" alt="">' % png(im) for im in crew),
        'CODE_SIZE': len(code),
        'DATA_SIZE': len(data),
        'CODE': packed(code),
        'DATA': packed(data),
    }.items():
        assert '@@%s@@' % k in page, k
        page = page.replace('@@%s@@' % k, str(v))
    open('dist/cobbers-opalheart.html', 'w').write(page)
    print('dist/cobbers-opalheart.html: %.2f MB' % (len(page) / 1e6))
