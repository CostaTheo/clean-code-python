import test from 'node:test';
import assert from 'node:assert/strict';
import { Sim } from '../src/sim/sim.js';
import { buildLevel } from '../src/sim/levels.js';
import { FOE, FOES, GUN, GUNS, MAX_SQUAD, MUZZLES, TICK } from '../src/sim/rules.js';

// A bare stretch of road with only the given items on it.
const road = (items, start = { n: 10, gun: GUN.pistol }) => new Sim({
  seed: 7, chapter: 0, speed: 5, length: 100, start, items: items.sort((a, b) => a.at - b.at),
}, { loud: true });
const run = (sim, seconds, steer = 0) => {
  for (let t = 0; t < seconds && sim.status === 'running'; t += TICK) sim.step(typeof steer === 'function' ? steer(sim) : steer);
  return sim;
};
const gate = (op, val, extra = {}) => ({ kind: 'gate', at: -20, x: 0, x0: 0, w: 8, op, val, min: val, max: val, cost: 0, pair: 0, ...extra });
const wander = sim => Math.sin(sim.time * 1.1) * 3;
const total = lost => Object.values(lost).reduce((a, b) => a + b, 0);
const near = (a, b, slack, what) => assert.ok(Math.abs(a - b) <= slack, `${what}: ${a} is not within ${slack} of ${b}`);

test('the same steering always gives the same result', () => {
  for (const n of [3, 17, 34, 48]) {
    const a = run(new Sim(buildLevel(n)), 40, wander), b = run(new Sim(buildLevel(n)), 40, wander);
    assert.deepEqual([a.n, a.time, a.kills, a.status, a.lost], [b.n, b.time, b.kills, b.status, b.lost]);
  }
});

test('a copy carries on exactly like the original', () => {
  for (const n of [9, 24, 40]) {
    const a = run(new Sim(buildLevel(n)), 14, wander), b = new Sim().copyFrom(a);
    run(a, 6, wander);
    run(b, 6, wander);
    assert.deepEqual([b.n, b.x, b.dist, b.foes, b.shots, b.kills, b.lost], [a.n, a.x, a.dist, a.foes, a.shots, a.kills, a.lost]);
    assert.deepEqual(Array.from(b.fz.subarray(0, b.foes)), Array.from(a.fz.subarray(0, a.foes)));
  }
});

test('gates do exactly what is written on them', () => {
  for (const [op, val, before, after] of [['add', 14, 10, 24], ['add', -4, 10, 6], ['mul', 2, 10, 20], ['mul', 3, 7, 21], ['div', 2, 9, 5]]) {
    assert.equal(run(road([gate(op, val)], { n: before, gun: 0 }), 7).n, after, `${op} ${val} on ${before}`);
  }
  assert.equal(run(road([gate('rate', 20)]), 7).rateMul, 1.2);
  assert.equal(run(road([gate('dmg', 15)]), 7).dmgMul, 1.15);
  assert.equal(run(road([gate('add', -50)]), 7).status, 'lost');
});

test('only one gate of a pair ever counts', () => {
  const pair = () => road([gate('add', 5, { x: -2, x0: -2, w: 4, pair: 1 }), gate('add', 30, { x: 2, x0: 2, w: 4, pair: 1 })]);
  assert.equal(run(pair(), 7, -2).n, 15);
  assert.equal(run(pair(), 7, 2).n, 40);
  assert.ok([15, 40].includes(run(pair(), 7, 0).n), 'dead centre takes one side, not both');
});

test('shooting a gate raises it to its limit and no further', () => {
  const sim = road([gate('add', -10, { min: -10, max: 12, cost: 0.5 })]);
  run(sim, 5.4);
  assert.equal(sim.gates[0].val, 12);
  assert.equal(run(sim, 2).n, 22);
  const dodged = run(road([gate('add', -4, { min: -4, max: 12, cost: 1e6 })]), 7);
  assert.equal(dodged.n, 6, 'without enough fire it stays red');
});

test('a barrel breaks when its number runs out, and pays what it shows', () => {
  const sim = road([{ kind: 'barrel', at: -10, x: 0, hp: 40, give: { squad: 9 } }]);
  let dealt = 0, last = 40;
  while (sim.n === 10 && sim.time < 9) {
    sim.step(0);
    if (sim.barrels[0]) { dealt += last - sim.barrels[0].hp; last = sim.barrels[0].hp; }
  }
  assert.equal(sim.n, 19);
  assert.ok(dealt <= 40 && dealt > 40 - 10, `took ${dealt} before the final shot`);
});

test('at the size limit a barrel announces what you really gained', () => {
  const sim = road([{ kind: 'barrel', at: -28, x: 0, hp: 60, give: { squad: 20 } }], { n: MAX_SQUAD - 5, gun: GUN.minigun });
  run(sim, 2);
  assert.equal(sim.n, MAX_SQUAD);
  assert.equal(sim.feed.find(e => e.type === 'join').a, 5);
});

test('a gun barrel arms the whole squad', () => {
  assert.equal(run(road([{ kind: 'barrel', at: -10, x: 0, hp: 5, give: { gun: GUN.minigun } }]), 6).gun, GUN.minigun);
});

test('a shambler costs one soldier, a wounded bouncer costs its share of ten', () => {
  const foe = (type, health) => {
    const sim = road([], { n: 40, gun: GUN.pistol });
    sim.shoot = () => {};                       // hold fire, just let it arrive
    sim.addFoe(type, 0, 10, 100);
    sim.fhp[0] = sim.fmax[0] * health;
    return 40 - run(sim, 6).n;
  };
  assert.equal(foe(FOE.walker, 1), 1);
  assert.equal(foe(FOE.brute, 1), 10);
  assert.equal(foe(FOE.brute, 0.5), 5);
});

test('firepower is the head count times the gun, even past the muzzle limit', () => {
  const dps = (n, gun) => {
    const sim = road([], { n, gun });
    sim.boss = { x: 0, z: 9, r: 30, hp: 1e9, max: 1e9, state: 'still', hurt: 0, t: 0, creep: 0, chew: 0 };
    sim.runBoss = () => {};
    run(sim, 2);
    const before = sim.boss.hp;
    run(sim, 8);
    return (before - sim.boss.hp) / 8;
  };
  for (const [i, gun] of GUNS.entries()) near(dps(20, i) / (20 * gun.rate * gun.dmg * gun.pellets), 1, 0.05, gun.id);
  near(dps(MUZZLES * 4, GUN.rifle) / dps(MUZZLES, GUN.rifle), 4, 0.1, 'four times the squad');
});

test('the power each gun is rated at is the damage it does', () => {
  for (const gun of GUNS) near((gun.rate * gun.dmg * gun.pellets) / gun.power, 1, gun.pellets > 1 ? 0.25 : 0.02, gun.id);
});

test('nobody is lost or gained without a cause', () => {
  for (const n of [6, 14, 23, 33, 45]) {
    const level = buildLevel(n), sim = new Sim(level, { loud: true });
    let gained = 0, fell = 0;
    while (sim.status === 'running' && sim.time < 70) {
      sim.step(wander(sim));
      for (const e of sim.feed) {
        if (e.type === 'join') gained += e.a;
        if (e.type === 'gate' && e.a > 0) gained += e.a;
        if (e.type === 'fall') fell++;
      }
      sim.feed.length = 0;
      assert.ok(sim.n <= MAX_SQUAD);
    }
    assert.equal(total(sim.lost), fell, `level ${n}: every loss is counted against something`);
    assert.equal(sim.n, level.start.n + gained - fell, `level ${n}: the head count adds up`);
  }
});

test('a saw clipping the edge costs a few soldiers, not the squad', () => {
  const clip = x => {
    const sim = road([{ kind: 'blade', at: -20, x0: x, amp: 0, swing: 1, phase: 0 }], { n: 80, gun: 0 });
    return 80 - run(sim, 8).n;
  };
  assert.equal(clip(3.2), 0, 'clear of it');
  assert.ok(clip(2.2) > 0 && clip(2.2) < 28, `a graze took ${clip(2.2)}`);
  assert.ok(clip(0) < 62, `a direct hit took ${clip(0)}`);
});

test('by the time a boss takes its stand, the road in front of it is clear', () => {
  for (let n = 1; n <= 50; n++) {
    const sim = new Sim(buildLevel(n));
    while (!(sim.boss && sim.boss.state !== 'enter') && sim.time < 150) {
      if (sim.n < 60) sim.recruit(60);          // carried through, this is about the layout
      sim.step(0);
    }
    assert.ok(sim.boss, `level ${n} has a boss`);
    const ahead = [...sim.gates, ...sim.blades, ...sim.drums, ...sim.barrels].filter(o => o.z > 0);
    assert.equal(ahead.length, 0, `level ${n} left ${ahead.length} things stranded before the boss`);
  }
});

test('everything that strikes from afar is marked on the road at least 0.8 s before', () => {
  const causes = new Set(), used = new Set(), known = new Set();
  for (let n = 1; n <= 50; n++) {
    const boss = buildLevel(n).items.find(i => i.kind === 'boss');
    const sim = road([{ ...boss, at: -10 }], { n: 150, gun: GUN.pistol });
    sim.addFoe(FOE.spitter, 1, 30, 1e6);
    boss.moves.forEach(m => known.add(m));
    for (let t = 0; t < 25; t += TICK) {
      if (sim.n < 150) sim.recruit(150 - sim.n);
      if (sim.boss) { sim.boss.hp = sim.boss.max; if (sim.boss.state !== 'enter') sim.boss.z = sim.boss.stand; }
      sim.step(wander(sim));
      for (const e of sim.feed) {
        if (e.type === 'tell') used.add(e.b);
        if (e.type !== 'strike') continue;
        causes.add(e.b.cause);
        assert.ok(e.b.t >= 0.8, `level ${n}: a ${e.b.cause} mark gave ${e.b.t.toFixed(2)} s`);
      }
      sim.feed.length = 0;
    }
  }
  assert.deepEqual([...used].sort(), [...known].sort(), 'saw every move that any boss has');
  assert.deepEqual([...causes].sort(), ['boss', 'goo']);
});

test('hard hats stop five hits, whatever the gun', () => {
  const sim = road([], { n: 1, gun: 0 });
  sim.addFoe(FOE.tradie, 0, 20, 1);
  for (let k = 0; k < FOES[FOE.tradie].armour; k++) sim.hurtFoe(0, 1e6);
  assert.ok(sim.fhp[0] > 0);
  sim.hurtFoe(0, 1e6);
  assert.equal(sim.fhp[0], 0);
});
