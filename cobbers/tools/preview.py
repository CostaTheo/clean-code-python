"""python3 tools/preview.py out.png map [map ...]  - draws whole maps with their people, for checking layouts"""

import sys, numpy as np
from PIL import Image, ImageDraw
import content as K, tiles, people, models, build, fx


def render(name, step=None, marks=True):
    if '@' in name:
        name, st = name.split('@')
        step = K.STEPID[st]  # map@step = how it looks at that point of the story
    m = K.MAPS[K.MAPID[name]]
    m = [v for c, v in m['vers'] if c <= (step or 0)][-1]
    r = build.work(('map', {k: m[k] for k in ('lay', 'rows', 'opt', 'let', 'name')}))
    w, h = m['w'] * 2, m['h'] * 2
    px = np.frombuffer(r['tiles'], np.uint8)
    px = np.stack([px & 15, px >> 4], 1).reshape(-1, 8, 8)
    pal = np.zeros((16, 16, 3), np.uint8)
    for i, p in enumerate(r['pal']):
        for j, c in enumerate(p[:16]):
            pal[i, j] = tiles.MASTER[c]
    img = np.zeros((h * 8, w * 8, 3), np.uint8)

    def layer(raw, over):
        mp = np.frombuffer(raw, np.uint16).reshape(h, w)
        for y in range(h):
            for x in range(w):
                e = int(mp[y, x])
                t = px[e & 1023]
                t = t[:, ::-1] if e & 0x400 else t
                t = t[::-1] if e & 0x800 else t
                q = pal[e >> 12][t]
                d = img[y * 8 : y * 8 + 8, x * 8 : x * 8 + 8]
                if over:
                    d[t > 0] = q[t > 0]
                else:
                    d[:] = q

    layer(r['ground'], 0)
    im = Image.fromarray(img)
    s = len(K.STEPS) // 2 if step is None else step
    for e in sorted(m['ents'], key=lambda e: e['y']):
        lo, hi, on, off = K.CONDS[e['cid']]
        if e['type'] not in ('NPC', 'STRAY', 'ITEM') or (not lo <= s <= hi and step is not None):
            continue
        k = K.SPR[e['spr']]
        if k[0] == 'i':
            f = fx.toolbox(k == 'i:gold')[0]
            rgba = np.zeros((16, 16, 4), np.uint8)
            rgba[f > 0] = (255, 120, 40, 255)
            im.paste(Image.fromarray(rgba), (e['x'] * 16, e['y'] * 16), Image.fromarray(rgba))
            continue
        f = (
            build.work(('walk', k[2:]))[[0, 3, 6, 6][e['dir']]]
            if k[0] == 'p'
            else build.work(('model', int(k[2:])))['walk%d' % [0, 3, 6, 6][e['dir']]] if k[0] == 'm' else None
        )
        if f is None:
            continue
        f = f[:, ::-1] if e['dir'] == 3 else f
        rgba = np.zeros(f.shape + (4,), np.uint8)
        rgba[..., :3] = np.array(tiles.MASTER, np.uint8)[f]
        rgba[..., 3] = (f > 0) * 255
        i2 = Image.fromarray(rgba)
        im.paste(i2, (e['x'] * 16 + 8 - f.shape[1] // 2, e['y'] * 16 - 17), i2)
    img = np.array(im)
    layer(r['over'], 1)
    im = Image.fromarray(img)
    if marks:
        d = ImageDraw.Draw(im)
        for k, b in m['box'].items():
            d.text((b[0] * 16 + 3, b[1] * 16 + 2), k, fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
    return im


if __name__ == '__main__':
    K.compile_all()
    ims = [render(n) for n in sys.argv[2:]]
    W = min(1900, sum(i.width + 8 for i in ims))
    x = y = rh = 0
    pos = []
    for i in ims:
        if x + i.width > W:
            x = 0
            y += rh + 8
            rh = 0
        pos.append((x, y))
        x += i.width + 8
        rh = max(rh, i.height)
    sh = Image.new('RGB', (max(W, max(i.width for i in ims)), y + rh), (30, 30, 40))
    [sh.paste(i, p) for i, p in zip(ims, pos)]
    sh.save(sys.argv[1])
    print(sh.size)
