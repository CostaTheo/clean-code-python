// Builds every level. A level is a fixed list of items, each with the distance
// at which it appears. It is generated from the level number alone, so level 23
// is identical on every attempt and every device.
//
// The builder walks a "reference squad" down the road: a player who makes
// sensible choices and leaks a few soldiers. Crowd health and gate values are set
// against that reference, never against the real player.

import { BARREL_R, FOE, FOES, GUN, GUNS, SPAWN_Z, STEER, focus, squadRadius } from './rules.js';
import { makeRng } from './rng.js';
import { TUNING } from './tuning.js';

export const LEVEL_COUNT = 50;
export const CHAPTERS = ['Harbour crossing', 'Red highway', 'High country', 'Night market', 'Storm jetty'];
export const chapterOf = n => Math.min(CHAPTERS.length - 1, Math.floor((n - 1) / 10));

const lerp = (a, b, t) => a + (b - a) * t;
const clamp01 = t => Math.max(0, Math.min(1, t));
const pieceCount = n => 7 + Math.floor(n / 4.2);
const startSize = n => (n < 2 ? 2 : n < 6 ? 3 : n < 11 ? 4 : n < 21 ? 5 : n < 31 ? 7 : n < 41 ? 8 : 10);

// Which set pieces may appear, from which level, and how often.
// `grow` pieces hand out power; `press` pieces take it away.
const PIECES = [
  { id: 'barrels',  role: 'grow',  from: 1,  weight: 3 },
  { id: 'choice',   role: 'grow',  from: 1,  weight: 4 },
  { id: 'charge',   role: 'grow',  from: 2,  weight: 3 },
  { id: 'dilemma',  role: 'grow',  from: 3,  weight: 5 },
  { id: 'train',    role: 'grow',  from: 4,  weight: 3 },
  { id: 'sliders',  role: 'grow',  from: 16, weight: 3 },
  { id: 'swarm',    role: 'press', from: 1,  weight: 3 },
  { id: 'bouncers', role: 'press', from: 5,  weight: 3 },
  { id: 'runners',  role: 'press', from: 6,  weight: 3 },
  { id: 'blades',   role: 'press', from: 8,  weight: 2 },
  { id: 'hardhats', role: 'press', from: 11, weight: 3 },
  { id: 'drums',    role: 'press', from: 13, weight: 3 },
  { id: 'giants',   role: 'press', from: 14, weight: 2 },
  { id: 'gassers',  role: 'press', from: 21, weight: 3 },
  { id: 'spitters', role: 'press', from: 31, weight: 3 },
];

// The first level to feature something new always includes it, with a warning sign.
export const DEBUTS = {
  2: 'charge', 3: 'dilemma', 4: 'train', 5: 'bouncers', 6: 'runners', 8: 'blades', 11: 'hardhats',
  13: 'drums', 14: 'giants', 16: 'sliders', 21: 'gassers', 31: 'spitters',
};

// Guns handed out along the way, by chapter. Later entries are stronger.
const ARMOURY = [
  [['smg'], ['rifle', 'shotgun']],
  [['smg', 'rifle'], ['shotgun', 'minigun']],
  [['rifle', 'shotgun'], ['minigun', 'flamer']],
  [['rifle', 'minigun'], ['flamer', 'rocket']],
  [['minigun', 'shotgun'], ['rocket', 'flamer'], ['laser']],
];
const LAP_GUNS = [['smg', 'rifle'], ['shotgun', 'minigun'], ['flamer', 'rocket'], ['laser']];
const GUN_STOPS = [0.22, 0.52, 0.76];           // how far through a level each gun turns up
const CARRIERS = ['barrels', 'dilemma'];        // the set pieces that can hold one
const BOSS_PACE = 1.5;

export function buildLevel(n, tune = TUNING[n] || { threat: 1, two: 0, three: 0 }) {
  const course = new Course(n, tune.threat);
  course.runUp();
  for (const id of course.plan(course.total)) course.lay(id);
  course.lay('finale');
  return course.finish(tune);
}

// Endless keeps bolting on road for as long as the squad survives. Each lap ends
// with a boss, presses 30% harder than the last and moves on to the next place. The
// first few also bring a stronger gun.
export function buildEndless(seed) {
  const course = new Course(12, 1, seed), first = Math.abs(seed) % CHAPTERS.length;
  const placeOf = lap => (first + lap) % CHAPTERS.length;
  course.chapter = placeOf(0);
  course.endless = true;
  course.goalN = 220;
  course.runUp();
  const level = course.finish({ two: 0, three: 0 });
  level.id = 'endless';
  level.length = Infinity;
  level.placeOf = placeOf;
  level.extend = dist => {
    while (course.at - dist < 160) {
      course.chapter = placeOf(course.lap++);
      course.n = Math.min(LEVEL_COUNT, 8 + course.lap * 4);
      course.pressure = 0.7 * Math.pow(1.3, course.lap - 1);
      course.guns = course.lap <= LAP_GUNS.length ? [course.rng.pick(LAP_GUNS[course.lap - 1])] : [];
      for (const id of course.plan(7)) course.lay(id);
      course.lay('finale');
      course.sort();
    }
  };
  level.extend(0);
  return level;
}

function weighted(options, rng) {
  let roll = rng.next() * options.reduce((sum, p) => sum + p.weight, 0);
  for (const p of options) if ((roll -= p.weight) < 0) return p.id;
  return options[options.length - 1].id;
}

class Course {
  constructor(n, threat, seed = n * 7919 + 17) {
    this.n = n;
    this.rng = makeRng(seed);
    this.seed = seed;
    this.items = [];
    this.pieces = [];
    this.at = 0;                   // arrival distance of the next free stretch
    this.lap = 0;
    this.pair = 1;
    this.chapter = chapterOf(n);
    const t = clamp01((n - 1) / (LEVEL_COUNT - 1));
    this.threat = threat;
    this.pressure = lerp(0.5, 0.95, Math.pow(t, 0.8)) * threat;
    this.total = pieceCount(n);
    this.speed = lerp(5.0, 6.2, t);
    this.start = { n: startSize(n), gun: GUN.pistol };
    this.goalN = 24 + n * 3;       // head count a sensible run reaches
    const { power } = GUNS[this.start.gun];
    this.ref = { n: this.start.n, gun: this.start.gun, single: power, crowd: power };
    this.guns = ARMOURY[this.chapter].map(tier => this.rng.pick(tier));
    this.gunStops = [];
  }

  // Picks the order of the set pieces: two steps forward, one step back, as the
  // ads would have it.
  plan(total) {
    const { n, rng } = this;
    const open = role => PIECES.filter(p => p.role === role && p.from <= n);
    const grows = id => PIECES.find(p => p.id === id).role === 'grow';
    const ids = [n === 1 ? 'barrels' : rng.pick(['barrels', 'choice'])];
    while (ids.length < total) {
      const role = ids.length % 5 === 2 || ids.length % 5 === 4 ? 'press' : 'grow';
      const recent = ids.slice(1).slice(-2);
      const fresh = open(role).filter(p => !recent.includes(p.id));
      ids.push(weighted(fresh.length ? fresh : open(role), rng));
    }
    const debut = this.endless ? null : DEBUTS[n];
    if (debut && !ids.includes(debut)) ids[grows(debut) ? 1 : 2] = debut;

    // Every gun needs somewhere to be found, soon after its stop.
    const stops = this.guns.map((_, i) => Math.round(total * GUN_STOPS[i]));
    for (const stop of stops) {
      if (ids.some((id, i) => i >= stop && i <= stop + 2 && CARRIERS.includes(id))) continue;
      const i = ids.findIndex((id, k) => k >= stop && grows(id) && id !== debut);
      if (i >= 0) ids[i] = n < 3 ? 'barrels' : rng.pick(CARRIERS);
    }
    this.gunStops = stops.map(stop => this.pieces.length + stop);
    return ids;
  }

  // --- Reference squad -------------------------------------------------------

  power() { return this.ref.n * this.ref.single; }       // per second, against one target
  might() { return this.ref.n * this.ref.crowd; }        // per second, against a horde

  // The road does not assume a new gun straight away. Whoever picked it up gets a
  // stretch of tearing through everything; whoever missed it gets time to recover.
  settleIn(share) {
    const { power, crowd = 1 } = GUNS[this.ref.gun];
    this.ref.single = lerp(this.ref.single, power, share);
    this.ref.crowd = lerp(this.ref.crowd, power * crowd, share);
  }

  // Damage the reference squad deals over `seconds` of steady fire, scaled by how
  // hard the level leans on it. Every level starts gently and tightens as it goes.
  budget(seconds) {
    const ramp = this.endless ? 1 : lerp(0.42, 1.3, Math.pow(clamp01((this.pieces.length - 1) / this.total), 0.8));
    return this.might() * seconds * this.pressure * ramp;
  }

  // How many recruits the next piece should offer to keep the reference squad on a
  // steady climb from its starting size to its goal. On the endless road the climb
  // flattens out as it nears a full squad.
  gain() {
    const done = this.pieces.length;
    const k = this.endless ? 1 - Math.exp(-done / 10) : Math.pow(clamp01(done / (this.total * 0.9)), 0.8);
    const want = this.start.n * Math.pow(this.goalN / this.start.n, k) - this.ref.n;
    return Math.max(1, Math.round(Math.max(this.ref.n * 0.15, want)));
  }

  add(count) { this.ref.n = Math.max(1, Math.min(240, this.ref.n + count)); }
  leak(count) { this.ref.n = Math.max(1, this.ref.n - count * 0.05); }

  // How many bodies to spread a stretch of damage over: a proper crowd, but never
  // so many that a single hit is not enough to drop the weakest of them.
  crowd(seconds) {
    const t = clamp01(this.at / 260);
    const looks = seconds * lerp(8, lerp(20, 36, clamp01(this.n / 40)), t);
    return Math.round(Math.max(3, Math.min(looks, this.budget(seconds))));
  }

  // --- Placing things ----------------------------------------------------------

  // Things that sit on the road reach the squad after exactly `d` units of jogging.
  still(d, item) { this.items.push({ ...item, at: d - SPAWN_Z }); }

  // Foes also walk, so they start further back to arrive at the same moment.
  horde(d, { type, mix, count, hp, x0, x1, gap }) {
    if (count < 1) return;
    const pace = FOES[mix ? mix[0] : type].pace;
    this.items.push({ kind: 'horde', type, mix, count, hp, x0, x1, gap, at: d + (SPAWN_Z * pace) / (this.speed + pace) - SPAWN_Z });
  }

  gate(d, side, op, val, extra = {}) {
    this.still(d, { kind: 'gate', x: side * 2, x0: side * 2, w: 4, op, val, min: val, max: val, cost: 0, pair: 0, ...extra });
  }

  pairOf(d, left, right) {
    const pair = this.pair++;
    this.gate(d, -1, left.op, left.val, { ...left, pair });
    this.gate(d, 1, right.op, right.val, { ...right, pair });
  }

  // A gate worth shooting: starts at `val`, climbs to `max` after `seconds` of fire.
  shootable(val, max, seconds) {
    const damage = this.power() * seconds * focus(this.ref.n, 1.9);
    return { op: 'add', val, min: val, max, cost: Math.max(0.5, damage / (max - val)) };
  }

  barrel(d, x, seconds, give) {
    const hp = Math.max(4, Math.round(this.power() * seconds * focus(this.ref.n, BARREL_R)));
    this.still(d, { kind: 'barrel', x, hp, give });
  }

  // The next gun, if its stop has come up.
  nextGun() {
    if (!this.guns.length || this.pieces.length - 1 < this.gunStops[0]) return null;
    this.gunStops.shift();
    return GUN[this.guns.shift()];
  }

  walkers(d, seconds, x0, x1, share = 1, mix = null) {
    const count = Math.max(3, Math.round(this.crowd(seconds) * share));
    const weight = mix ? mix.reduce((s, t) => s + FOES[t].hp, 0) / mix.length : 1;
    const hp = Math.max(0.6, (this.budget(seconds) * share) / count / weight);
    this.horde(d, { type: FOE.walker, mix, count, hp, x0, x1 });
    this.leak(count * 0.7);
  }

  // --- Set pieces -------------------------------------------------------------

  runUp() { this.at = 18; }

  lay(id) {
    this.settleIn(id === 'finale' ? 1 : 0.5);
    this.pieces.push({ id, at: this.at, n: this.ref.n, power: this.power() });
    this[id]();
  }

  // Three barrels abreast. You will not have time for all of them.
  barrels() {
    const { rng } = this;
    const seconds = 3.6;
    const gun = this.nextGun();
    const g = this.gain();
    const gifts = [{ squad: Math.max(1, Math.round(g * 0.55)) }, { squad: Math.max(1, Math.round(g * 0.8)) }];
    gifts.splice(rng.int(0, 2), 0, gun !== null ? { gun } : { squad: Math.max(1, Math.round(g * 0.45)) });
    const xs = [-2.7, 0, 2.7];
    gifts.forEach((give, i) => {
      const worth = give.gun !== undefined ? 1.25 : give.squad / g;
      this.barrel(this.at + 13, xs[i], seconds * lerp(0.22, 0.42, worth) * lerp(0.8, 1.15, clamp01(this.n / 40)), give);
    });
    this.add(Math.round(g * 0.95));
    if (gun !== null) this.ref.gun = gun;
    if (this.n > 2) this.walkers(this.at + 21, 1.3, -3, 3);
    this.at += seconds * this.speed + 4;
  }

  // Two gates, one mistake. Neither can be shot.
  choice() {
    const { rng } = this;
    const N = Math.round(this.ref.n), g = this.gain();
    const roll = rng.next();
    let good, other;
    if (roll < 0.34 && N >= 4 && N * 2 < this.goalN * 1.3) {
      // Is x2 better than +k? Depends how many you have left.
      const times = N * 3 < this.goalN * 0.6 && rng.chance(0.5) ? 3 : 2;
      good = { op: 'mul', val: times };
      other = { op: 'add', val: Math.max(2, Math.round(N * (times - 1) * rng.pick([0.6, 0.8, 1.2, 1.4]))) };
    } else if (roll < 0.62) {
      good = { op: 'add', val: g };
      other = { op: 'add', val: -Math.max(1, Math.round(N * rng.range(0.25, 0.5))) };
    } else if (roll < 0.8 && N >= 8) {
      good = { op: 'add', val: Math.max(1, Math.round(g * 0.9)) };
      other = { op: 'div', val: 2 };
    } else {
      good = { op: 'add', val: g };
      other = { op: rng.pick(['rate', 'dmg']), val: rng.pick([10, 15, 20]) };
    }
    if (rng.chance(0.5)) this.pairOf(this.at + 12, good, other); else this.pairOf(this.at + 12, other, good);
    this.walkers(this.at + 5, 1.7, -3.2, 3.2, 0.7);
    this.add(good.op === 'mul' ? Math.max(N * (good.val - 1), other.val) : good.val);
    this.at += 14;
  }

  // A red gate that turns blue if you put enough fire into it.
  charge() {
    const { rng } = this;
    const g = this.gain(), side = rng.side();
    const debt = Math.max(1, Math.round(this.ref.n * rng.range(0.3, 0.7)));
    const best = Math.max(2, Math.round(g * 1.35));
    const pair = this.pair++;
    const seconds = lerp(1.7, 2.5, clamp01(this.n / 50));
    this.gate(this.at + 14, side, 'add', -debt, { ...this.shootable(-debt, best, seconds), pair });
    this.gate(this.at + 14, -side, 'add', Math.max(1, Math.round(g * 0.4)), { pair });
    this.walkers(this.at + 18, 2.0, -3.3, 3.3, 0.75);
    this.add(g);
    this.at += 19;
  }

  // The shot every ad opens with: rewards in one lane, the horde in the other.
  dilemma() {
    const { rng } = this;
    const side = rng.side(), g = this.gain();
    const gun = this.nextGun();
    const seconds = 4.6;
    this.barrel(this.at + 13, side * 2, seconds * 0.2, { squad: Math.max(1, Math.round(g * 0.6)) });
    this.barrel(this.at + 22, side * 2, seconds * (gun !== null ? 0.3 : 0.2), gun !== null ? { gun } : { squad: Math.max(1, Math.round(g * 0.7)) });
    const inner = -side * 0.7, outer = -side * 3.4;
    this.walkers(this.at + 15, seconds * 0.62, Math.min(inner, outer), Math.max(inner, outer), 1, this.blend());
    this.add(Math.round(g * (gun !== null ? 0.6 : 1.1)));
    if (gun !== null) this.ref.gun = gun;
    this.at += seconds * this.speed + 1;
  }

  // A run of small gates in one lane while a column marches down the other.
  train() {
    const { rng } = this;
    const side = rng.side(), g = this.gain();
    const cars = 5, each = Math.max(1, Math.round((g * 1.25) / cars));
    for (let k = 0; k < cars; k++) {
      this.gate(this.at + 10 + k * 3.4, side, 'add', each > 2 ? 1 : 0, this.shootable(each > 2 ? 1 : 0, each + 1, 0.34));
    }
    const inner = -side * 0.8, outer = -side * 3.4;
    this.walkers(this.at + 13, 2.7, Math.min(inner, outer), Math.max(inner, outer), 1, this.blend());
    this.add(g);
    this.at += 25;
  }

  // Gates that will not stand still.
  sliders() {
    const { rng } = this;
    const g = this.gain(), swing = rng.range(1.3, 1.9);
    const good = this.shootable(Math.max(1, Math.round(g * 0.5)), Math.round(g * 1.2) + 1, 1.4);
    const bad = Math.max(2, Math.round(this.ref.n * 0.4));
    const pair = this.pair++, phase = rng.range(0, 6);
    const slim = { kind: 'gate', x: 0, x0: 0, w: 2.6, sway: 2.6, swing, pair };
    // One runs just behind the other so the numbers stay readable as they cross.
    const back = rng.chance(0.5) ? 1.3 : 0;
    this.still(this.at + 12 + back, { ...slim, phase, ...good });
    this.still(this.at + 13.3 - back, { ...slim, phase: phase + Math.PI, op: 'add', val: -bad, min: -bad, max: -bad, cost: 0 });
    this.walkers(this.at + 17, 1.7, -3.2, 3.2, 0.7);
    this.add(g);
    this.at += 18;
  }

  swarm() {
    const seconds = 3.0;
    this.walkers(this.at + 11, seconds, -3.4, 3.4, 1.05, this.blend());
    this.at += seconds * this.speed + 1;
  }

  bouncers() {
    const { rng } = this;
    const seconds = 3.2, count = this.n < 9 ? 1 : this.n < 26 ? 2 : 3;
    const hp = (this.budget(seconds) * 0.62) / count / FOES[FOE.brute].hp;
    const side = rng.side();
    for (let k = 0; k < count; k++) {
      const x = count === 1 ? side * 2 : side * (k === 0 ? 2 : k === 1 ? -2 : 0);
      this.horde(this.at + 11 + k * 5, { type: FOE.brute, count: 1, hp, x0: x, x1: x });
    }
    this.walkers(this.at + 9, seconds * 0.45, -3.2, 3.2);
    this.leak(count * 3);
    this.at += seconds * this.speed + 2;
  }

  runners() {
    const { rng } = this;
    const packs = this.n < 12 ? 2 : 3;
    let side = rng.side();
    for (let k = 0; k < packs; k++) {
      const count = Math.round(this.crowd(1.5) * 0.85) + 3;
      const hp = Math.max(0.6, (this.budget(1.25) * 0.8) / count / FOES[FOE.runner].hp);
      this.horde(this.at + 8 + k * 6.5, { type: FOE.runner, count, hp, x0: side > 0 ? 0.6 : -3.4, x1: side > 0 ? 3.4 : -0.6 });
      this.leak(count * 0.8);
      side = -side;
    }
    this.at += packs * 6.5 + 4;
  }

  // Saws swap sides. The gap always leaves time for the whole squad to clear one
  // and cross the road before the next, however big the squad is.
  blades() {
    const { rng } = this;
    const count = this.n < 20 ? 2 : 3;
    const gap = 2 * squadRadius(this.ref.n * 1.4) + this.speed * (4 / STEER + 0.45);
    let side = rng.side();
    for (let k = 0; k < count; k++) {
      this.still(this.at + 9 + k * gap, {
        kind: 'blade', x0: side * 2.1, amp: this.n < 14 ? 1.2 : 1.7,
        swing: rng.range(1.0, 1.5) + this.n * 0.01, phase: rng.range(0, 6),
      });
      side = -side;
    }
    this.walkers(this.at + 9 + gap * 1.5, 1.9, -3.2, 3.2, 0.8);
    this.at += 9 + (count - 1) * gap + 4;
  }

  hardhats() {
    const seconds = 3.2;
    const count = Math.round(this.crowd(seconds) * 0.62);
    const hp = (this.budget(seconds) * 0.72) / count / FOES[FOE.tradie].hp;
    this.horde(this.at + 11, { type: FOE.tradie, count, hp, x0: -3.2, x1: 3.2 });
    this.walkers(this.at + 17, 1.0, -3, 3, 0.7);
    this.leak(count * 0.6);
    this.at += seconds * this.speed + 4;
  }

  // More than you can shoot, plus a red drum that evens it out.
  drums() {
    const { rng } = this;
    const seconds = 3.6;
    const count = Math.round(this.crowd(seconds) * 1.3);
    const hp = Math.max(0.6, (this.budget(seconds) * 1.45) / count);
    const lead = this.at + 12;
    this.horde(lead, { type: FOE.walker, count, hp, x0: -3.4, x1: 3.4, gap: 0.6 });
    // The horde overtakes the drums roughly 13 units out.
    const first = rng.side();
    for (let k = 0; k < 2; k++) {
      this.still(lead + 3.6 + k * 2.6, { kind: 'drum', x: (k ? -first : first) * rng.range(1, 2.3), hp: Math.max(3, this.power() * 0.16), power: hp * 5 });
    }
    this.leak(count * 0.7);
    this.at += seconds * this.speed + 3;
  }

  giants() {
    const { rng } = this;
    const seconds = 4.4, side = rng.side(), g = this.gain();
    this.horde(this.at + 18, { type: FOE.giant, count: 1, hp: this.budget(seconds) * 0.72 * focus(this.ref.n, 1.25), x0: side * 2, x1: side * 2 });
    this.barrel(this.at + 15, -side * 2.2, 0.8, { squad: Math.max(1, Math.round(g * 0.7)) });
    this.walkers(this.at + 10, 1.4, -3, 3, 0.8);
    this.add(Math.round(g * 0.4));
    this.leak(30);
    this.at += seconds * this.speed + 2;
  }

  // Too many to shoot one by one. Pop the gas bottles and let physics help.
  gassers() {
    const seconds = 3.4;
    const count = Math.round(this.crowd(seconds) * 1.3);
    const hp = Math.max(0.6, (this.budget(seconds) * 2.2) / count);
    const w = FOE.walker, mix = [w, w, w, w, w, FOE.gasser, w, w, w, w, w];
    this.horde(this.at + 12, { mix, count, hp, x0: -3.4, x1: 3.4, gap: 0.66 });
    this.leak(count * 0.7);
    this.at += seconds * this.speed + 3;
  }

  spitters() {
    const { rng } = this;
    const seconds = 3.8, count = this.n < 38 ? 2 : 3;
    const hp = (this.budget(seconds) * 0.42) / count / FOES[FOE.spitter].hp;
    const side = rng.side();
    for (let k = 0; k < count; k++) {
      const x = side * [2.4, -2.4, 0][k];
      this.horde(this.at + 13 + k * 2, { type: FOE.spitter, count: 1, hp, x0: x, x1: x });
    }
    this.walkers(this.at + 9, seconds * 0.55, -3.3, 3.3);
    this.at += seconds * this.speed + 3;
  }

  // Ordinary hordes pick up a few specials as the levels climb.
  blend() {
    const w = FOE.walker, mix = [w, w, w, w, w, w, w];
    if (this.n >= 9 && this.rng.chance(0.5)) mix[3] = FOE.runner;
    if (this.n >= 15 && this.rng.chance(0.4)) mix[1] = FOE.tradie;
    if (this.n >= 24 && this.rng.chance(0.35)) mix[5] = FOE.gasser;
    return mix;
  }

  finale() {
    const n = this.n, big = n % 10 === 0, mid = n % 5 === 0;
    const t = clamp01(n / 50);
    const moves = [];
    if (n >= 5) moves.push('slam');
    if (n >= 7) moves.push('call');
    if (n >= 10) moves.push('lane');
    if (n >= 15) moves.push('throw');
    if (n >= 20) moves.push('volley');
    const seconds = (big ? 13 : mid ? 11 : 8.5) + t * 3;
    const callCount = Math.round(lerp(8, 20, t));
    // It stops where the squad's expected gun can reach it, just after the last
    // obstacle has gone by.
    const stand = Math.min(25, GUNS[this.ref.gun].range + 1.5);
    this.finishAt = this.at + 1;
    this.items.push({
      kind: 'boss', rank: big ? 2 : mid ? 1 : 0, pace: BOSS_PACE,
      at: this.finishAt - ((SPAWN_Z - stand) * this.speed) / (this.speed + BOSS_PACE),
      hp: Math.round(this.power() * seconds * focus(this.ref.n, 1.6) * lerp(0.62, 0.8, t) * (this.endless ? this.pressure : this.threat)),
      r: big ? 1.75 : 1.55, stand, stride: lerp(1.0, 1.9, t),
      creep: (stand - 3) / (seconds * 2.2), moves: this.shuffle(moves),
      tell: lerp(1.25, 0.85, t), pause: lerp(2.6, 1.35, t) * (big ? 0.85 : 1),
      callType: n >= 12 && this.rng.chance(0.5) ? FOE.runner : FOE.walker, callCount,
      callHp: Math.max(0.6, (this.might() * 1.3 * this.pressure) / callCount),
      throwHp: Math.max(4, Math.round(this.power() * 1.1 * focus(this.ref.n, BARREL_R))),
      chapter: this.chapter,
    });
    this.at += SPAWN_Z + 6;        // endless picks up again beyond the horizon
  }

  shuffle(list) {
    for (let i = list.length - 1; i > 0; i--) {
      const j = this.rng.int(0, i);
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  }

  sort() { this.items.sort((a, b) => a.at - b.at); }

  finish(tune) {
    this.sort();
    return {
      id: this.n, seed: this.seed, chapter: this.chapter, speed: this.speed, start: this.start,
      items: this.items, pieces: this.pieces, length: this.finishAt, stars: { two: tune.two, three: tune.three },
      debut: DEBUTS[this.n] || null,
    };
  }
}
