// The whole game, minus the pictures. One call to step() advances 1/60 s.
//
// The simulation never looks at how well the player is doing: health, speeds and
// layouts come from the level alone. The same level with the same steering gives
// the same result every time, which is how tools/verify.js can prove a level is
// beatable, and why losing is never the game's doing.

import {
  BARREL_R, BLADE_R, DRUM_BLAST, DRUM_R, FOES, GUNS, HOME_Z, MAX_FOES, MAX_SHOTS,
  MAX_SQUAD, MUZZLES, ROAD_HALF, SLOT_X, SLOT_Z, SPAWN_Z, STEER, TICK,
  slotSpacing, squadRadius,
} from './rules.js';

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

// Foe lookup grid (for shots, blasts and jostling) and squad grid (for bites).
const F_COLS = 14, F_ROWS = 58, F_CELL = 0.7, F_LEFT = -4.9;
const S_COLS = 24, S_CELL = 0.4, S_MIN = -4.8;
const foeCol = x => clamp(Math.floor((x - F_LEFT) / F_CELL), 0, F_COLS - 1);
const foeRow = z => clamp(Math.floor(z) + 4, 0, F_ROWS - 1);
const squadCell = v => clamp(Math.floor((v - S_MIN) / S_CELL), 0, S_COLS - 1);

const MUZZLE_PHASE = Float32Array.from({ length: MUZZLES }, (_, i) => (i * 0.6180339) % 1);
const SMALL_R = 0.5;               // foes wider than this are checked one by one
const EDGE = ROAD_HALF - 0.22;
const NEAR_FOES = 1, NEAR_SOLIDS = 2;
const SPLASH = 0.1;                // share of a rocket's damage dealt to everyone near it

const FLOATS = ['sx', 'sz', 'fx', 'fz', 'fhp', 'fmax', 'fvx', 'fpace', 'fhurt', 'fgait', 'fclock',
  'bx', 'bz', 'bvx', 'bspd', 'bdmg', 'bend'];
const BYTES = ['ftype', 'farm', 'bgun', 'bnew'];
const SCALARS = ['level', 'seed', 'time', 'dist', 'speed', 'status', 'ending', 'next', 'n', 'x', 'gun',
  'rateMul', 'dmgMul', 'clock', 'foes', 'shots', 'kills', 'peak', 'bossesDown', 'moved', 'hold'];
const lengthOf = (name, room) => (name[0] === 's' ? room : name[0] === 'f' ? MAX_FOES : MAX_SHOTS);
const countOf = (sim, name) => (name[0] === 's' ? sim.n : name[0] === 'f' ? sim.foes : sim.shots);

export class Sim {
  constructor(level, { loud = false, room = MAX_SQUAD } = {}) {
    this.loud = loud;              // only the on-screen game needs the effects feed
    this.room = room;              // how many soldiers there are places for
    for (const name of FLOATS) this[name] = new Float32Array(lengthOf(name, room));
    for (const name of BYTES) this[name] = new Uint8Array(lengthOf(name, room));
    this.foeHead = new Int16Array(F_COLS * F_ROWS);
    this.foeNext = new Int16Array(MAX_FOES);
    this.colNear = new Float32Array(F_COLS);   // nearest and farthest foe per column
    this.colFar = new Float32Array(F_COLS);
    this.solidNear = this.solidFar = 0;        // and the same for barrels, gates and bosses
    this.squadHead = new Int16Array(S_COLS * S_COLS);
    this.squadNext = new Int16Array(room);
    this.bigs = [];
    this.booms = [];
    this.feed = [];
    this.hit = { kind: '', index: -1, ref: null, z: 0 };
    if (level) this.load(level);
  }

  load(level) {
    this.level = level;
    this.seed = level.seed | 0;
    this.time = 0;
    this.dist = 0;
    this.speed = level.speed;
    this.status = 'running';
    this.ending = 0;
    this.next = 0;
    this.n = 0;
    this.x = 0;
    this.moved = 0;                // sideways step taken this tick
    this.hold = 0;                 // seconds the formation keeps its shape
    this.gun = level.start.gun;
    this.rateMul = 1;
    this.dmgMul = 1;
    this.clock = 0;
    this.foes = 0;
    this.shots = 0;
    this.kills = 0;
    this.peak = 0;
    this.bossesDown = 0;
    this.gates = [];
    this.barrels = [];
    this.drums = [];
    this.blades = [];
    this.marks = [];
    this.boss = null;
    this.lost = { foe: 0, gate: 0, barrel: 0, blade: 0, blast: 0, goo: 0, boss: 0 };
    this.booms.length = 0;
    this.feed.length = 0;
    this.recruit(level.start.n);
    return this;
  }

  // Cheap copy used by the test bot to look a few seconds ahead.
  copyFrom(o) {
    for (const k of SCALARS) this[k] = o[k];
    for (const k of FLOATS) this[k].set(o[k].subarray(0, countOf(o, k)));
    for (const k of BYTES) this[k].set(o[k].subarray(0, countOf(o, k)));
    this.gates = o.gates.map(g => ({ ...g }));
    this.barrels = o.barrels.map(b => ({ ...b }));
    this.drums = o.drums.map(d => ({ ...d }));
    this.blades = o.blades.map(b => ({ ...b }));
    this.marks = o.marks.map(m => ({ ...m }));
    this.boss = o.boss ? { ...o.boss } : null;
    this.lost = { ...o.lost };
    this.booms.length = 0;
    return this;
  }

  rand() {
    this.seed = (this.seed + 0x6d2b79f5) | 0;
    let t = Math.imul(this.seed ^ (this.seed >>> 15), 1 | this.seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  emit(type, x, z, a = 0, b = 0) {
    if (this.loud) this.feed.push({ type, x, z, a, b });
  }

  step(steerTo, dt = TICK) {
    if (this.status !== 'running') return;
    this.time += dt;
    this.steer(steerTo, dt);
    this.advance(dt);
    this.formUp(dt);
    this.shoot(dt);
    this.indexFoes();
    this.moveShots(dt);
    this.detonate();
    this.indexSquad();
    this.moveFoes(dt);
    this.moveGates(dt);
    this.moveBarrels(dt);
    this.moveDrums(dt);
    this.moveBlades(dt);
    if (this.boss) this.runBoss(dt);
    this.moveMarks(dt);
    this.detonate();
    this.clearDead();
    this.judge(dt);
  }

  // --- Squad ---------------------------------------------------------------

  // The sandbox answers these differently. There n is only how many are on the road.
  get heads() { return this.n; }
  get limit() { return MAX_SQUAD; }
  get middle() { return this.x; }                 // of the crowd, from side to side
  get reach() { return squadRadius(this.n); }     // how far ahead of its middle it stands
  get along() { return this.dist; }               // how much of the level is behind it

  steer(to, dt) {
    const gap = clamp(to, 0.35 - ROAD_HALF, ROAD_HALF - 0.35) - this.x;
    this.moved = clamp(gap, -STEER * dt, STEER * dt);
    this.x += this.moved;
  }

  // Soldiers drift to their slots. While a barrel or saw is among them they keep
  // their shape instead: nobody runs to fill a hole that is still being cut, so a
  // graze costs a few soldiers and not the whole squad.
  formUp(dt) {
    const holding = this.hold > 0;
    if (holding) this.hold -= dt;
    const carry = holding ? this.moved : 0, rate = (holding ? 1 : 16) * dt;
    const pull = rate / (1 + rate), gap = slotSpacing(this.n);
    for (let i = 0; i < this.n; i++) {
      const from = this.sx[i] + carry;
      this.sx[i] = clamp(from + (clamp(this.x + SLOT_X[i] * gap, -EDGE, EDGE) - from) * pull, -EDGE, EDGE);
      this.sz[i] += (SLOT_Z[i] * gap - this.sz[i]) * pull;
    }
  }

  // Something solid at (x, z) with radius r: mow down whoever it touches.
  ram(x, z, r, cause) {
    const near = this.reach + r + 0.3;
    if (Math.abs(z) > near) return;
    if (Math.abs(x - this.x) < near) this.hold = 0.12;
    this.killWithin(x, z, r, cause);
  }

  recruit(count) {
    const to = Math.min(this.room, this.n + count);
    const gap = slotSpacing(to);
    for (let i = this.n; i < to; i++) {
      this.sx[i] = clamp(this.x + SLOT_X[i] * gap, -EDGE, EDGE);
      this.sz[i] = SLOT_Z[i] * gap;
    }
    this.n = to;
    if (to > this.peak) this.peak = to;
  }

  // The last soldier runs over to fill the gap, so slots stay packed.
  killSoldier(i, cause) {
    this.emit('fall', this.sx[i], this.sz[i], i);
    this.lost[cause]++;
    const last = --this.n;
    this.sx[i] = this.sx[last];
    this.sz[i] = this.sz[last];
  }

  // Lost to something that mows down everyone it touches, rather than to a single bite.
  sweep(i, cause) { this.killSoldier(i, cause); }

  dismiss(count, cause) {
    for (let k = 0; k < count && this.n > 0; k++) this.killSoldier(this.n - 1, cause);
  }

  killWithin(x, z, r, cause) {
    let count = 0;
    for (let i = this.n - 1; i >= 0; i--) {
      const dx = this.sx[i] - x, dz = this.sz[i] - z;
      if (dx * dx + dz * dz < r * r) { this.sweep(i, cause); count++; }
    }
    return count;
  }

  indexSquad() {
    this.squadHead.fill(-1);
    for (let i = 0; i < this.n; i++) {
      const cell = squadCell(this.sz[i]) * S_COLS + squadCell(this.sx[i]);
      this.squadNext[i] = this.squadHead[cell];
      this.squadHead[cell] = i;
    }
  }

  touching(x, z, r) {
    const c0 = squadCell(x - r), c1 = squadCell(x + r);
    const r0 = squadCell(z - r), r1 = squadCell(z + r);
    let best = -1, bestD = r * r;
    for (let row = r0; row <= r1; row++) {
      for (let col = c0; col <= c1; col++) {
        for (let i = this.squadHead[row * S_COLS + col]; i >= 0; i = this.squadNext[i]) {
          if (i >= this.n) continue;
          const dx = this.sx[i] - x, dz = this.sz[i] - z;
          const d = dx * dx + dz * dz;
          if (d < bestD) { bestD = d; best = i; }
        }
      }
    }
    return best;
  }

  // --- Level feed ----------------------------------------------------------

  advance(dt) {
    const arena = this.boss !== null && this.boss.state !== 'enter';
    const goal = arena || this.ending > 0 ? 0 : this.level.speed;
    this.speed += clamp(goal - this.speed, -9 * dt, 7 * dt);
    this.dist += this.speed * dt;
    const items = this.level.items;
    while (!this.boss && this.next < items.length && items[this.next].at <= this.along) {
      this.spawn(items[this.next++]);
    }
  }

  spawn(it) {
    const z = SPAWN_Z + it.at - this.along;
    switch (it.kind) {
      case 'horde': this.spawnHorde(it, z); break;
      case 'gate': this.gates.push({ ...it, z, x: it.x, got: 0, used: false, pulse: 0 }); break;
      case 'barrel': this.barrels.push({ ...it, z, max: it.hp, hurt: 0, v: it.v || 0 }); break;
      case 'drum': this.drums.push({ ...it, z, max: it.hp, hurt: 0 }); break;
      case 'blade': this.blades.push({ ...it, z, x: it.x0 }); break;
      case 'boss': this.enterBoss(it, z); break;
      default: throw new Error(`Unknown level item: ${it.kind}`);
    }
  }

  spawnHorde(it, z) {
    const cols = Math.max(1, Math.min(it.count, Math.floor((it.x1 - it.x0) / 0.62) + 1));
    const stepX = cols > 1 ? (it.x1 - it.x0) / (cols - 1) : 0;
    for (let k = 0; k < it.count; k++) {
      const row = Math.floor(k / cols);
      const inRow = Math.min(cols, it.count - row * cols);
      const col = k % cols;
      const x = inRow === cols
        ? it.x0 + col * stepX
        : (it.x0 + it.x1) / 2 + (col - (inRow - 1) / 2) * 0.62;
      const type = it.mix ? it.mix[k % it.mix.length] : it.type;
      this.addFoe(type, x + (this.rand() - 0.5) * 0.3, z + row * (it.gap || 0.72) + (this.rand() - 0.5) * 0.4, it.hp);
    }
  }

  addFoe(type, x, z, baseHp) {
    if (this.foes >= MAX_FOES) return;
    const i = this.foes++, kind = FOES[type];
    this.ftype[i] = type;
    this.fx[i] = clamp(x, -ROAD_HALF + kind.r, ROAD_HALF - kind.r);
    this.fz[i] = z;
    this.fhp[i] = this.fmax[i] = baseHp * kind.hp;
    this.fvx[i] = 0;
    this.fpace[i] = kind.pace * (0.9 + this.rand() * 0.2);
    this.fhurt[i] = 0;
    this.fgait[i] = this.rand() * 6.28;
    this.farm[i] = kind.armour || 0;
    this.fclock[i] = kind.reload ? 0.8 + this.rand() : 0;
  }

  // --- Shooting ------------------------------------------------------------

  shoot(dt) {
    const gun = GUNS[this.gun];
    const n = this.n, muzzles = Math.min(n, MUZZLES);
    const before = this.clock;
    this.clock += dt * gun.rate * this.rateMul;
    const dmg = (gun.dmg * this.dmgMul * this.heads) / muzzles;
    for (let m = 0; m < muzzles; m++) {
      const phase = MUZZLE_PHASE[m];
      if (Math.floor(this.clock + phase) === Math.floor(before + phase)) continue;
      const i = muzzles === n ? m : Math.floor((m * n) / muzzles);
      for (let p = 0; p < gun.pellets; p++) {
        const fan = gun.pellets > 1 ? (p - (gun.pellets - 1) / 2) * gun.spread : 0;
        const slant = fan + (this.rand() - 0.5) * (gun.pellets > 1 ? 0.03 : gun.spread * 2);
        this.addShot(this.sx[i], this.sz[i] + 0.45, slant, dmg, gun);
      }
    }
  }

  addShot(x, z, slant, dmg, gun) {
    if (this.shots >= MAX_SHOTS) return;
    const i = this.shots++;
    this.bx[i] = x;
    this.bz[i] = z;
    this.bspd[i] = gun.speed;
    this.bvx[i] = slant * gun.speed;
    this.bdmg[i] = dmg;
    this.bend[i] = z + gun.range;
    this.bgun[i] = this.gun;
    this.bnew[i] = 1;
  }

  dropShot(i) {
    const last = --this.shots;
    if (i === last) return;
    this.bx[i] = this.bx[last]; this.bz[i] = this.bz[last]; this.bvx[i] = this.bvx[last];
    this.bspd[i] = this.bspd[last]; this.bdmg[i] = this.bdmg[last]; this.bend[i] = this.bend[last];
    this.bgun[i] = this.bgun[last]; this.bnew[i] = this.bnew[last];
  }

  moveShots(dt) {
    this.boundSolids(dt);
    for (let i = this.shots - 1; i >= 0; i--) {
      const x = this.bx[i] + this.bvx[i] * dt;
      const from = this.bz[i], to = from + this.bspd[i] * dt;
      const near = this.whatIsNear(x, from, to);
      let spent = false;
      if (near) {
        const gun = GUNS[this.bgun[i]];
        spent = gun.falloff
          ? this.pierce(i, x, from, to, dt, gun, near)
          : this.strike(x, from, to, this.bdmg[i], this.bnew[i], dt, gun, near);
      }
      this.bnew[i] = 0;
      if (spent || to > this.bend[i] || x < -4.6 || x > 4.6) this.dropShot(i);
      else { this.bx[i] = x; this.bz[i] = to; }
    }
  }

  // Most shots are over empty road most of the time. This rules those out cheaply.
  whatIsNear(x, from, to) {
    const solids = to >= this.solidNear && from <= this.solidFar ? NEAR_SOLIDS : 0;
    const reach = to + 0.5;
    for (let c = foeCol(x - 0.5), end = foeCol(x + 0.5); c <= end; c++) {
      if (this.colNear[c] < reach && this.colFar[c] > from) return solids | NEAR_FOES;
    }
    for (const i of this.bigs) {
      const r = FOES[this.ftype[i]].r;
      if (this.fz[i] - r < reach && this.fz[i] + r > from) return solids | NEAR_FOES;
    }
    return solids;
  }

  boundSolids(dt) {
    let near = Infinity, far = -Infinity;
    const cover = (front, back) => { if (front < near) near = front; if (back > far) far = back; };
    for (const b of this.barrels) cover(b.z - BARREL_R - b.v * dt, b.z + BARREL_R);
    for (const d of this.drums) cover(d.z - DRUM_R, d.z + DRUM_R);
    for (const g of this.gates) if (g.cost) cover(g.z, g.z);
    if (this.boss) cover(this.boss.z - this.boss.r - 0.2, this.boss.z + this.boss.r);
    this.solidNear = near - this.speed * dt - 0.01;
    this.solidFar = far;
  }

  // Damage left over after a kill carries on to whatever is behind it.
  strike(x, from, to, dmg, fresh, dt, gun, near) {
    for (let guard = 0; guard < 6 && dmg > 1e-4; guard++) {
      if (!this.findHit(x, from, to, fresh, dt, near)) return false;
      const { kind, index, ref, z } = this.hit;
      if (gun.splash) {
        this.booms.push({ x, z: z + 0.2, r: gun.splash, dmg: dmg * SPLASH, own: false, look: 'rocket' });
        if (kind === 'foe') this.hurtFoe(index, dmg * (1 - SPLASH));
        else this.hurtThing(kind, ref, dmg);
        return true;
      }
      dmg = kind === 'foe' ? this.hurtFoe(index, dmg) : this.hurtThing(kind, ref, dmg);
    }
    return true;
  }

  // Flames and lasers go through foes, losing force each time, and stop at anything solid.
  pierce(shot, x, from, to, dt, gun, near) {
    const fresh = this.bnew[shot];
    let dmg = this.bdmg[shot];
    const blocked = this.findHit(x, from, to, fresh, dt, near & NEAR_SOLIDS);
    const { kind, ref, z } = this.hit;
    const end = blocked ? z : Infinity;
    const c0 = foeCol(x - 0.5), c1 = foeCol(x + 0.5);
    const r0 = foeRow(from), r1 = foeRow(to + 0.7);
    for (let row = r0; row <= r1; row++) {
      for (let col = c0; col <= c1; col++) {
        for (let i = this.foeHead[row * F_COLS + col]; i >= 0; i = this.foeNext[i]) {
          if (this.meets(i, x, from, to, fresh, dt) && this.fz[i] < end) { this.hurtFoe(i, dmg); dmg *= gun.falloff; }
        }
      }
    }
    for (const i of this.bigs) if (this.meets(i, x, from, to, fresh, dt) && this.fz[i] < end) { this.hurtFoe(i, dmg); dmg *= gun.falloff; }
    this.bdmg[shot] = dmg;
    if (blocked) this.hurtThing(kind, ref, dmg);
    return blocked;
  }

  // True when foe i's front face lies in the stretch this shot covers this step.
  meets(i, x, from, to, fresh, dt) {
    if (this.fhp[i] <= 0) return false;
    const r = FOES[this.ftype[i]].r;
    const dx = this.fx[i] - x;
    if (dx > r + 0.07 || dx < -r - 0.07) return false;
    const front = this.fz[i] - r;
    if (front >= from) return front < to + (this.speed + this.fpace[i]) * dt;
    return fresh === 1 && this.fz[i] + r > from;
  }

  findHit(x, from, to, fresh, dt, near) {
    const hit = this.hit;
    hit.kind = '';
    let best = Infinity;
    if (near & NEAR_FOES) {
      const c0 = foeCol(x - 0.5), c1 = foeCol(x + 0.5);
      const r0 = foeRow(from), r1 = foeRow(to + 0.7);
      for (let row = r0; row <= r1; row++) {
        for (let col = c0; col <= c1; col++) {
          for (let i = this.foeHead[row * F_COLS + col]; i >= 0; i = this.foeNext[i]) {
            if (this.fz[i] < best && this.meets(i, x, from, to, fresh, dt)) {
              best = this.fz[i]; hit.kind = 'foe'; hit.index = i; hit.z = best;
            }
          }
        }
      }
      for (const i of this.bigs) {
        const front = this.fz[i] - FOES[this.ftype[i]].r;
        if (front < best && this.meets(i, x, from, to, fresh, dt)) {
          best = front; hit.kind = 'foe'; hit.index = i; hit.z = Math.max(front, from);
        }
      }
    }
    if (!(near & NEAR_SOLIDS)) return best < Infinity;
    const slack = this.speed * dt;
    for (const b of this.barrels) {
      const front = b.z - BARREL_R;
      if (front < best && Math.abs(b.x - x) < BARREL_R && front < to + slack + b.v * dt
        && (front >= from || (fresh && b.z + BARREL_R > from))) {
        best = front; hit.kind = 'barrel'; hit.ref = b; hit.z = Math.max(front, from);
      }
    }
    for (const d of this.drums) {
      const front = d.z - DRUM_R;
      if (front < best && Math.abs(d.x - x) < DRUM_R && front < to + slack && front >= from) {
        best = front; hit.kind = 'drum'; hit.ref = d; hit.z = front;
      }
    }
    for (const g of this.gates) {
      if (!g.cost || g.val >= g.max || g.used) continue;
      if (g.z < best && Math.abs(g.x - x) < g.w / 2 - 0.08 && g.z >= from && g.z < to + slack) {
        best = g.z; hit.kind = 'gate'; hit.ref = g; hit.z = g.z;
      }
    }
    const boss = this.boss;
    if (boss && boss.hp > 0) {
      const front = boss.z - boss.r;
      if (front < best && Math.abs(boss.x - x) < boss.r && front < to + 0.2
        && (front >= from || boss.z + boss.r > from)) {
        best = front; hit.kind = 'boss'; hit.ref = boss; hit.z = Math.max(front, from);
      }
    }
    return hit.kind !== '';
  }

  // --- Taking damage -------------------------------------------------------

  hurtFoe(i, dmg) {
    if (this.farm[i] > 0) {
      this.farm[i]--;
      this.fhurt[i] = 1;
      this.emit(this.farm[i] ? 'clank' : 'helmet', this.fx[i], this.fz[i]);
      return 0;
    }
    this.fhp[i] -= dmg;
    this.fhurt[i] = 1;
    if (this.fhp[i] > 0) return 0;
    const spare = -this.fhp[i];
    this.fhp[i] = 0;
    this.kills++;
    this.emit('kill', this.fx[i], this.fz[i], this.ftype[i], this.fgait[i]);
    const blast = FOES[this.ftype[i]].blast;
    if (blast) this.booms.push({ x: this.fx[i], z: this.fz[i], r: blast, dmg: this.fmax[i] * 3, own: true, look: 'gas' });
    return spare;
  }

  hurtThing(kind, ref, dmg) {
    if (kind === 'barrel') return this.hurtBarrel(ref, dmg);
    if (kind === 'drum') return this.hurtDrum(ref, dmg);
    if (kind === 'gate') return this.chargeGate(ref, dmg);
    return this.hurtBoss(ref, dmg);
  }

  hurtBarrel(b, dmg) {
    if (b.hp <= 0) return dmg;
    b.hp -= dmg;
    b.hurt = 1;
    this.emit('ping', b.x, b.z - BARREL_R, b.hp / b.max);
    if (b.hp > 0) return 0;
    const spare = -b.hp;
    b.hp = 0;
    this.emit('smash', b.x, b.z, b.give ? 1 : 0);
    if (b.give) this.reward(b.give, b.x, b.z);
    return spare;
  }

  hurtDrum(d, dmg) {
    if (d.hp <= 0) return dmg;
    d.hp -= dmg;
    d.hurt = 1;
    if (d.hp <= 0) { d.hp = 0; this.booms.push({ x: d.x, z: d.z, r: DRUM_BLAST, dmg: d.power, own: true, look: 'drum' }); }
    return 0;
  }

  chargeGate(g, dmg) {
    g.got += dmg;
    g.pulse = 1;
    while (g.got >= g.cost && g.val < g.max) {
      g.got -= g.cost;
      g.val++;
      this.emit('charge', g.x, g.z, g.val, (g.val - g.min) / (g.max - g.min));
    }
    return 0;
  }

  hurtBoss(boss, dmg) {
    if (boss.hp <= 0) return dmg;
    boss.hp -= dmg;
    boss.hurt = 1;
    if (boss.hp > 0) return 0;
    boss.hp = 0;
    return 0;
  }

  reward(give, x, z) {
    if (give.squad) {
      const before = this.heads;
      this.recruit(give.squad);
      this.emit('join', x, z, this.heads - before);
    } else {
      this.gun = give.gun;
      this.emit('gun', x, z, give.gun);
    }
  }

  detonate() {
    for (let k = 0; k < this.booms.length; k++) {
      const { x, z, r, dmg, own, look } = this.booms[k];
      this.emit('boom', x, z, r, look);
      const reach = r + 0.4;
      const c0 = foeCol(x - reach), c1 = foeCol(x + reach);
      const r0 = foeRow(z - reach), r1 = foeRow(z + reach);
      for (let row = r0; row <= r1; row++) {
        for (let col = c0; col <= c1; col++) {
          for (let i = this.foeHead[row * F_COLS + col]; i >= 0; i = this.foeNext[i]) this.blastFoe(i, x, z, r, dmg);
        }
      }
      for (const i of this.bigs) this.blastFoe(i, x, z, r, dmg);
      if (look !== 'rocket') {
        for (const b of this.barrels) if (near(b, x, z, r + BARREL_R)) this.hurtBarrel(b, dmg);
        const boss = this.boss;
        if (boss && near(boss, x, z, r + boss.r)) this.hurtBoss(boss, dmg);
      }
      for (const d of this.drums) if (d.hp > 0 && near(d, x, z, r + DRUM_R)) this.hurtDrum(d, look === 'rocket' ? dmg : d.max);
      if (own) this.killWithin(x, z, r * 0.72, 'blast');
    }
    this.booms.length = 0;
  }

  blastFoe(i, x, z, r, dmg) {
    if (this.fhp[i] <= 0) return;
    const reach = r + FOES[this.ftype[i]].r;
    const dx = this.fx[i] - x, dz = this.fz[i] - z;
    if (dx * dx + dz * dz > reach * reach) return;
    this.farm[i] = 0;              // a blast knocks the hard hat clean off
    this.hurtFoe(i, dmg);
  }

  // --- Foes ----------------------------------------------------------------

  indexFoes() {
    this.foeHead.fill(-1);
    this.colNear.fill(Infinity);
    this.colFar.fill(-Infinity);
    this.bigs.length = 0;
    for (let i = 0; i < this.foes; i++) {
      const r = FOES[this.ftype[i]].r, z = this.fz[i], col = foeCol(this.fx[i]);
      if (r > SMALL_R) { this.bigs.push(i); continue; }
      if (z - r < this.colNear[col]) this.colNear[col] = z - r;
      if (z + r > this.colFar[col]) this.colFar[col] = z + r;
      const cell = foeRow(z) * F_COLS + col;
      this.foeNext[i] = this.foeHead[cell];
      this.foeHead[cell] = i;
    }
  }

  moveFoes(dt) {
    // With the squad halted in a boss arena the horde has to do all the walking.
    const rush = this.speed + 2.6 * (1 - this.speed / this.level.speed);
    const front = this.reach + 0.4;
    const odd = Math.round(this.time / dt) & 1;
    const settle = Math.min(1, 5 * dt);
    for (let i = 0; i < this.foes; i++) {
      if (this.fhp[i] <= 0) continue;
      const kind = FOES[this.ftype[i]];
      if (this.fhurt[i] > 0) this.fhurt[i] -= dt * 7;
      let pace = rush + this.fpace[i];
      if (kind.holdZ && this.fz[i] < kind.holdZ && this.fclock[i] < 90) pace = this.spit(i, kind, dt);

      let want = 0;
      if (this.fz[i] < HOME_Z) {
        const goal = this.x + (this.fx[i] - this.x) * 0.25;
        want = clamp((goal - this.fx[i]) * 2.2, -kind.home, kind.home);
      }
      this.fvx[i] += (want - this.fvx[i]) * settle;
      if ((i & 1) === odd && this.fz[i] < 34 && kind.r < SMALL_R) this.jostle(i, kind.r);

      if (this.fz[i] - kind.r < front) {
        const victim = this.touching(this.fx[i], this.fz[i], kind.r + 0.2);
        if (victim >= 0) {
          pace *= 0.25;            // the crowd slows it down while it fights
          this.bite(i, kind, victim, dt);
        }
      }
      this.fx[i] = clamp(this.fx[i] + this.fvx[i] * dt, -ROAD_HALF + kind.r, ROAD_HALF - kind.r);
      this.fz[i] -= pace * dt;
      if (this.fz[i] < -7) this.fhp[i] = 0;
    }
  }

  bite(i, kind, victim, dt) {
    if (kind.bite <= 1) {
      this.killSoldier(victim, 'foe');
      this.fhp[i] = 0;
      if (kind.blast) this.booms.push({ x: this.fx[i], z: this.fz[i], r: kind.blast, dmg: this.fmax[i] * 3, own: true, look: 'gas' });
      this.emit('kill', this.fx[i], this.fz[i], this.ftype[i], this.fgait[i]);
      return;
    }
    this.fclock[i] -= dt;
    if (this.fclock[i] > 0 && this.fclock[i] < 90) return;
    this.fclock[i] = 0.06;
    this.killSoldier(victim, 'foe');
    this.fhp[i] -= this.fmax[i] / kind.bite;
    this.fhurt[i] = 1;
    if (this.fhp[i] <= 0) {
      this.fhp[i] = 0;
      this.emit('kill', this.fx[i], this.fz[i], this.ftype[i], this.fgait[i]);
    }
  }

  // Spitters keep their distance and lob goo at where the squad is now.
  spit(i, kind, dt) {
    this.fclock[i] -= dt;
    if (this.fclock[i] <= 0) {
      this.fclock[i] = kind.reload;
      this.marks.push({ shape: 'circle', x: clamp(this.x, -3.2, 3.2), z: 0, r: 1.15, t: 0, T: 1.35, cause: 'goo', from: this.fx[i], fromZ: this.fz[i] });
      this.emit('spit', this.fx[i], this.fz[i]);
    }
    return 0;
  }

  jostle(i, r) {
    const x = this.fx[i], z = this.fz[i];
    const c0 = foeCol(x - 0.7), c1 = foeCol(x + 0.7);
    const r0 = foeRow(z - 0.7), r1 = foeRow(z + 0.7);
    let px = 0, pz = 0;
    for (let row = r0; row <= r1; row++) {
      for (let col = c0; col <= c1; col++) {
        for (let j = this.foeHead[row * F_COLS + col]; j >= 0; j = this.foeNext[j]) {
          if (j === i || this.fhp[j] <= 0) continue;
          const dx = x - this.fx[j], dz = z - this.fz[j];
          const room = r + FOES[this.ftype[j]].r, d2 = dx * dx + dz * dz;
          if (d2 >= room * room || d2 < 1e-6) continue;
          const d = Math.sqrt(d2), push = (room - d) / d;
          px += dx * push;
          pz += dz * push;
        }
      }
    }
    this.fx[i] += clamp(px * 0.45, -0.12, 0.12);
    this.fz[i] += clamp(pz * 0.3, -0.08, 0.08);
  }

  clearDead() {
    for (let i = this.foes - 1; i >= 0; i--) {
      if (this.fhp[i] > 0) continue;
      const last = --this.foes;
      if (i === last) continue;
      this.fx[i] = this.fx[last]; this.fz[i] = this.fz[last]; this.fhp[i] = this.fhp[last];
      this.fmax[i] = this.fmax[last]; this.fvx[i] = this.fvx[last]; this.fpace[i] = this.fpace[last];
      this.fhurt[i] = this.fhurt[last]; this.fgait[i] = this.fgait[last]; this.fclock[i] = this.fclock[last];
      this.ftype[i] = this.ftype[last]; this.farm[i] = this.farm[last];
    }
  }

  // --- Things on the road --------------------------------------------------

  moveGates(dt) {
    for (let k = this.gates.length - 1; k >= 0; k--) {
      const g = this.gates[k], was = g.z;
      g.z -= this.speed * dt;
      if (g.pulse > 0) g.pulse -= dt * 6;
      if (g.sway) g.x = g.x0 + g.sway * Math.sin(this.time * g.swing + g.phase);
      if (!g.used && was > 0 && g.z <= 0 && Math.abs(this.x - g.x) <= g.w / 2) this.passGate(g);
      if (g.z < -6) this.gates.splice(k, 1);
    }
  }

  passGate(g) {
    g.used = true;
    const before = this.heads;
    if (g.op === 'add') { if (g.val >= 0) this.recruit(g.val); else this.dismiss(-g.val, 'gate'); }
    else if (g.op === 'mul') this.recruit(before * (g.val - 1));
    else if (g.op === 'div') this.dismiss(before - Math.ceil(before / g.val), 'gate');
    else if (g.op === 'rate') this.rateMul *= 1 + g.val / 100;
    else if (g.op === 'dmg') this.dmgMul *= 1 + g.val / 100;
    this.emit('gate', g.x, 0, this.heads - before, g.op);
    for (const other of this.gates) if (other !== g && other.pair && other.pair === g.pair) other.used = true;
  }

  moveBarrels(dt) {
    for (let k = this.barrels.length - 1; k >= 0; k--) {
      const b = this.barrels[k];
      b.z -= (this.speed + b.v) * dt;
      if (b.hurt > 0) b.hurt -= dt * 8;
      if (b.hp > 0) this.ram(b.x, b.z, BARREL_R + 0.1, 'barrel');
      if (b.hp <= 0 || b.z < -6) this.barrels.splice(k, 1);
    }
  }

  moveDrums(dt) {
    for (let k = this.drums.length - 1; k >= 0; k--) {
      const d = this.drums[k];
      d.z -= this.speed * dt;
      if (d.hurt > 0) d.hurt -= dt * 8;
      if (d.hp > 0 && d.z < 5 && this.touching(d.x, d.z, DRUM_R + 0.2) >= 0) this.hurtDrum(d, d.hp);
      if (d.hp <= 0 || d.z < -6) this.drums.splice(k, 1);
    }
  }

  moveBlades(dt) {
    for (let k = this.blades.length - 1; k >= 0; k--) {
      const b = this.blades[k];
      b.z -= this.speed * dt;
      b.x = b.x0 + b.amp * Math.sin(this.time * b.swing + b.phase);
      this.ram(b.x, b.z, BLADE_R + 0.1, 'blade');
      if (b.z < -6) this.blades.splice(k, 1);
    }
  }

  // Marks are the red warning shapes on the road. They always show before they hurt.
  moveMarks(dt) {
    for (let k = this.marks.length - 1; k >= 0; k--) {
      const m = this.marks[k];
      m.t += dt;
      if (m.t < m.T) continue;
      const count = m.shape === 'circle' ? this.killWithin(m.x, m.z, m.r, m.cause) : this.killLane(m);
      this.emit('strike', m.x, m.z, count, m);
      this.marks.splice(k, 1);
    }
  }

  killLane(m) {
    let count = 0;
    for (let i = this.n - 1; i >= 0; i--) {
      if (Math.abs(this.sx[i] - m.x) < m.r) { this.sweep(i, m.cause); count++; }
    }
    return count;
  }

  // --- Bosses --------------------------------------------------------------

  // The boss walks up the road behind the last obstacles. The road only stops
  // once it has taken its stand, so nothing is ever left stranded in between.
  enterBoss(it, z) {
    this.boss = { ...it, x: 0, z, max: it.hp, hurt: 0, state: 'enter', t: 0, turn: 0, aim: 0, move: '', chew: 0 };
    this.emit('boss', 0, z);
  }

  runBoss(dt) {
    const b = this.boss;
    if (b.hurt > 0) b.hurt -= dt * 8;
    if (b.hp <= 0) return this.fellBoss(b);
    b.t += dt;
    switch (b.state) {
      case 'enter':
        b.z -= (this.speed + b.pace) * dt;
        if (b.z <= b.stand) { b.state = 'stalk'; b.t = 0; b.aim = this.rand() * 4 - 2; this.emit('roar', b.x, b.z); }
        break;
      case 'stalk':
        b.x += clamp(b.aim - b.x, -b.stride * dt, b.stride * dt);
        if (Math.abs(b.aim - b.x) < 0.05) b.aim = clamp((this.rand() * 2 - 1) * 2.6, -2.4, 2.4);
        if (b.moves.length && b.t >= b.pause) this.windUp(b);
        break;
      case 'tell':
        if (b.move === 'lane') b.x += clamp(b.aim - b.x, -8 * dt, 8 * dt);
        if (b.t >= b.tell) { b.state = 'rest'; b.t = 0; }
        break;
      case 'rest':
        if (b.t >= 0.55) { b.state = 'stalk'; b.t = 0; }
        break;
    }
    if (b.state !== 'enter') b.z -= b.creep * dt;      // it never stops coming
    this.grapple(b, dt);
  }

  windUp(b) {
    b.move = b.moves[b.turn++ % b.moves.length];
    b.state = 'tell';
    b.t = 0;
    const x = clamp(this.x, -3, 3);
    if (b.move === 'slam') {
      this.mark(x, 1.75, b.tell, b);
    } else if (b.move === 'volley') {
      // Three in a row across the road, one after the other. Step into the spot that
      // has just been hit.
      const drift = this.rand() < 0.5 ? -1 : 1;
      for (let k = 0; k < 3; k++) {
        const to = x + drift * k * 2.4;
        this.mark(clamp(Math.abs(to) > 3.4 ? to - drift * 7.2 : to, -3.2, 3.2), 1.25, b.tell + k * 0.38, b);
      }
    } else if (b.move === 'lane') {
      const side = x < 0 ? -1 : 1;
      b.aim = side * 2.2;
      this.marks.push({ shape: 'lane', x: side * 2.2, z: 0, r: 1.6, t: 0, T: b.tell, cause: 'boss', from: b.x, fromZ: b.z });
    } else if (b.move === 'throw') {
      this.barrels.push({ kind: 'barrel', x, z: b.z - 1.5, hp: b.throwHp, max: b.throwHp, v: 7.5, hurt: 0, give: null });
    } else if (b.move === 'call') {
      const left = this.x > 0 ? -3.4 : 0.6;
      this.spawnHorde({ type: b.callType, count: b.callCount, hp: b.callHp, x0: left, x1: left + 2.8 }, Math.max(26, b.z + 4));
    }
    this.emit('tell', b.x, b.z, b.tell, b.move);
  }

  mark(x, r, T, b) {
    this.marks.push({ shape: 'circle', x, z: 0, r, t: 0, T, cause: 'boss', from: b.x, fromZ: b.z });
  }

  // Let a boss get this close and it tears through the squad.
  grapple(b, dt) {
    if (b.z - b.r > this.reach + 0.3) return;
    b.z += b.creep * dt;
    b.x += clamp(this.x - b.x, -2 * dt, 2 * dt);
    b.chew -= dt;
    if (b.chew > 0) return;
    b.chew = 0.07;
    let near = -1, best = Infinity;
    for (let i = 0; i < this.n; i++) {
      const dx = this.sx[i] - b.x, dz = this.sz[i] - b.z, d = dx * dx + dz * dz;
      if (d < best) { best = d; near = i; }
    }
    if (near >= 0) this.sweep(near, 'boss');
  }

  fellBoss(b) {
    this.emit('bossdown', b.x, b.z, b.rank, b.chapter);
    this.kills++;
    this.bossesDown++;
    this.boss = null;
    this.marks.length = 0;
    for (const barrel of this.barrels) if (!barrel.give) barrel.hp = 0;
    for (let i = 0; i < this.foes; i++) {
      if (this.fhp[i] <= 0) continue;
      this.fhp[i] = 0;
      this.kills++;
      this.emit('kill', this.fx[i], this.fz[i], this.ftype[i], this.fgait[i]);
    }
    if (this.next >= this.level.items.length) this.ending = 1e-6;
  }

  // --- Result --------------------------------------------------------------

  judge(dt) {
    if (this.n <= 0) {
      this.n = 0;
      this.status = 'lost';
      this.emit('lost', this.x, 0);
      return;
    }
    if (this.ending > 0) {
      this.ending += dt;
      if (this.ending > 1.6) this.status = 'won';
    }
  }

  // 0 at the start line, 1 when the boss is dead.
  progress() {
    if (this.status === 'won' || this.ending > 0) return 1;
    const run = Math.min(1, this.along / this.level.length);
    return run * 0.85 + (this.boss ? 0.15 * (1 - this.boss.hp / this.boss.max) : 0);
  }
}

function near(thing, x, z, r) {
  const dx = thing.x - x, dz = thing.z - z;
  return dx * dx + dz * dz < r * r;
}
