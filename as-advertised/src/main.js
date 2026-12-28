// Ties it together: input, the frame loop, and moving between menu and road.

import { Stage } from './view/stage.js';
import { Sim } from './sim/sim.js';
import { DemoBot } from './sim/bot.js';
import { LEVEL_COUNT, buildEndless, buildLevel } from './sim/levels.js';
import { ROAD_HALF, TICK } from './sim/rules.js';
import { Audio } from './audio.js';
import { Save } from './save.js';
import { Panels } from './ui/panels.js';
import { picture } from './ui/signs.js';

const $ = id => document.getElementById(id);
const EDGE = ROAD_HALF - 0.35;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

class Game {
  constructor() {
    this.save = new Save();
    this.audio = new Audio(this.save.data.settings);
    this.panels = new Panels($('panel'), this);
    this.stage = new Stage($('view'));
    this.stage.settings = this.save.data.settings;
    this.sim = new Sim(null, { loud: true });
    this.mode = 'home';            // home, warned, running, paused, over
    this.target = 0;
    this.spare = 0;                // time not yet simulated
    this.slow = 0;                 // seconds of slow motion left
    this.tries = {};
    this.ratio = Math.min(window.devicePixelRatio || 1, 2);
    this.pace = { sum: 0, count: 0, before: 0, settled: false };
    this.fit();
    this.listen();
    this.save.onSync = () => { if (this.mode === 'home') this.refreshHome(); };
    this.goHome();
    requestAnimationFrame(t => { this.last = t; this.frame(t); });
  }

  // --- Moving between screens --------------------------------------------------

  goHome() {
    this.panels.close();
    this.mode = 'home';
    this.audio.music(false);
    $('hud').hidden = $('hint').hidden = true;
    $('home').hidden = false;
    this.refreshHome();
    this.frameDemo();
    this.startDemo();
  }

  // Keeps the demo squad in the gap between the sign and the buttons.
  frameDemo() {
    const sign = $('home').querySelector('.post').getBoundingClientRect();
    const nav = $('home').querySelector('nav').getBoundingClientRect();
    const beside = nav.left >= sign.right;       // a phone held sideways
    this.stage.frameSquadAt(beside ? null : (sign.bottom + (nav.top - sign.bottom) * 0.68) / window.innerHeight);
  }

  refreshHome() {
    this.nextLevel = this.save.reached(LEVEL_COUNT);
    $('play').textContent = this.save.data.levels[LEVEL_COUNT]?.stars ? 'Play level 50 again' : `Play level ${this.nextLevel}`;
    for (const id of ['play', 'open-levels', 'play-endless']) $(id).disabled = false;
  }

  startDemo() {
    const level = buildLevel(this.nextLevel);
    this.demo = new DemoBot(1 + Math.floor(Math.random() * 1e6));
    this.load(level);
  }

  load(level) {
    this.level = level;
    this.sim.load(level);
    this.stage.setPlace(level.chapter);
    this.stage.reset(this.sim);
    this.target = 0;
    this.spare = 0;
    this.slow = 0;
    this.moveOn = 0;               // seconds until endless changes scenery
    this.endedAt = 0;
  }

  play(n) { this.enter(() => buildLevel(Math.min(LEVEL_COUNT, Number(n)))); }
  startEndless() { this.enter(() => buildEndless((Math.random() * 2 ** 31) | 0)); }

  enter(make) {
    this.demo = null;
    this.curtain(() => {
      const level = make();
      this.load(level);
      this.panels.close();
      this.stage.frameSquadAt(null);
      $('home').hidden = $('hint').hidden = true;
      $('hud').hidden = false;
      $('hud').classList.toggle('endless', level.id === 'endless');
      $('hud-level').textContent = level.id === 'endless' ? '0 m' : level.id;
      const sign = level.debut;
      if (sign && !this.save.data.seen[sign]) {
        this.mode = 'warned';
        this.panels.warning(sign);
      } else this.begin();
    });
  }

  begin() {
    if (this.level.debut) this.save.markSeen(this.level.debut);
    this.panels.close();
    this.mode = 'running';
    this.spare = 0;
    $('hint').hidden = this.level.id !== 1 || this.save.data.levels[1]?.stars > 0;
    this.audio.music(true, 0);
  }

  curtain(change) {
    if (calm) { change(); return; }
    $('curtain').classList.add('shut');
    setTimeout(() => { try { change(); } finally { $('curtain').classList.remove('shut'); } }, 170);
  }

  restart() { if (this.level.id === 'endless') this.startEndless(); else this.play(this.level.id); }
  levels() { this.goHome(); this.panels.levels(); }
  skip(n) { this.save.skip(Number(n)); this.play(Number(n) + 1); }

  pause() {
    if (this.mode !== 'running') return;
    this.mode = 'paused';
    this.audio.music(false);
    this.panels.paused();
  }
  resume() { this.panels.close(); this.mode = 'running'; this.spare = 0; this.audio.music(true, this.audio.heat); }

  set(key, value) {
    this.save.data.settings[key] = value;
    this.save.write();
    this.audio.wake();
    this.audio.apply();
  }
  askWipe() { this.panels.settings(true); }
  wipe() { this.save.clear(); this.goHome(); }

  finish() {
    this.mode = 'over';
    this.audio.music(false);
    const { sim, level } = this;
    if (level.id === 'endless') {
      const metres = Math.floor(sim.dist), best = this.save.data.endless;
      this.save.recordEndless(metres);
      this.audio.lost();
      this.panels.endlessOver({ metres, best: Math.max(best, metres), record: metres > best, lost: sim.lost, bosses: sim.bossesDown });
      return;
    }
    if (sim.status === 'won') {
      const { two, three } = level.stars;
      const stars = sim.n >= three ? 3 : sim.n >= two ? 2 : 1;
      this.save.record(level.id, stars, sim.n);
      this.tries[level.id] = 0;
      this.audio.won(stars);
      this.panels.won({ level: level.id, stars, left: sim.n, best: this.save.data.levels[level.id].left, two, three, lost: sim.lost, last: level.id === LEVEL_COUNT });
      return;
    }
    const tries = this.tries[level.id] = (this.tries[level.id] || 0) + 1;
    this.audio.lost();
    this.panels.lost({
      level: level.id, percent: Math.round(sim.progress() * 100), lost: sim.lost, tries,
      canSkip: tries >= 5 && level.id < LEVEL_COUNT && level.id >= this.save.reached(LEVEL_COUNT),
    });
  }

  // --- Frame loop ----------------------------------------------------------------

  frame(now) {
    requestAnimationFrame(t => this.frame(t));
    const real = Math.min(0.1, Math.max(0, (now - this.last) / 1000));
    this.last = now;
    this.watchPace(real);
    const live = this.mode === 'running' || this.mode === 'home';
    let dt = Math.min(0.05, real);
    if (this.slow > 0) { this.slow -= real; dt *= 0.3; }
    if (live && this.sim.status === 'running') this.simulate(dt);
    if (this.mode === 'warned' || this.mode === 'paused') dt = 0;

    this.stage.render(this.sim, dt, this.sim.status === 'running' ? this.spare : 0);
    if (this.mode === 'running') { this.audio.react(this.sim); this.buzz(); this.showProgress(); }
    if (this.sim.feed.some(e => e.type === 'bossdown')) {
      this.slow = calm ? 0 : 0.9;
      if (this.level.placeOf) this.moveOn = 2.2;
    }
    if (this.mode === 'running' && this.moveOn > 0 && (this.moveOn -= dt) <= 0) {
      const { level } = this;
      this.curtain(() => { if (this.level === level) this.stage.setPlace(level.placeOf(this.sim.bossesDown)); });
    }
    this.sim.feed.length = 0;
    this.audio.tick();
    if (live && this.sim.status !== 'running') this.afterEnd(real);
  }

  simulate(dt) {
    this.spare += dt;
    while (this.spare >= TICK && this.sim.status === 'running') {
      this.spare -= TICK;
      this.level.extend?.(this.sim.dist);
      if (this.keys) this.target = clampX(this.target + this.keys * 9 * TICK);
      this.sim.step(this.demo ? this.demo.steer(this.sim) : this.target);
    }
  }

  // Let the last moment play out before the result covers it.
  afterEnd(real) {
    this.endedAt += real;
    if (this.mode === 'home') { if (this.endedAt > 1.6) this.startDemo(); return; }
    if (this.endedAt > (this.sim.status === 'won' ? 0.25 : 0.9)) this.finish();
  }

  showProgress() {
    const { sim } = this;
    if (this.level.id === 'endless') $('hud-level').textContent = `${Math.floor(sim.dist).toLocaleString('en-AU')} m`;
    else $('hud-track').firstElementChild.style.width = `calc((100% - 28px) * ${sim.progress().toFixed(3)})`;
    this.audio.heat = sim.boss ? 2 : sim.foes > 12 ? 1 : 0;
  }

  buzz() {
    if (!navigator.vibrate || !this.save.data.settings.buzz) return;
    let ms = 0;
    for (const e of this.sim.feed) {
      if (e.type === 'gate') ms = Math.max(ms, e.a < 0 ? 45 : 14);
      else if (e.type === 'smash' || e.type === 'boom') ms = Math.max(ms, 22);
      else if (e.type === 'strike') ms = Math.max(ms, 50);
      else if (e.type === 'fall') ms = Math.max(ms, 10);
      else if (e.type === 'bossdown') ms = 180;
    }
    if (ms) navigator.vibrate(ms);
  }

  // Phones vary wildly: if frames run long, draw fewer pixels rather than drop frames.
  // If that does not help, the limit lies elsewhere (battery saver holds phones to
  // 30 frames a second), so the sharpness goes back up and stays there.
  watchPace(real) {
    const p = this.pace;
    if (p.settled || real <= 0 || real > 0.09 || document.hidden) return;
    p.sum += real;
    if (++p.count < 50) return;
    const mean = p.sum / p.count;
    p.sum = p.count = 0;
    if (p.before && mean > p.before * 0.92) { this.ratio += 0.25; p.settled = true; this.fit(); return; }
    p.before = 0;
    if (mean > 0.0215 && this.ratio > 1.24) { p.before = mean; this.ratio -= 0.25; this.fit(); }
  }

  fit() {
    const w = window.innerWidth, h = window.innerHeight;
    if (!w || !h) return;
    this.stage.resize(w, h, this.ratio);
    this.unitsPerPixel = this.stage.roadUnitsAcross() / w;
    if (!$('home').hidden) this.frameDemo();
  }

  // --- Input -------------------------------------------------------------------------

  listen() {
    const view = $('view');
    let finger = null, lastX = 0;
    view.addEventListener('pointerdown', e => {
      this.audio.wake();
      if (this.mode !== 'running') return;
      finger = e.pointerId;
      lastX = e.clientX;
      $('hint').hidden = true;
      try { view.setPointerCapture(e.pointerId); } catch { /* pointer already gone */ }
    });
    view.addEventListener('pointermove', e => {
      if (this.mode !== 'running') return;
      if (e.pointerType === 'mouse') {           // a mouse simply points
        this.target = clampX((e.clientX - window.innerWidth / 2) * this.unitsPerPixel * 1.05);
        $('hint').hidden = true;
        return;
      }
      if (e.pointerId !== finger) return;
      this.target = clampX(this.target + (e.clientX - lastX) * this.unitsPerPixel * this.save.data.settings.reach);
      lastX = e.clientX;
    });
    const lift = e => { if (e.pointerId === finger) finger = null; };
    view.addEventListener('pointerup', lift);
    view.addEventListener('pointercancel', lift);
    for (const type of ['touchstart', 'touchmove']) view.addEventListener(type, e => e.preventDefault(), { passive: false });
    view.addEventListener('contextmenu', e => e.preventDefault());

    const held = new Set();
    addEventListener('keydown', e => {
      if (['ArrowLeft', 'KeyA', 'ArrowRight', 'KeyD'].includes(e.code)) { held.add(e.code); if (this.mode === 'running') $('hint').hidden = true; }
      if ((e.code === 'Escape' || e.code === 'KeyP') && !e.repeat) { if (this.mode === 'running') this.pause(); else if (this.mode === 'paused') this.resume(); }
      this.keys = steerKeys(held);
    });
    addEventListener('keyup', e => { held.delete(e.code); this.keys = steerKeys(held); });

    $('play').addEventListener('click', () => { this.tap(); this.play(this.nextLevel); });
    $('play-endless').addEventListener('click', () => { this.tap(); this.startEndless(); });
    $('open-levels').addEventListener('click', () => { this.tap(); this.panels.levels(); });
    $('open-settings').addEventListener('click', () => { this.tap(); this.panels.settings(); });
    $('pause').addEventListener('click', () => { this.tap(); this.pause(); });

    addEventListener('resize', () => this.fit());
    addEventListener('blur', () => { held.clear(); this.keys = 0; });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { this.pause(); this.audio.sleep(); } else if (this.audio.ctx) this.audio.wake();
    });
    view.addEventListener('webglcontextlost', e => { e.preventDefault(); this.pause(); });
  }

  tap() { this.audio.wake(); this.audio.tap(); }
}

const clampX = x => Math.max(-EDGE, Math.min(EDGE, x));
const steerKeys = held => (held.has('ArrowRight') || held.has('KeyD') ? 1 : 0) - (held.has('ArrowLeft') || held.has('KeyA') ? 1 : 0);

$('home-sign').innerHTML = picture('horde');
try {
  // Numbers on the road are drawn with the web font. If it is slow, start without it.
  const face = document.fonts.load('900 40px Overpass').catch(() => {});
  const late = await Promise.race([face.then(() => false), new Promise(r => setTimeout(r, 2500, true))]);
  window.game = new Game();
  if (late) face.then(() => window.game.stage.letters.redraw());
} catch (error) {
  console.error(error);
  $('play').textContent = 'Cannot start';
  $('open-settings').hidden = true;
  $('home-note').classList.add('trouble');
  $('home-note').textContent = 'This browser could not start 3D graphics (WebGL 2). Updating it, or trying Chrome or Safari, usually fixes that.';
}
