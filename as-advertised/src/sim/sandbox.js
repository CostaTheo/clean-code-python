// The sandbox: the same road, with the rules bent however you like. Everything a cheat
// does is in this file. The levels are played by Sim, which knows nothing about it.

import { Sim } from './sim.js';
import { CHAPTERS, LEVEL_COUNT, buildEndless, buildLevel } from './levels.js';
import {
  BARREL_R, FOE, GUN, GUNS, MAX_FOES, MAX_SHOTS, MAX_SQUAD, MUZZLES, ROAD_HALF, SPAWN_Z, focus, squadRadius,
} from './rules.js';

// A head count has no limit here, but the road does. Past this many, each figure on it
// stands for several soldiers, and takes them all along when a saw or a barrel hits it.
export const CROWD = 1500;

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);
const lerp = (a, b, t) => a + (b - a) * t;

// --- The set-up ------------------------------------------------------------------

export const TIMES = [1, 2, 5, 10, 100, 1000];                       // choices for damage and fire rate
export const HORDES = [1, 10, 100, 1e3, 1e4, 1e6, 1e9, 'match'];

const DEFAULTS = {
  road: 'endless',                 // 'empty', 'endless' or a level number
  place: 0,
  soldiers: 1000,
  gun: GUN.rifle,
  damage: 1,
  rate: 1,
  horde: 1,                        // how many ordinary ones each of them is worth, or 'match'
  safe: false,
  oneHit: false,
  gates: true,                     // plus becomes times, minus becomes divide, and barrels give to match
  slow: false,
};

// Whatever was saved last time, with anything that no longer makes sense put right.
export function tidy(saved) {
  const s = { ...DEFAULTS, ...saved };
  const pick = (key, options) => { if (!options.includes(s[key])) s[key] = DEFAULTS[key]; };
  pick('road', ['empty', 'endless', ...Array.from({ length: LEVEL_COUNT }, (_, i) => i + 1)]);
  pick('place', [...CHAPTERS.keys()]);
  pick('gun', [...GUNS.keys()]);
  pick('damage', TIMES);
  pick('rate', TIMES);
  pick('horde', HORDES);
  for (const key of ['safe', 'oneHit', 'gates', 'slow']) s[key] = !!s[key];
  s.soldiers = s.soldiers === null ? Infinity : Math.max(1, Math.floor(Number(s.soldiers)) || 1);   // JSON writes Infinity as null
  return Object.fromEntries(Object.keys(DEFAULTS).map(key => [key, s[key]]));
}

export function buildRoad({ road, place, soldiers, gun }, seed) {
  const level = road === 'empty' ? emptyRoad(place, seed) : road === 'endless' ? endlessRoad(place, seed) : buildLevel(road);
  return { ...level, start: { n: soldiers, gun } };
}

const emptyRoad = (chapter, seed) => ({
  id: 'empty', seed, chapter, speed: 5.6, items: [], pieces: [], length: Infinity, stars: { two: 0, three: 0 }, debut: null,
});

// The first lap is meant for a handful of soldiers with pistols. An army starts on the second.
function endlessRoad(place, seed) {
  const level = buildEndless((seed + 1) * CHAPTERS.length + place - 1), lapEnd = level.items.findIndex(it => it.kind === 'boss');
  level.extend(level.items[lapEnd].at + 200);
  return { ...level, chapter: place, skip: lapEnd + 1, placeOf: lap => level.placeOf(lap + 1) };
}

// --- Standing in formation -------------------------------------------------------

// Up to a normal full squad they stand as they do in the levels. A bigger crowd fills
// the road from kerb to kerb and squares off its corners.
const WIDE = 3.62, DEEP = 4.6, SMALL = 0.66, FULL_REACH = squadRadius(MAX_SQUAD);
const TURN = 2.399963229728653;
const OUT = Float32Array.from({ length: CROWD }, (_, i) => Math.sqrt(i + 0.35));
const COS = Float32Array.from({ length: CROWD }, (_, i) => Math.cos(i * TURN));
const SIN = Float32Array.from({ length: CROWD }, (_, i) => Math.sin(i * TURN));
const CORNER = Float32Array.from({ length: CROWD }, (_, i) => (COS[i] ** 4 + SIN[i] ** 4) ** -0.25);

export function shape(n) {
  if (n <= MAX_SQUAD) return { wide: squadRadius(n), deep: squadRadius(n) * 0.92, square: 0, size: 1 };
  const t = clamp((n - MAX_SQUAD) / (CROWD - MAX_SQUAD), 0, 1);
  return { wide: lerp(FULL_REACH, WIDE, Math.min(1, t * 3)), deep: lerp(FULL_REACH * 0.92, DEEP, t), square: t, size: lerp(1, SMALL, Math.sqrt(t)) };
}

// --- The game with cheats ----------------------------------------------------------

export class Sandbox extends Sim {
  // `set` is read as it goes, so a cheat can be switched in the middle of a run.
  constructor(set) {
    super(null, { loud: true, room: CROWD });
    this.set = set;
    this.fworth = new Float64Array(MAX_FOES);
  }

  load(level) {
    this.count = 0;                // how many soldiers there are; n is how many are on the road
    this.rival = 0;                // the squad that whatever comes next is measured by, if any
    this.pairs = 0;
    super.load(level);
    this.next = level.skip || 0;
    this.gone = this.next ? level.items[this.next].at : 0;
    return this;
  }

  get heads() { return this.count; }
  get limit() { return Infinity; }
  get along() { return this.gone; }
  get figure() { return shape(this.n).size; }
  get middle() { const [left, right] = this.kerbs(shape(this.n).wide); return this.n > MAX_SQUAD ? (left + right) / 2 : this.x; }
  get reach() { return Math.max(squadRadius(Math.min(this.n, MAX_SQUAD)), shape(this.n).deep); }
  get safe() { return this.set.safe || this.count === Infinity; }

  // Endless soldiers, plus or minus anything, are still endless.
  emit(type, x, z, a, b) { super.emit(type, x, z, Number.isNaN(a) ? Infinity : a, b); }

  // --- Head count ---

  recruit(count) {
    if (this.count === Infinity) return;
    this.count += count;
    this.peak = Math.max(this.peak, this.count);
    this.fillRoad();
  }

  // Sets the head count to exactly this, without anyone being counted as lost.
  muster(count) {
    this.count = Math.max(1, count);
    this.peak = Math.max(this.peak, this.count);
    this.n = Math.min(this.n, this.count);
    this.fillRoad();
  }

  fillRoad() {
    const from = this.n;
    this.n = Math.min(this.room, this.count);
    const { wide, deep, square } = shape(this.n), [left, right] = this.kerbs(wide);
    for (let i = from; i < this.n; i++) this.station(i, wide, deep, square, left, right, 1);
  }

  // The stretch of road the crowd takes up. Steered against a kerb it squeezes up.
  kerbs(wide) {
    const edge = ROAD_HALF - 0.22;
    return [Math.max(-edge, this.x - wide), Math.min(edge, this.x + wide)];
  }

  station(i, wide, deep, square, left, right, pull) {
    const out = (OUT[i] / Math.sqrt(this.n + 0.35)) * lerp(1, CORNER[i], square);
    const x = lerp(left, right, (COS[i] * out + 1) / 2), z = SIN[i] * out * deep;
    this.sx[i] += (x - this.sx[i]) * pull;
    this.sz[i] += (z - this.sz[i]) * pull;
  }

  // Those further back step up to fill the gaps. In front of a boss there is nobody
  // further back, or a fight that is being lost would never be over.
  formUp(dt) {
    if (this.hold <= 0 && !this.boss && this.n < Math.min(this.room, this.count)) this.fillRoad();
    if (this.n <= MAX_SQUAD) return super.formUp(dt);
    const holding = this.hold > 0;
    if (holding) {
      this.hold -= dt;
      for (let i = 0; i < this.n; i++) this.sx[i] += this.moved;
    }
    const rate = (holding ? 1 : 16) * dt, pull = rate / (1 + rate);
    const { wide, deep, square } = shape(this.n), [left, right] = this.kerbs(wide);
    for (let i = 0; i < this.n; i++) this.station(i, wide, deep, square, left, right, pull);
  }

  // A bite costs as many soldiers as the biter is worth.
  bite(i, kind, victim, dt) {
    this.toll = Math.max(1, Math.round(this.fworth[i]));
    super.bite(i, kind, victim, dt);
  }
  killSoldier(i, cause) { this.lose(i, this.toll, cause); }

  // Being mown down costs everyone the figure stood for.
  sweep(i, cause) { this.lose(i, Math.round(this.count / this.n), cause, true); }

  lose(i, many, cause, leaves = false) {
    if (this.safe) return;
    const gone = Math.min(many, this.count);
    this.lost[cause] += gone;
    this.count -= gone;
    this.emit('fall', this.sx[i], this.sz[i], i);
    const stay = Math.min(leaves ? this.n - 1 : this.n, this.count);
    if (stay === this.n) return;
    const last = this.n - 1;
    this.sx[i] = this.sx[last];
    this.sz[i] = this.sz[last];
    for (let k = Math.max(stay, last - 40); k < last; k++) this.emit('fall', this.sx[k], this.sz[k], k);
    this.n = stay;
  }

  dismiss(count, cause) { if (count > 0 && this.n > 0) this.lose(this.n - 1, count, cause); }

  killWithin(x, z, r, cause) { return this.safe ? 0 : super.killWithin(x, z, r, cause); }
  ram(x, z, r, cause) { if (!this.safe) super.ram(x, z, r, cause); }

  // --- Your side ---

  // A big crowd fills the air with lighter shots, up to as many as there is room for.
  // Past that they get heavier instead. Either way the damage adds up to the same.
  shoot(dt) {
    const { rateMul, dmgMul, set } = this, gun = GUNS[this.gun];
    const inFlight = gun.rate * gun.pellets * MUZZLES * (gun.range / gun.speed);
    const want = rateMul * set.rate, rate = Math.min(want * clamp(this.n / 400, 1, 3), (MAX_SHOTS * 0.9) / inFlight);
    this.rateMul = rate;
    this.dmgMul = dmgMul * set.damage * (want / rate);
    super.shoot(dt);
    this.rateMul = rateMul;
    this.dmgMul = dmgMul;
  }

  hurtFoe(i, dmg) {
    if (!this.set.oneHit) return super.hurtFoe(i, dmg);
    this.farm[i] = 0;
    return super.hurtFoe(i, Math.max(dmg, this.fhp[i]));
  }
  hurtBarrel(b, dmg) { return super.hurtBarrel(b, this.set.oneHit ? Math.max(dmg, b.hp) : dmg); }
  hurtBoss(b, dmg) { return super.hurtBoss(b, this.set.oneHit ? Math.max(dmg, b.hp) : dmg); }

  // You chose your gun, so a barrel only ever swaps it for a stronger one.
  reward(give, x, z) {
    if (give.gun !== undefined && GUNS[give.gun].power <= GUNS[this.gun].power) return;
    super.reward(give, x, z);
  }

  // Nothing can hurt them, so they run straight through barrels.
  moveBarrels(dt) {
    if (this.safe) {
      for (const b of this.barrels) if (b.hp > 0 && b.z < this.reach + 1.5 && this.touching(b.x, b.z, BARREL_R + 0.2) >= 0) this.hurtBarrel(b, b.hp);
    }
    super.moveBarrels(dt);
  }

  // --- Their side ---

  // How many ordinary ones each of theirs is worth, in health and in bite. What keeps up
  // with you is worth as many as you outnumber the squad it was meant for.
  worth() {
    const { horde } = this.set;
    return (this.rival ? Math.min(1e30, this.count / this.rival) : 1) * (horde === 'match' ? 1 : horde);
  }

  spawn(it) {
    const { count, set } = this;
    let meant = FAIR;              // the squad the level was built for at this point
    for (const p of this.level.pieces) { if (p.at > this.along + SPAWN_Z) break; meant = p.n; }
    this.rival = set.horde === 'match' ? meant : 0;
    if (it.kind === 'drum') it = { ...it, power: it.power * this.worth() };
    if (it.kind === 'gate' && set.gates) it = multiplied(it);
    if (it.kind === 'barrel' && it.give?.squad && set.gates) it = { ...it, give: { squad: Math.ceil(it.give.squad * Math.max(1, count / meant)) } };
    super.spawn(it);
  }

  addFoe(type, x, z, baseHp) {
    const worth = this.worth();
    this.fworth[this.foes] = worth;
    super.addFoe(type, x, z, baseHp * worth);
  }

  // Shuffles the worths up exactly as Sim does everything else about a foe.
  clearDead() {
    for (let i = this.foes - 1, end = this.foes; i >= 0; i--) if (this.fhp[i] <= 0) this.fworth[i] = this.fworth[--end];
    super.clearDead();
  }

  enterBoss(it, z) {
    const { rival } = this, stand = Math.min(it.stand, GUNS[this.gun].range + 1.5);
    let worth = this.worth();
    // Fewer shots from a crowd as wide as the road land on one boss.
    if (rival) worth *= focus(0, it.r, shape(this.n).wide) / focus(rival, it.r);
    super.enterBoss({ ...it, rival, stand, hp: Math.ceil(it.hp * worth), throwHp: Math.ceil(it.throwHp * worth) }, z);
  }

  windUp(b) {
    this.rival = b.rival;
    super.windUp(b);
  }

  // The level waits while a boss you sent for is about, so nothing piles up behind it.
  advance(dt) {
    const from = this.dist;
    super.advance(dt);
    if (!this.boss?.guest) this.gone += this.dist - from;
  }

  // Beating a boss you sent for does not finish the level. The level has its own.
  fellBoss(b) {
    super.fellBoss(b);
    if (!b.guest) return;
    this.bossesDown--;
    this.ending = 0;
  }

  // --- Buttons ---

  multiply(by) {
    const before = this.count;
    this.muster(times(before, by));
    this.emit('gate', this.x, 0, this.count - before, by > 1 ? 'mul' : 'div');
  }

  nextGun() {
    this.gun = (this.gun + 1) % GUNS.length;
    this.emit('gun', this.x, 0, this.gun);
  }

  // False if there is no room for it.
  send(what) {
    if (this.status !== 'running' || this.ending > 0) return false;
    if (what === 'horde') return this.sendHorde();
    if (what === 'boss') return this.sendBoss();
    if (what === 'gates') return this.sendGates();
    return this.blast();
  }

  // What you send for is always a match for the army you have, however big.
  sendHorde() {
    if (this.foes >= MAX_FOES) return false;
    const { mix, count, giants = 0 } = THEMES[this.pick(THEMES.length)];
    this.rival = FAIR;
    this.spawnHorde({ mix, count, hp: 22, x0: -3.3, x1: 3.3, gap: 0.62 }, 40);
    for (let k = 0; k < giants; k++) this.addFoe(FOE.giant, k % 2 ? 1.8 : -1.8, 42 + k * 2, 1200);
    return true;
  }

  // One at a time, because the road only has room for one.
  sendBoss() {
    if (this.boss) return false;
    const rank = this.pick(3), first = this.pick(MOVES.length);
    this.rival = FAIR;
    this.enterBoss({
      kind: 'boss', guest: true, rank, chapter: this.pick(CHAPTERS.length), pace: 1.5, hp: 6000 + rank * 2500, r: rank === 2 ? 1.75 : 1.55,
      stand: 25, stride: 1.5, creep: 0.8, moves: MOVES.map((_, i) => MOVES[(i + first) % MOVES.length]), tell: 1.05, pause: 1.9,
      callType: FOE.walker, callCount: 16, callHp: 12, throwHp: 450,
    }, SPAWN_Z);
    return true;
  }

  // Two that multiply, clear of any that are already on the road.
  sendGates() {
    let z = 22;
    while (this.gates.some(g => Math.abs(g.z - z) < 5)) z++;
    if (z > SPAWN_Z - 5) return false;
    const pair = --this.pairs;
    const a = this.pick(GIFTS.length), b = (a + 1 + this.pick(GIFTS.length - 1)) % GIFTS.length;
    for (const [x, val] of [[-2, GIFTS[a]], [2, GIFTS[b]]]) {
      this.gates.push({ kind: 'gate', x, x0: x, w: 4, z, op: 'mul', val, min: val, max: val, cost: 0, pair, got: 0, used: false, pulse: 0 });
    }
    return true;
  }

  // Everything in sight goes up at once.
  blast() {
    for (let i = 0; i < this.foes; i++) {
      if (this.fhp[i] <= 0) continue;
      this.fhp[i] = 0;
      this.kills++;
      this.emit('kill', this.fx[i], this.fz[i], this.ftype[i], this.fgait[i]);
    }
    for (const b of this.barrels) this.hurtBarrel(b, b.hp);
    if (this.boss) this.hurtBoss(this.boss, this.boss.hp);
    this.drums.length = this.blades.length = this.marks.length = this.booms.length = 0;
    for (let k = 0; k < 6; k++) this.emit('boom', k % 2 ? 1.8 : -1.8, 7 + k * 4.5, 2.6, 'drum');
    return true;
  }

  pick(count) { return Math.floor(this.rand() * count); }
}

const FAIR = 100;                  // what you send for would be a fair fight for this many
const GIFTS = [2, 3, 5, 10];
const MOVES = ['slam', 'call', 'lane', 'throw', 'volley'];

const { walker: W, runner: R, tradie: T, gasser: G, spitter: S, brute: B } = FOE;
const THEMES = [
  { mix: [W, W, W, R, W, W, T, W, W, W, G, W], count: 96 },
  { mix: [R, R, R, W], count: 72 },
  { mix: [T, T, W], count: 72 },
  { mix: [W, W, W, G, W, W], count: 84 },
  { mix: [B, W, W, S, W, W, B, W, W, W], count: 40 },
  { mix: [W], count: 48, giants: 2 },
];

// A tenth of endless would still be endless, so that comes down to a million instead.
export const times = (count, by) => (count === Infinity && by < 1 ? 1e6 : Math.max(1, Math.ceil(count * by)));

// Plus becomes times, minus becomes divide, and a gate you can shoot climbs from ×1.
function multiplied(it) {
  if (it.op !== 'add') return it;
  const size = v => clamp(Math.round(1 + Math.sqrt(Math.abs(v))), 2, 10);
  if (!it.cost) return { ...it, op: it.val < 0 ? 'div' : 'mul', val: size(it.val), min: size(it.val), max: size(it.val) };
  const max = size(it.max);
  return { ...it, op: 'mul', val: 1, min: 1, max, cost: (it.cost * (it.max - it.min)) / (max - 1) };
}
