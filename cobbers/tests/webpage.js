// node tests/webpage.js [pictures dir]  - plays the first minutes of dist/<file>.html in Chromium the way a person
// would: thumbs on a phone, then the keyboard; checks sound, the automatic save, reload, and copying saves out and in
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const word = k => require('fs').readFileSync(path.resolve(__dirname, '../game.txt'), 'utf8').match(RegExp('^' + k + ' +(\\S+)', 'm'))[1];
const page_ = 'file://' + path.resolve(__dirname, '../dist/' + word('file') + '.html'), pics = process.argv[2];
let bad = 0;
const check = (ok, what) => { console.log((ok ? 'ok    ' : 'FAIL  ') + what); if (!ok) bad++; };
const look = p => p.evaluate(() => { const c = document.getElementById('lcd'); return c.toDataURL(); });
const bar = p => p.evaluate(() => document.getElementById('say').textContent);

async function phone(browser) {
  const c = await browser.newContext({ viewport: { width: 390, height: 664 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, acceptDownloads: true });
  const p = await c.newPage(), errors = [];
  p.setDefaultTimeout(8000);
  p.on('pageerror', e => errors.push(e.message)); p.on('console', m => m.type() === 'error' && errors.push(m.text()));
  await p.addInitScript(() => { // note when each piece of sound is due
    self.pieces = []; const S = AudioBufferSourceNode.prototype, go = S.start;
    S.start = function (t) { let top = 0; for (const v of this.buffer.getChannelData(0)) top = Math.max(top, Math.abs(v)); pieces.push([t, this.buffer.duration, top, this.context.currentTime]); return go.call(this, t); };
  });
  await p.goto(page_); await p.waitForFunction(() => document.getElementById('say').textContent.startsWith('Tap'));
  const cdp = await c.newCDPSession(p), spot = async (id, dx = 0, dy = 0) => { const b = await p.locator('#' + id).boundingBox(); return { x: b.x + b.width * (.5 + dx), y: b.y + b.height * (.5 + dy) }; };
  const press = async (points, ms) => { await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: points }); await p.waitForTimeout(ms); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await p.waitForTimeout(90); };
  const a = await spot('a'), b = await spot('b'), right = await spot('pad', .35), down = await spot('pad', 0, .35);
  const before = await look(p); await press([a], 60); await p.waitForTimeout(700);
  check(await look(p) !== before, 'a tap on A starts a new game');
  const lit = []; await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ ...right, id: 1 }] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ ...down, id: 1 }] }); await p.waitForTimeout(40);
  lit.push(await p.evaluate(() => [...document.querySelectorAll('#pad .lit')].length));
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ ...down, id: 1 }, { ...b, id: 2 }] }); await p.waitForTimeout(40);
  lit.push(await p.evaluate(() => document.getElementById('b').classList.contains('on') && document.querySelectorAll('#pad .lit').length === 1));
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await p.waitForTimeout(60);
  check(lit[0] === 1 && lit[1], 'a thumb can slide on the pad while another holds B');
  check(await p.evaluate(() => !document.querySelector('.on,.lit')), 'letting go releases everything');
  const sta = await spot('sta'), lcd = await spot('lcd'), t = Date.now(), done = async () => (await bar(p)).startsWith('Saved');
  while (!await done() && Date.now() - t < 60000) { // tap through the talk, then try START, Save, File 1
    for (let i = 0; i < 24; i++) await press([i % 3 ? a : lcd], 30);
    if (pics) await p.screenshot({ path: pics + '/phone-play.png' });
    await press([sta], 50); await p.waitForTimeout(500);
    for (const x of [down, down, down, a]) await press([x], 50);
    await p.waitForTimeout(700); if (pics) await p.screenshot({ path: pics + '/phone-save.png' });
    await press([a], 50); await p.waitForTimeout(1300);
    if (!await done()) for (let i = 0; i < 3; i++) await press([b], 50);
  }
  check(await done(), 'START, Save, File 1 after ' + Math.round((Date.now() - t) / 1000) + ' s: "' + await bar(p) + '"');
  const q = await p.evaluate(() => pieces), gaps = q.slice(1).filter((v, i) => Math.abs(v[0] - q[i][0] - q[i][1]) > 1e-5).length, late = q.filter(v => v[0] < v[3]).length;
  check(q.length > 200 && late === 0 && gaps <= 2, 'sound: ' + q.length + ' pieces, ' + gaps + ' gaps, ' + late + ' late, loudest ' + Math.max(...q.map(v => v[2])).toFixed(2) + ', ahead by ' + (q.reduce((s, v) => s + v[0] - v[3], 0) / q.length * 1000 | 0) + ' ms');
  await p.click('#more'); if (pics) await p.screenshot({ path: pics + '/phone-help.png' });
  const [d] = await Promise.all([p.waitForEvent('download', { timeout: 5000 }), p.click('#out')]), sav = fs.readFileSync(await d.path());
  check(sav.length === 32768 && sav.subarray(1536, 1540).toString() === word('save'), 'Keep a copy gives a 32 KB ' + d.suggestedFilename());
  await p.reload(); await p.waitForFunction(() => document.getElementById('say').textContent.startsWith('Tap')); await p.waitForTimeout(1500);
  const title = await look(p); check(title !== before, 'after a reload the title offers Continue'); if (pics) await p.screenshot({ path: pics + '/phone-continue.png' });
  check(!errors.length, 'no script errors on the phone ' + errors.join(' | '));
  await c.close(); return sav;
}

async function desk(browser, sav) {
  const c = await browser.newContext({ viewport: { width: 1280, height: 760 } }), p = await c.newPage(), errors = [];
  p.setDefaultTimeout(5000);
  p.on('pageerror', e => errors.push(e.message));
  await p.goto(page_); await p.waitForFunction(() => document.getElementById('say').textContent.startsWith('Tap'));
  await p.click('#more');
  await p.setInputFiles('#file', { name: 'x.sav', mimeType: 'application/octet-stream', buffer: Buffer.alloc(32768, 255) }); await p.waitForTimeout(100);
  check((await p.textContent('#note')).toUpperCase().includes('NO ' + word('title') + ' SAVE'), 'a file that is not a save is refused');
  await p.setInputFiles('#file', { name: 'x.sav', mimeType: 'application/octet-stream', buffer: sav }); await p.waitForTimeout(1500);
  check((await bar(p)).startsWith('Save loaded'), 'Load a copy brings a save across');
  const t = await look(p); await p.keyboard.press('KeyX', { delay: 60 }); await p.waitForTimeout(1500);
  const s0 = await look(p); check(s0 !== t, 'X continues the game');
  let moved = 0; for (const k of ['ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowUp']) { const o = await look(p); await p.keyboard.down(k); await p.waitForTimeout(500); await p.keyboard.up(k); await p.waitForTimeout(200); if (await look(p) !== o) moved++; }
  check(moved > 0, 'arrow keys walk (' + moved + ' of 4 directions free)');
  const o = await look(p); await p.keyboard.press('Enter', { delay: 60 }); await p.waitForTimeout(600); check(await look(p) !== o, 'Enter opens the menu'); if (pics) await p.screenshot({ path: pics + '/desk-menu.png' });
  await p.click('#more'); const still = await look(p); await p.waitForTimeout(400); check(await look(p) === still, 'Help pauses the game'); await p.keyboard.press('Escape');
  check(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight), 'nothing spills off the screen');
  check(!errors.length, 'no script errors on the desktop ' + errors.join(' | '));
  await c.close();
}

(async () => {
  const browser = await chromium.launch({ args: ['--autoplay-policy=user-gesture-required'] });
  const sav = process.env.SAVE ? fs.readFileSync(process.env.SAVE) : await phone(browser); // SAVE: a save made by the ROM, see saves.py
  await desk(browser, sav); await browser.close();
  if (pics) fs.writeFileSync(pics + '/web.sav', sav);
  console.log(bad ? bad + ' FAILED' : 'all good'); process.exit(bad ? 1 : 0);
})();
