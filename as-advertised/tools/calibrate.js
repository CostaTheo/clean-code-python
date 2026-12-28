// Sets how hard each level presses, so that difficulty climbs steadily instead of
// in random jumps, then places the stars. Writes src/sim/tuning.js.
//
//   npm run calibrate                      all 50 levels, about 40 minutes on four cores
//   npm run calibrate -- 7 21-30           just those
//   npm run calibrate -- --touch-up 7      start from the current table, skipping step 1
//
// 1. The "regular" test player tries each level many times at different pressures.
//    A curve through its wins and losses gives the pressure for the wanted win rate.
// 2. That estimate is checked by counting wins at the chosen pressure, and moved
//    until the count agrees. Staying in one spot must never win.
// 3. The "expert" test player must win from scratch.
// 4. What a good run keeps, by either player, sets the stars.

import { isMainThread } from 'node:worker_threads';
import { readFileSync, writeFileSync } from 'node:fs';
import { runAll, serve } from './pool.js';
import { DEBUTS, LEVEL_COUNT, buildLevel } from '../src/sim/levels.js';
import { SKILL, lazyWins, playLevel } from '../src/sim/bot.js';
import { TUNING } from '../src/sim/tuning.js';

const TRIES = 24, COUNT_TRIES = 12, CLOSE = 0.15, EXPERT_TRIES = 3;
const LOW = Math.log(0.35), HIGH = Math.log(5);

// Share of attempts the regular test player should win. New hazards get a softer
// first outing; every tenth level is a big boss and bites harder.
const CURVE = [[1, 0.99], [3, 0.97], [5, 0.92], [10, 0.8], [20, 0.6], [30, 0.44], [40, 0.31], [50, 0.2]];
function wanted(n) {
  const k = CURVE.findIndex(([at]) => at >= n), [b, bw] = CURVE[k], [a, aw] = CURVE[Math.max(0, k - 1)];
  const base = a === b ? bw : aw + ((bw - aw) * (n - a)) / (b - a);
  return Math.min(0.99, Math.max(0.1, base + (DEBUTS[n] ? 0.08 : 0) - (n % 10 === 0 ? 0.06 : 0)));
}

const at = (n, threat) => buildLevel(n, { threat, two: 0, three: 0 });
const sigmoid = v => 1 / (1 + Math.exp(-v));
// Test players never forget to pick up a gun. People do, at first, so the opening
// levels stay well below what a test player could handle.
const clamp = (n, v) => Math.max(LOW, Math.min(HIGH, Math.log(1.2 + 0.25 * n), v));
const tidy = v => Number(v.toFixed(3));        // exactly as it is written to the table

// Walks the pressure up after a win and down after a loss. It hovers where the
// outcome is in doubt, because that is where a run says most about the curve.
function explore({ n }) {
  const goal = Math.min(0.7, Math.max(0.3, wanted(n))), runs = [];
  let x = Math.log((TUNING[n]?.threat || 1) * 1.2);
  for (let k = 0; k < TRIES; k++) {
    const { won } = playLevel(at(n, Math.exp(x)), SKILL.regular, 100 + k);
    runs.push([x, won ? 1 : 0]);
    x = clamp(n, x + (1.2 / Math.pow(k + 2, 0.75)) * ((won ? 1 : 0) - goal));
  }
  return { n, runs };
}

// Best-fitting midpoint of a win curve with the given steepness, and its likelihood.
function fit(runs, slope) {
  let lo = LOW - 2, hi = HIGH + 2;
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2;
    const surplus = runs.reduce((sum, [x, won]) => sum + won - sigmoid(slope * (mid - x)), 0);
    if (surplus > 0) lo = mid; else hi = mid;
  }
  const middle = (lo + hi) / 2;
  const likelihood = runs.reduce((sum, [x, won]) => sum + Math.log(Math.max(1e-9, won ? sigmoid(slope * (middle - x)) : sigmoid(slope * (x - middle)))), 0);
  return { middle, likelihood };
}

// The curve assumes wins fall off smoothly. They mostly do, but a nudge in pressure
// can also change what a gate offers, so the last word goes to plain counting.
function settle({ n, threat }) {
  const goal = wanted(n);
  let best = null, step = 0.14, last = 0;
  threat = tidy(Math.exp(clamp(n, Math.log(threat))));
  for (let k = 0; k < 7; k++) {
    const level = at(n, threat), lazy = lazyWins(level).length > 0;
    const left = lazy ? [] : survivors(level, SKILL.regular, COUNT_TRIES, 300);
    const rate = lazy ? 1 : left.length / COUNT_TRIES, miss = Math.abs(rate - goal);
    if (!lazy && (!best || miss < best.miss)) best = { threat, left, rate, miss };
    if (left.length && miss <= CLOSE) break;
    const way = rate > goal ? 1 : -1;
    if (way === -last) step /= 2;
    last = way;
    threat = tidy(Math.exp(clamp(n, Math.log(threat) + way * step)));
  }
  best ||= { threat, left: [], rate: 0 };
  let expert = survivors(at(n, best.threat), SKILL.expert, EXPERT_TRIES, 1);
  for (let k = 0; k < 5 && !expert.length; k++) {
    best.threat = tidy(best.threat * 0.94);
    best.left = survivors(at(n, best.threat), SKILL.regular, COUNT_TRIES, 300);
    best.rate = best.left.length / COUNT_TRIES;
    expert = survivors(at(n, best.threat), SKILL.expert, EXPERT_TRIES, 1);
  }
  return { n, threat: best.threat, rate: best.rate, expert: expert.length, good: Math.max(share(expert, 0.5), share(best.left, 0.75)) };
}

// Head counts at the end of every run that was won, smallest first.
function survivors(level, skill, tries, seed) {
  const runs = Array.from({ length: tries }, (_, k) => playLevel(level, skill, seed + k));
  return runs.filter(r => r.won).map(r => r.left).sort((a, b) => a - b);
}
const share = (sorted, q) => sorted[Math.floor(sorted.length * q)] || 0;

if (!isMainThread) serve(job => (job.threat ? settle(job) : explore(job)));
else {
  const args = process.argv.slice(2), touchUp = args.includes('--touch-up');
  const span = (from, to = from) => Array.from({ length: to - from + 1 }, (_, i) => from + i);
  const picked = args.filter(a => /^\d/.test(a)).flatMap(a => span(...a.split('-').map(Number)));
  const numbers = picked.length ? picked : span(1, LEVEL_COUNT);
  const url = new URL(import.meta.url), began = Date.now();
  const since = () => `${((Date.now() - began) / 1000).toFixed(0)} s`;

  let jobs = numbers.map(n => ({ n, threat: TUNING[n]?.threat || 1 }));
  if (!touchUp) {
    const explored = await runAll(url, numbers.map(n => ({ n })), r => process.stderr.write(`${r.n} `));
    // How sharply wins fall off with pressure is shared by all levels.
    const slopes = Array.from({ length: 15 }, (_, i) => 1.5 + i * 0.5);
    const total = slope => explored.reduce((sum, r) => sum + fit(r.runs, slope).likelihood, 0);
    const slope = slopes.reduce((best, s) => (total(s) > total(best) ? s : best));
    console.error(`\nexplored in ${since()}, steepness ${slope}`);
    jobs = explored.map(({ n, runs }) => {
      const goal = wanted(n), { middle } = fit(runs, slope);
      return { n, threat: Math.exp(clamp(n, middle - Math.log(goal / (1 - goal)) / slope)) };
    });
  }
  // Longest first, so that no core sits idle at the end.
  const settled = (await runAll(url, jobs.reverse(), r => process.stderr.write(`${r.n} `))).reverse();
  console.error(`\nsettled in ${since()}`);

  const table = { ...TUNING };
  for (const { n, threat, rate, expert, good } of settled) {
    table[n] = { threat, two: Math.max(2, Math.round(good * 0.35)), three: Math.max(3, Math.round(good * 0.7)) };
    console.log(`L${n}`.padEnd(5), `threat ${threat.toFixed(2)}  regular ${Math.round(rate * 100)}% (aim ${Math.round(wanted(n) * 100)}%)  expert ${expert}/${EXPERT_TRIES}  a good run keeps ${good}`);
  }
  const rows = Object.entries(table).map(([n, t]) => `  ${n}: { threat: ${t.threat}, two: ${t.two}, three: ${t.three} },`);
  const file = new URL('../src/sim/tuning.js', import.meta.url);
  const head = readFileSync(file, 'utf8').split('export const')[0];
  writeFileSync(file, `${head}export const TUNING = {\n${rows.join('\n')}\n};\n`);
}
