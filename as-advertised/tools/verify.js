// Proves the claims the game makes about its levels. Fails loudly if any is untrue.
//
//   npm run verify             all 50 levels, a few minutes
//   npm run verify -- 1 10     just those
//
// For every level:
//   - the expert test player (0.25 s reaction delay) clears it from scratch
//   - one of the two test players reaches the head count asked for three stars
//   - staying in one spot loses, wherever that spot is
// For the endless road: every run ends, but not before the second boss.
// It also reports how often the weaker "regular" test player wins, which is the
// closest thing to a difficulty curve that can be measured without people.

import { isMainThread } from 'node:worker_threads';
import { runAll, serve } from './pool.js';
import { LEVEL_COUNT, buildEndless, buildLevel } from '../src/sim/levels.js';
import { Bot, SKILL, lazyWins, playLevel } from '../src/sim/bot.js';
import { Sim } from '../src/sim/sim.js';

const EXPERT_TRIES = 8, REGULAR_TRIES = 8, ENDLESS_RUNS = 12, TOO_LONG = 12 * 60;

function endlessRun(seed) {
  const level = buildEndless(seed), sim = new Sim(level), bot = new Bot(SKILL.regular, seed);
  while (sim.status === 'running' && sim.time < TOO_LONG) { level.extend(sim.dist); sim.step(bot.steer(sim)); }
  return { player: 'endless', metres: Math.floor(sim.dist), seconds: sim.time, bosses: sim.bossesDown, ended: sim.status === 'lost' };
}

function check({ n, player, seed }) {
  if (player === 'endless') return endlessRun(seed);
  const level = buildLevel(n);
  if (player === 'regular') {
    const runs = Array.from({ length: REGULAR_TRIES }, (_, k) => playLevel(level, SKILL.regular, 900 + k));
    const won = runs.filter(r => r.won).map(r => r.left);
    return { n, player, wins: won.length, best: Math.max(0, ...won) };
  }
  let tries = 0, firstWin = 0, best = 0;
  while (tries < EXPERT_TRIES && (!firstWin || best < level.stars.three)) {
    const run = playLevel(level, SKILL.expert, 500 + tries++);
    if (!run.won) continue;
    firstWin ||= tries;
    best = Math.max(best, run.left);
  }
  return { n, player, firstWin, best, lazy: lazyWins(level), three: level.stars.three };
}

if (!isMainThread) serve(check);
else {
  const [from = 1, to = LEVEL_COUNT] = process.argv.slice(2).map(Number);
  const numbers = Array.from({ length: to - from + 1 }, (_, i) => from + i), began = Date.now();
  // Longest first, so that no core sits idle at the end.
  const jobs = [];
  for (const n of [...numbers].reverse()) jobs.push({ n, player: 'expert' });
  if (numbers.length === LEVEL_COUNT) for (let k = 1; k <= ENDLESS_RUNS; k++) jobs.push({ player: 'endless', seed: k * 7919 });
  for (const n of [...numbers].reverse()) jobs.push({ n, player: 'regular' });
  const results = await runAll(new URL(import.meta.url), jobs);
  const failures = [];
  for (const n of numbers) {
    const expert = results.find(r => r.n === n && r.player === 'expert'), regular = results.find(r => r.n === n && r.player === 'regular');
    const faults = [];
    if (!expert.firstWin) faults.push(`expert never cleared it in ${EXPERT_TRIES} tries`);
    const best = Math.max(expert.best, regular.best);
    if (best < expert.three) faults.push(`three stars need ${expert.three}, best seen ${best}`);
    if (expert.lazy.length) faults.push(`can be won by staying at x = ${expert.lazy.join(', ')}`);
    failures.push(...faults.map(f => `level ${n}: ${f}`));
    console.log(`${faults.length ? 'FAIL' : 'ok  '} level ${String(n).padStart(2)}  expert cleared on try ${expert.firstWin || '-'}, at best ${best} left (three stars: ${expert.three}), regular won ${regular.wins}/${REGULAR_TRIES}`);
  }
  console.log('\nRegular test player, share of attempts won:');
  for (let a = 1; a <= LEVEL_COUNT; a += 10) {
    const band = results.filter(r => r.player === 'regular' && r.n >= a && r.n < a + 10);
    if (band.length) console.log(`  levels ${a}-${a + 9}: ${Math.round((100 * band.reduce((s, r) => s + r.wins, 0)) / (band.length * REGULAR_TRIES))}%`);
  }
  const runs = results.filter(r => r.player === 'endless').sort((a, b) => a.metres - b.metres);
  if (runs.length) {
    const middle = runs[runs.length >> 1], [first, last] = [runs[0], runs[runs.length - 1]];
    const minutes = r => (r.seconds / 60).toFixed(1);
    console.log(`\nEndless road, ${runs.length} runs by the same player: ${first.metres} to ${last.metres} m, ${minutes(first)} to ${minutes(last)} minutes, typically ${middle.metres} m and ${middle.bosses} bosses.`);
    if (runs.some(r => !r.ended)) failures.push('endless: a run did not end');
    if (middle.bosses < 2) failures.push('endless: a typical run ends before the second boss');
  }
  console.log(`\n${numbers.length} levels checked in ${((Date.now() - began) / 1000).toFixed(0)} s. ${failures.length ? `${failures.length} problems:\n  ${failures.join('\n  ')}` : 'Every one can be beaten, and none by standing still.'}`);
  process.exitCode = failures.length ? 1 : 0;
}
