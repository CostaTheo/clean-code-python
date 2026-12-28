// A test player. It sees what you see, steers at the same top speed and reacts
// late on purpose. Every so often it imagines a few steering choices a couple of
// seconds ahead, picks the best, and acts on it after its reaction delay. It has
// to guess at anything random, exactly as you do.
//
// It tunes and proves the levels (tools/), and plays the title screen demo.

import { FOES, GUNS } from './rules.js';
import { Sim } from './sim.js';
import { makeRng } from './rng.js';

export const SKILL = {
  // lag: reaction time. every: gap between decisions. sight: seconds looked ahead.
  // wobble: how far off its aim lands, in road units (the road is 8 wide).
  regular: { lag: 0.30, every: 0.35, sight: 2.4, wobble: 0.30, spots: 7, replan: false },
  expert:  { lag: 0.25, every: 0.25, sight: 3.2, wobble: 0.15, spots: 9, replan: true },
};

const REACH = 3.3;
const LOOK_DT = 1 / 20;

export class Bot {
  constructor(skill = SKILL.regular, seed = 1) {
    this.skill = skill;
    this.rng = makeRng(seed);
    this.start = new Sim();
    this.scratch = new Sim();
    this.branch = new Sim();
    this.spots = Array.from({ length: skill.spots }, (_, i) => -REACH + (2 * REACH * i) / (skill.spots - 1));
    this.reset();
  }

  reset() {
    this.aim = 0;
    this.pending = 0;
    this.actAt = Infinity;
    this.thinkAt = 0;
  }

  // Where to steer this instant.
  steer(sim) {
    if (sim.time >= this.actAt) { this.aim = this.pending; this.actAt = Infinity; }
    if (sim.time >= this.thinkAt) {
      this.thinkAt = sim.time + this.skill.every;
      const error = (this.rng.next() - 0.5) * 2 * this.skill.wobble;
      this.pending = this.choose(sim) + error;
      this.actAt = sim.time + this.skill.lag;
    }
    return this.aim;
  }

  choose(sim) {
    const { lag, sight, replan } = this.skill;
    // It knows it is slow: whatever it picks only takes effect after the delay.
    this.start.copyFrom(sim).seed = this.rng.int(0, 1e9);
    play(this.start, this.aim, lag);
    let best = this.aim, bestValue = -Infinity;
    for (const x of [this.aim, ...this.spots]) {
      const s = this.scratch.copyFrom(this.start);
      let value;
      if (replan) {
        play(s, x, 0.7);
        value = -Infinity;
        for (const y of [x, -2.2, 0, 2.2]) {
          const b = this.branch.copyFrom(s);
          play(b, y, sight - lag - 0.7);
          value = Math.max(value, worth(b));
        }
      } else {
        play(s, x, sight - lag);
        value = worth(s);
      }
      value -= Math.abs(x - this.aim) * 0.004;   // do not twitch without a reason
      if (value > bestValue) { bestValue = value; best = x; }
    }
    return best;
  }
}

function play(sim, x, seconds) {
  for (let t = 0; t < seconds && sim.status === 'running'; t += LOOK_DT) sim.step(x, LOOK_DT);
}

const log2 = Math.log2;

// How good a position is. Nearly everything is turned into a head count: how many
// should be left once the horde in sight has arrived, and what the gates and barrels
// in sight would make of that. However hopeless it looks, more soldiers have to be
// worth more than fewer, or the test player starts throwing them away.
export function worth(sim) {
  if (sim.status === 'won') return 1000 + sim.n;
  if (sim.status === 'lost') return -100 + sim.time * 0.01;
  const n = sim.n, perHead = GUNS[sim.gun].power * sim.rateMul * sim.dmgMul, dps = n * perHead;
  let heads = n, value = 1.1 * log2(perHead) + sim.bossesDown * 8;

  let load = 0, bites = 0, reach = 0;
  for (let i = 0; i < sim.foes; i++) {
    if (sim.fz[i] > 34) continue;
    const kind = FOES[sim.ftype[i]];
    const left = Math.max(1, (kind.bite * sim.fhp[i]) / sim.fmax[i]);
    load += sim.fhp[i] + sim.farm[i] * 0.5;
    bites += left;
    reach += (left * Math.max(0.2, sim.fz[i])) / (sim.speed + kind.pace + 0.5);
  }
  if (bites > 0) {
    const leak = Math.max(0, 1 - (dps * 0.6 * (reach / bites)) / (load + 0.01));
    heads *= n / (n + bites * leak);
  }

  const seen = new Set();
  for (const g of sim.gates) {
    if (g.used || g.z <= 0 || g.z > 26) continue;
    const key = g.pair || `z${g.z.toFixed(2)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    let best = 0, width = 0;
    for (const o of sim.gates) {
      if (o !== g && (!g.pair || o.pair !== g.pair)) continue;
      best = Math.max(best, through(o, heads));
      width += o.w;
    }
    if (width < 7.9) best = Math.max(best, heads);   // there is a way round
    heads += 0.75 * (best - heads);
  }
  for (const b of sim.barrels) {
    if (!b.give || b.z < 1.5) continue;
    const broken = 0.7 * (1 - b.hp / b.max);
    if (b.give.squad) heads += b.give.squad * broken;
    else value += 1.1 * log2(GUNS[b.give.gun].power / GUNS[sim.gun].power) * broken;
  }
  value += 1.6 * log2(heads);

  if (sim.boss) {
    // Can this squad drop it before it arrives? Shots already on the way count.
    const b = sim.boss;
    let due = 0;
    for (let i = 0; i < sim.shots; i++) if (Math.abs(sim.bx[i] - b.x) < b.r && sim.bz[i] < b.z) due += sim.bdmg[i];
    const time = Math.max(1, (b.z - b.r - 2) / b.creep);
    value += 6 - 3 * Math.min(2, Math.max(0, b.hp - due * 0.7) / (dps * 0.5 * time));
  }
  return value;
}

// What a gate turns a head count into. Faster fire and more damage count as the
// number of extra soldiers they are about as good as.
function through(g, n) {
  switch (g.op) {
    case 'add': return Math.max(0.3, n + g.val);
    case 'mul': return n * g.val;
    case 'div': return n / g.val;
    default: return n * Math.pow(1 + g.val / 100, 0.7);
  }
}

// Plays a level start to finish and reports what happened.
export function playLevel(level, skill, seed = 1, limit = 240) {
  const sim = new Sim(level);
  const bot = new Bot(skill, seed);
  while (sim.status === 'running' && sim.time < limit) sim.step(bot.steer(sim));
  return {
    won: sim.status === 'won', left: sim.n, peak: sim.peak, time: sim.time, kills: sim.kills,
    lost: sim.lost, progress: sim.progress(), gun: GUNS[sim.gun].id,
  };
}

// The spots from which a level can be won without ever steering. There should be
// none: if there is one, the level asks nothing of you.
export function lazyWins(level) {
  return [-3, -2, -1, 0, 1, 2, 3].filter(x => {
    const sim = new Sim(level);
    while (sim.status === 'running' && sim.time < 240) sim.step(x);
    return sim.status === 'won';
  });
}

// The same player for the title screen, thinking one option per step instead of
// all at once, so a phone never drops a frame while it makes up its mind.
export class DemoBot extends Bot {
  constructor(seed) {
    super(SKILL.regular, seed);
    this.snapshot = new Sim();
    this.option = -1;
  }

  steer(sim) {
    if (this.option < 0) {
      if (sim.time < this.thinkAt) return this.aim;
      this.thinkAt = sim.time + this.skill.every;
      this.snapshot.copyFrom(sim).seed = this.rng.int(0, 1e9);
      this.option = 0;
      this.best = this.aim;
      this.bestValue = -Infinity;
    }
    const x = this.option === 0 ? this.aim : this.spots[this.option - 1];
    const s = this.scratch.copyFrom(this.snapshot);
    play(s, x, this.skill.sight);
    const value = worth(s) - Math.abs(x - this.aim) * 0.004;
    if (value > this.bestValue) { this.bestValue = value; this.best = x; }
    if (++this.option > this.spots.length) { this.option = -1; this.aim = this.best; }
    return this.aim;
  }
}
