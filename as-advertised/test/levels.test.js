import test from 'node:test';
import assert from 'node:assert/strict';
import { CHAPTERS, DEBUTS, LEVEL_COUNT, buildEndless, buildLevel, chapterOf } from '../src/sim/levels.js';
import { Sim } from '../src/sim/sim.js';
import { Bot, SKILL, lazyWins, worth } from '../src/sim/bot.js';
import { BLADE_R, FOE, MAX_SQUAD, SPAWN_Z, STEER, squadRadius } from '../src/sim/rules.js';

const all = Array.from({ length: LEVEL_COUNT }, (_, i) => buildLevel(i + 1));
const foesIn = level => new Set(level.items.filter(i => i.kind === 'horde').flatMap(i => i.mix || [i.type]));

test('a level is the same level every time', () => {
  for (const level of all) assert.deepEqual(buildLevel(level.id), level);
  assert.equal(new Set(all.map(l => JSON.stringify(l.items))).size, LEVEL_COUNT, 'and no two are alike');
});

test('every level runs in order and ends with its only boss', () => {
  for (const { id, items } of all) {
    for (let i = 1; i < items.length; i++) assert.ok(items[i].at >= items[i - 1].at, `level ${id} is out of order`);
    assert.equal(items.filter(i => i.kind === 'boss').length, 1);
  }
});

test('ten levels to a chapter', () => {
  assert.deepEqual(CHAPTERS.map((_, c) => all.filter(l => chapterOf(l.id) === c).length), CHAPTERS.map(() => 10));
});

test('nothing turns up before its warning sign, and the sign is never a lie', () => {
  const first = {
    blade: l => l.items.some(i => i.kind === 'blade'), drum: l => l.items.some(i => i.kind === 'drum'),
    sway: l => l.items.some(i => i.sway), brute: l => foesIn(l).has(FOE.brute), runner: l => foesIn(l).has(FOE.runner),
    tradie: l => foesIn(l).has(FOE.tradie), giant: l => foesIn(l).has(FOE.giant), gasser: l => foesIn(l).has(FOE.gasser), spitter: l => foesIn(l).has(FOE.spitter),
  };
  const sign = { blade: 'blades', drum: 'drums', sway: 'sliders', brute: 'bouncers', runner: 'runners', tradie: 'hardhats', giant: 'giants', gasser: 'gassers', spitter: 'spitters' };
  for (const [thing, present] of Object.entries(first)) {
    const debut = Number(Object.keys(DEBUTS).find(n => DEBUTS[n] === sign[thing]));
    assert.equal(all.find(present).id, debut, `${thing} first appears on level ${debut}`);
  }
  for (const [n, id] of Object.entries(DEBUTS)) assert.ok(all[n - 1].pieces.some(p => p.id === id), `level ${n} shows ${id}`);
});

test('every level hands out at least two guns', () => {
  for (const { id, items } of all) {
    const guns = items.filter(i => i.give?.gun !== undefined).map(i => i.give.gun);
    assert.ok(guns.length >= 2, `level ${id} has ${guns.length}`);
    assert.equal(new Set(guns).size, guns.length, `level ${id} offers the same gun twice`);
  }
});

// Works out every place the squad could be, moment by moment, moving no faster than
// it can. If any path is left at the end, the saws can be passed without a scratch.
function canThread(saws, level, count) {
  const wide = squadRadius(count) + BLADE_R + 0.1, long = squadRadius(count) * 0.92 + BLADE_R + 0.1;
  const step = 0.05, dt = 1 / 30, cells = 147, reach = Math.floor((STEER * dt) / step);
  const start = (SPAWN_Z + saws[0].at) / level.speed - 2.5, end = (SPAWN_Z + saws.at(-1).at) / level.speed + 1.2;
  let open = new Array(cells).fill(true);
  for (let t = start; t < end; t += dt) {
    open = open.map((_, i) => open.slice(Math.max(0, i - reach), i + reach + 1).some(Boolean) && saws.every(saw => {
      const z = (SPAWN_Z + saw.at - level.speed * t) / long, x = (saw.x0 + saw.amp * Math.sin(t * saw.swing + saw.phase) + 3.65 - i * step) / wide;
      return x * x + z * z > 1;
    }));
  }
  return open.some(Boolean);
}

test('every run of saws can be passed untouched, even by three times the squad expected', () => {
  let runs = 0;
  for (const level of all) {
    for (const piece of level.pieces.filter(p => p.id === 'blades')) {
      const from = piece.at - SPAWN_Z, saws = level.items.filter(i => i.kind === 'blade' && i.at >= from && i.at < from + 45);
      assert.ok(saws.length >= 2);
      for (const size of [1, 2, 3]) assert.ok(canThread(saws, level, Math.min(MAX_SQUAD, piece.n * size)), `level ${level.id}, ${Math.round(piece.n * size)} soldiers`);
      runs++;
    }
  }
  assert.ok(runs > 10);
});

test('stars ask for more each time', () => {
  for (const { id, stars } of all) assert.ok(stars.two >= 2 && stars.three > stars.two, `level ${id}: ${stars.two}, ${stars.three}`);
});

// The test players set every level's difficulty, so their judgement has to be sound.
test('a test player always values more soldiers over fewer', () => {
  for (const id of [7, 18, 48]) {
    const sim = new Sim(all[id - 1]), bot = new Bot(SKILL.regular, 1);
    for (let look = 1; sim.status === 'running' && sim.time < 90; sim.step(bot.steer(sim))) {
      if (sim.time < look || sim.n < 4) continue;
      look = sim.time + 1;
      const fewer = new Sim().copyFrom(sim);
      fewer.dismiss(Math.ceil(sim.n * 0.4), 'foe');
      assert.ok(worth(sim) > worth(fewer), `level ${id} at ${sim.time.toFixed(0)} s: ${sim.n} soldiers rated ${worth(sim).toFixed(2)}, ${fewer.n} rated ${worth(fewer).toFixed(2)}`);
    }
  }
});

test('no level can be won by staying in one spot', () => {
  for (const level of all) assert.deepEqual(lazyWins(level), [], `level ${level.id}`);
});

test('endless road never runs out and keeps getting harder', () => {
  const level = buildEndless(12345);
  for (let dist = 0; dist < 4000; dist += 50) {
    level.extend(dist);
    assert.ok(level.items.at(-1).at > dist, `road ends at ${dist}`);
  }
  const bosses = level.items.filter(i => i.kind === 'boss');
  assert.ok(bosses.length > 10);
  for (let lap = 2; lap < bosses.length; lap++) assert.ok(bosses[lap].hp > bosses[lap - 2].hp * 1.3, `boss ${lap + 1}`);
  // The road is built against a reference squad. If that stops growing, the road stays easy for ever.
  const squad = level.pieces.filter(p => p.id === 'finale').map(p => p.n);
  assert.ok(squad[2] > 100 && squad[5] > 170, `reference squad: ${squad.slice(0, 6).map(Math.round)}`);
  for (let i = 1; i < level.items.length; i++) assert.ok(level.items[i].at >= level.items[i - 1].at);
});

test('without steering, nobody gets far on the endless road', () => {
  for (let seed = 1; seed <= 40; seed++) {
    for (const x of [-3, -1, 0, 1, 3]) {
      const level = buildEndless(seed * 104729), sim = new Sim(level);
      while (sim.status === 'running' && sim.time < 300) { level.extend(sim.dist); sim.step(x); }
      assert.equal(sim.status, 'lost');
      assert.ok(sim.bossesDown < 3, `seed ${seed * 104729} at x = ${x} beat ${sim.bossesDown} bosses`);
    }
  }
});
