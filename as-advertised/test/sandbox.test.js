import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CROWD, HORDES, Sandbox, TIMES, buildRoad, shape, tidy, times } from '../src/sim/sandbox.js';
import { Sim } from '../src/sim/sim.js';
import { CHAPTERS, buildLevel } from '../src/sim/levels.js';
import { FOE, GUN, GUNS, MAX_FOES, MAX_SHOTS, MAX_SQUAD, TICK } from '../src/sim/rules.js';
import { brief, full, parse } from '../src/numbers.js';

// A sandbox run with this set-up. Any items given lie on an otherwise empty road.
function box(set, items) {
  const all = tidy({ road: 'empty', gates: false, ...set }), level = buildRoad(all, 5);
  return new Sandbox(all).load(items ? { ...level, items: items.sort((a, b) => a.at - b.at) } : level);
}
const run = (sim, seconds, steer = 0) => {
  for (let t = 0; t < seconds && sim.status === 'running'; t += TICK) {
    sim.level.extend?.(sim.along);
    sim.step(typeof steer === 'function' ? steer(sim) : steer);
  }
  return sim;
};
const gate = (op, val, extra = {}) => ({ kind: 'gate', at: -30, x: 0, x0: 0, w: 8, op, val, min: val, max: val, cost: 0, pair: 0, ...extra });
const blade = { kind: 'blade', at: -30, x0: 0, amp: 0, swing: 0, phase: 0 };
const horde = (type, count, hp) => ({ kind: 'horde', at: -30, type, count, hp, x0: -1, x1: 1 });
const total = lost => Object.values(lost).reduce((a, b) => a + b, 0);
const near = (a, b, slack, what) => assert.ok(Math.abs(a - b) <= slack, `${what}: ${a} is not within ${slack} of ${b}`);
const SIZES = [1, 299, 300, 301, 1499, 1500, 1501, 25000, 1e6, 1e15, 1e200];

test('the number of soldiers has no limit here, and still has one in the levels', () => {
  for (const size of SIZES) {
    const sim = box({ soldiers: size });
    assert.deepEqual([sim.heads, sim.n], [size, Math.min(size, CROWD)]);
    sim.recruit(size);
    assert.deepEqual([sim.heads, sim.n], [size * 2, Math.min(size * 2, CROWD)]);
  }
  const fair = new Sim(buildLevel(1));
  fair.recruit(1e6);
  assert.deepEqual([fair.heads, fair.n], [MAX_SQUAD, MAX_SQUAD]);
});

test('no part of the fair game knows the sandbox exists', () => {
  for (const file of ['sim', 'levels', 'rules', 'tuning', 'bot']) {
    assert.doesNotMatch(readFileSync(new URL(`../src/sim/${file}.js`, import.meta.url), 'utf8'), /import[^;]*sandbox/);
  }
});

test('endless soldiers stay endless whatever hits them', () => {
  const sim = run(box({ soldiers: Infinity }, [blade, gate('div', 5, { at: -28 }), gate('add', -40, { at: -26 }), horde(FOE.brute, 9, 1e9)]), 20);
  assert.deepEqual([sim.status, sim.heads, sim.n, total(sim.lost)], ['running', Infinity, CROWD, 0]);
});

test('gates do exactly what is written on them at any size', () => {
  for (const [op, val, before, after] of [['mul', 3, 1e6, 3e6], ['mul', 10, 1500, 15000], ['div', 2, 1000001, 500001], ['div', 5, 1600, 320],
    ['add', 14, 5000, 5014], ['add', -400, 5000, 4600], ['add', -1, 1500, 1499], ['mul', 2, 1e200, 2e200]]) {
    const sim = run(box({ soldiers: before }, [gate(op, val)]), 9);
    assert.deepEqual([sim.heads, sim.n], [after, Math.min(after, CROWD)], `${op} ${val} on ${before}`);
  }
  assert.equal(run(box({ soldiers: 2000 }, [gate('add', -2000)]), 9).status, 'lost');
});

test('with every gate multiplying, plus becomes times and minus becomes divide', () => {
  const after = (op, val, extra) => run(box({ soldiers: 1200, gates: true }, [gate(op, val, extra)]), 9).heads;
  assert.equal(after('add', 4), 3600);
  assert.equal(after('add', 200), 12000);
  assert.equal(after('add', -4), 400);
  assert.equal(after('mul', 2), 2400);
  assert.equal(after('add', -10, { min: -10, max: 16, cost: 1 }), 6000, 'one you shoot climbs to its limit');
  assert.equal(after('add', -10, { min: -10, max: 16, cost: 1e9 }), 1200, 'and does no harm if you do not');
});

test('a crowd of any size stays on the road, wherever it is steered', () => {
  for (const size of SIZES) for (const x of [-3.6, 0, 3.6]) {
    const sim = run(box({ soldiers: size }), 2, x), { deep } = shape(sim.n);
    for (let i = 0; i < sim.n; i++) assert.ok(Math.abs(sim.sx[i]) <= 3.8 && Math.abs(sim.sz[i]) <= deep * 1.01, `${size} at ${x}: soldier ${i} stands at ${sim.sx[i]}, ${sim.sz[i]}`);
  }
});

test('a saw takes the same share of any army', () => {
  const share = soldiers => { const sim = run(box({ soldiers }, [blade]), 9); return sim.lost.blade / soldiers; };
  const few = share(CROWD);
  assert.ok(few > 0.05 && few < 0.6, `it takes ${few}`);
  for (const size of [1e5, 1e9, 1e15]) near(share(size), few, 0.02, `share of ${size}`);
});

test('a bite costs as many soldiers as the biter is worth', () => {
  for (const strength of [1, 100, 1e4]) {
    const sim = run(box({ soldiers: 1e6, horde: strength }, [horde(FOE.walker, 3, 1e12)]), 12);
    assert.deepEqual([sim.lost.foe, sim.foes], [3 * strength, 0]);
  }
  assert.equal(run(box({ soldiers: 500, horde: 1000 }, [horde(FOE.walker, 1, 1e12)]), 12).status, 'lost');
});

test('each foe keeps its own worth as others fall around it', () => {
  const sim = box({ soldiers: 1e6 }, []), worth = [];
  for (let k = 0; k < 60; k++) { sim.set.horde = HORDES[k % 5]; sim.addFoe(FOE.walker, 0, 30, 10); worth.push(sim.fhp[k] / 10); }
  for (let k = 0; k < 60; k += 3) sim.fhp[k] = 0;
  sim.clearDead();
  assert.equal(sim.foes, 40);
  for (let i = 0; i < sim.foes; i++) assert.equal(sim.fworth[i], sim.fhp[i] / 10);
});

test('nobody is ever lost with that cheat on, on any road', () => {
  for (const road of [5, 20, 35, 50]) {
    const sim = run(box({ road, soldiers: 1000, safe: true, horde: 10 }), 200, s => Math.sin(s.time) * 3);
    assert.deepEqual([sim.status, total(sim.lost)], ['won', 0], `level ${road}`);
  }
});

test('one hit brings down anything', () => {
  const sim = box({ soldiers: 1, gun: GUN.pistol, oneHit: true, safe: true, horde: 1e9 }, [horde(FOE.tradie, 1, 50)]);
  run(sim, 9);
  assert.equal(sim.kills, 1);
  sim.send('boss');
  run(sim, 9);
  assert.deepEqual([sim.kills, sim.boss], [2, null]);
});

test('total firepower is the same however it is split into shots', () => {
  for (const [id, gun] of GUNS.entries()) for (const rate of TIMES) for (const soldiers of [1, 48, 300, 900, 1500, 1e7]) {
    const sim = box({ soldiers, gun: id, rate, damage: 5 });
    let fired = 0, most = 0;
    const addShot = sim.addShot.bind(sim);
    sim.addShot = (x, z, slant, dmg, g) => { assert.ok(sim.shots < MAX_SHOTS, 'a shot was dropped'); fired += dmg; addShot(x, z, slant, dmg, g); };
    const seconds = 6;
    for (let t = 0; t < seconds * 60; t++) { sim.step(0); most = Math.max(most, sim.shots); }
    const due = soldiers * gun.rate * gun.pellets * gun.dmg * rate * 5 * seconds;
    near(fired / due, 1, 0.2 / Math.min(1, gun.rate * rate) / Math.min(48, soldiers) + 0.01, `${soldiers} with ${gun.name} at ×${rate}`);
  }
});

test('what you send for is a match for an army of any size', () => {
  const share = (soldiers, what) => {
    const sim = box({ soldiers });
    assert.equal(sim.send(what), true);
    return (sim.boss ? sim.boss.hp : sim.fhp.slice(0, sim.foes).reduce((a, b) => a + b, 0)) / soldiers;
  };
  for (const what of ['horde', 'boss']) for (const size of [1e5, 1e8]) near(share(size, what) / share(1500, what), 1, 0.01, `${what} for ${size}`);
});

test('a boss you send for holds up the level, but does not finish it', () => {
  const sim = box({ road: 3, soldiers: 1000 });
  run(sim, 4);
  const { along, dist } = sim;
  assert.equal(sim.send('boss'), true);
  assert.equal(sim.send('boss'), false, 'one at a time');
  run(sim, 2.5);
  assert.equal(sim.along, along, 'the level waits');
  assert.ok(sim.dist > dist + 5, 'while the road rolls on');
  sim.send('blast');
  run(sim, 0.1);
  assert.deepEqual([sim.boss, sim.foes, sim.bossesDown, sim.ending], [null, 0, 0, 0]);
  assert.equal(run(sim, 120, s => Math.sin(s.time) * 3).status, 'won');
  assert.equal(sim.bossesDown, 1);

  const empty = box({ soldiers: 1000 });
  empty.send('boss');
  empty.send('blast');
  assert.equal(run(empty, 4).status, 'running', 'an empty road never ends');
});

test('nobody fills the gaps in front of a boss, so a losing fight is soon over', () => {
  const sim = box({ soldiers: 1e6 });
  sim.send('boss');
  while (!sim.lost.boss) sim.step(0);
  run(sim, 1);
  assert.ok(sim.boss && sim.n < CROWD, `${sim.n} on the road`);
  sim.send('blast');
  run(sim, 1);
  assert.equal(sim.n, CROWD, 'with the boss gone they do');
  for (const road of [26, 48]) assert.notEqual(run(box({ road, soldiers: 1e6, horde: 'match', gates: true }), 240).status, 'running', `level ${road}`);
});

test('the other buttons', () => {
  const sim = box({ soldiers: 1500, gun: 0 });
  sim.multiply(10);
  assert.equal(sim.heads, 15000);
  sim.multiply(0.1);
  sim.multiply(0.1);
  assert.deepEqual([sim.heads, sim.n, total(sim.lost)], [150, 150, 0]);
  for (let k = 1; k <= GUNS.length; k++) { sim.nextGun(); assert.equal(sim.gun, k % GUNS.length); }
  assert.deepEqual([times(5, 0.1), times(Infinity, 0.1), times(1e308, 10), times(1000, 0.1)], [1, 1e6, Infinity, 100]);

  while (sim.send('gates'));
  const rows = [...new Set(sim.gates.map(g => g.z))].sort((a, b) => a - b);
  assert.ok(rows.length > 2 && sim.gates.length === rows.length * 2);
  for (let k = 1; k < rows.length; k++) assert.ok(rows[k] - rows[k - 1] >= 5, 'gates stand clear of each other');

  while (sim.send('horde'));
  assert.equal(sim.foes, MAX_FOES);
  sim.send('blast');
  sim.step(0);
  assert.equal(sim.foes, 0);
});

test('the endless road starts with proper crowds, in the place you picked', () => {
  for (const place of CHAPTERS.keys()) {
    const sim = box({ road: 'endless', place, soldiers: 1000, safe: true });
    assert.deepEqual([sim.level.chapter, sim.level.placeOf(0), sim.dist], [place, place, 0]);
    run(sim, 1);
    assert.ok(sim.next > sim.level.skip, 'something is already on its way');
    assert.equal(sim.level.items.slice(sim.level.skip).find(it => it.kind === 'boss').chapter, place);
    run(sim, 150);
    assert.ok(sim.bossesDown >= 1 && sim.next < sim.level.items.length, 'and it goes on');
  }
});

test('a saved set-up survives, and a spoilt one is put right', () => {
  const mine = tidy({ road: 37, place: 4, soldiers: Infinity, gun: 7, damage: 1000, rate: 100, horde: 'match', safe: true, oneHit: true, gates: false, slow: true });
  assert.deepEqual(tidy(JSON.parse(JSON.stringify(mine))), mine);
  for (const junk of [undefined, null, 'text', 7, [], { road: 51, place: 9, soldiers: 'lots', gun: -1, damage: 0, rate: 'x', horde: 3, more: 1 }, { soldiers: -4 }, { soldiers: NaN }]) {
    const set = tidy(junk);
    assert.ok(set.soldiers >= 1 && Object.keys(set).length === Object.keys(mine).length);
    run(new Sandbox(set).load(buildRoad(set, 3)), 1);
  }
});

test('numbers read well at any size and can be typed in any usual way', () => {
  const said = { 7: '7', 9999: '9999', 10000: '10K', 12345: '12.3K', 999960: '1M', 4600000: '4.6M', 3e9: '3B', 1.25e13: '12.5T', 2e18: '2E18' };
  for (const [n, text] of Object.entries(said)) assert.equal(brief(Number(n)), text);
  assert.deepEqual([brief(Infinity), full(Infinity), full(1500), full(123456789), full(1e9)], ['∞', '∞', '1,500', '123,456,789', '1B']);
  const typed = { '1,500': 1500, ' 20k ': 20000, '3.5 million': 3.5e6, '2bn': 2e9, '1e6': 1e6, '∞': Infinity, unlimited: Infinity, 0: 0, '': null, 'ten': null, '-5': null };
  for (const [text, n] of Object.entries(typed)) assert.equal(parse(text), n, text);
});
