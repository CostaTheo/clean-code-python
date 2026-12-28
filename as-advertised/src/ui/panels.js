// Everything that opens over the road: warnings, results, levels and settings.

import { CHAPTERS, LEVEL_COUNT } from '../sim/levels.js';
import { CROWD, HORDES, TIMES } from '../sim/sandbox.js';
import { GUNS } from '../sim/rules.js';
import { brief, full, parse } from '../numbers.js';
import { WARNINGS, picture } from './signs.js';

const STAR = 'M12 1.8l3.1 6.5 7.1.9-5.2 4.9 1.3 7.1L12 17.7l-6.3 3.5L7 14.1 1.8 9.2l7.1-.9Z';
const star = (on, delay = 0) => `<svg viewBox="0 0 24 24" class="${on ? 'on' : ''}" style="animation-delay:${delay}s" aria-hidden="true"><path d="${STAR}"/></svg>`;
const CLOSE = '<button class="round" data-do="goHome" aria-label="Close"><svg viewBox="0 0 24 24"><path d="M6 3.5 12 9.5l6-6L20.5 6l-6 6 6 6-2.5 2.5-6-6-6 6L3.5 18l6-6-6-6Z"/></svg></button>';
const CAUSES = { foe: 'Horde', gate: 'Red gates', barrel: 'Barrels', blade: 'Saw blades', blast: 'Explosions', goo: 'Goo', boss: 'Boss' };

export class Panels {
  constructor(root, game) {
    this.root = root;
    this.game = game;
    root.addEventListener('click', e => {
      const button = e.target.closest('[data-do]');
      if (button && !button.disabled) this.run(button.dataset.do, button.dataset.arg);
    });
  }

  run(action, arg) {
    this.game.audio.wake();
    this.game.audio.tap();
    this.game[action](arg);
  }

  open(html, focus = '.go') {
    this.root.innerHTML = html;
    this.root.hidden = false;
    this.root.scrollTop = 0;
    this.root.querySelector(focus)?.focus({ preventScroll: true, focusVisible: false });
  }

  close() { this.root.hidden = true; this.root.innerHTML = ''; }

  warning(id) {
    const [name, tip] = WARNINGS[id];
    this.open(`<div class="card warn"><div class="diamond">${picture(id)}</div><div class="plate"><h2>${name}</h2><p>${tip}</p></div>
      <button class="btn go" data-do="begin">Got it</button></div>`);
  }

  paused() {
    const { sound, music } = this.game.save.data.settings;
    this.open(`<div class="card"><h2>Paused</h2>
      ${toggle('music', 'Music', music)}${toggle('sound', 'Sound effects', sound)}
      <button class="btn go" data-do="resume">Resume</button>
      <div class="pair"><button class="btn" data-do="restart">Restart</button><button class="btn" data-do="goHome">Quit level</button></div></div>`);
    this.bindToggles();
  }

  won({ level, stars, left, best, three, two, lost, last }) {
    const goal = stars === 3 ? (best > left ? `Your best is ${best}.` : 'Your best yet.') : `${stars === 2 ? three : two} for ${stars === 2 ? 'three' : 'two'} stars.`;
    this.open(`<div class="card board"><h2>Level ${level} cleared</h2>
      <div class="stars" role="img" aria-label="${stars} of 3 stars">${[0, 1, 2].map(i => star(i < stars, 0.35 + i * 0.32)).join('')}</div>
      <p class="big">${left} <small>made it. ${goal}</small></p>
      ${causes(lost)}
      <button class="btn go" style="color:var(--ink)" data-do="${last ? 'startEndless' : 'play'}" data-arg="${level + 1}">${last ? 'Keep going: endless' : `Level ${level + 1}`}</button>
      <div class="pair" style="color:var(--ink)"><button class="btn" data-do="restart">Play again</button><button class="btn" data-do="levels">All levels</button></div></div>`);
  }

  lost({ level, percent, lost, tries, canSkip }) {
    this.open(`<div class="card"><p class="wrong">Wrong way <br>Go back</p>
      <p style="font-size:19px">Overrun ${percent}% of the way through level ${level}.</p>
      ${causes(lost)}
      <button class="btn go" data-do="restart">Try again</button>
      <button class="btn" data-do="goHome">Back to menu</button>
      ${canSkip ? `<button class="link" data-do="skip" data-arg="${level}">${tries} tries. Skip to level ${level + 1}</button>` : ''}</div>`);
  }

  endlessOver({ metres, best, record, lost, bosses }) {
    this.open(`<div class="card"><p class="wrong">Wrong way <br>Go back</p>
      <p class="big">${metres.toLocaleString('en-AU')}&nbsp;m <small>${bosses} boss${bosses === 1 ? '' : 'es'} down. ${record ? 'New best.' : `Best is ${best.toLocaleString('en-AU')} m.`}</small></p>
      ${causes(lost)}
      <button class="btn go" data-do="restart">Go again</button>
      <button class="btn" data-do="goHome">Back to menu</button></div>`);
  }

  // The set-up for a sandbox run. It is also the pause screen of one, where a change
  // takes hold on the spot.
  sandbox(live = false) {
    const { cheats, sim, save } = this.game, { sound, music } = save.data.settings;
    const pick = (key, label, options) => `<label class="row" for="set-${key}">${label}<select id="set-${key}" name="${key}">${options
      .map(([value, name]) => `<option value="${value}" ${value === cheats[key] ? 'selected' : ''}>${name}</option>`).join('')}</select></label>`;
    const by = n => [n, n === 1 ? 'Normal' : n === 'match' ? 'Keeps up with you' : `×${n < 1e6 ? full(n) : brief(n)}`];
    this.open(`<div class="card cheats"><header><h2>Sandbox</h2>${live ? '' : CLOSE}</header>
      <p>Every rule here bends. Nothing you do in the sandbox earns stars or records.</p>
      <div>
      ${live ? '' : pick('road', 'Road', [['empty', 'Empty'], ['endless', 'Endless'], ...Array.from({ length: LEVEL_COUNT }, (_, i) => [i + 1, `Level ${i + 1}`])])
        + pick('place', 'Place', CHAPTERS.map((name, i) => [i, name]))}
      <div class="count"><label for="set-soldiers">Soldiers</label><div>
        <button data-do="scale" data-arg="0.1" aria-label="÷10 soldiers">÷10</button>
        <input id="set-soldiers" inputmode="numeric" autocomplete="off" enterkeyhint="done" value="${full(live ? sim.heads : cheats.soldiers)}">
        <button data-do="scale" data-arg="10" aria-label="×10 soldiers">×10</button>
        <button data-do="scale" data-arg="Infinity" aria-label="Endless soldiers">∞</button></div>
        <small>No limit. The road is full at ${full(CROWD)}, so past that each figure stands for more than one.</small></div>
      ${pick('gun', 'Gun', GUNS.map((g, i) => [i, g.name]))}
      ${pick('damage', 'Damage', TIMES.map(by))}${pick('rate', 'Fire rate', TIMES.map(by))}${pick('horde', 'Horde strength', HORDES.map(by))}
      ${toggle('safe', 'Never lose a soldier', cheats.safe)}${toggle('oneHit', 'One-hit kills', cheats.oneHit)}
      ${toggle('gates', 'Gates multiply or divide', cheats.gates)}${toggle('slow', 'Slow motion', cheats.slow)}
      ${live ? toggle('music', 'Music', music) + toggle('sound', 'Sound effects', sound) : ''}</div>
      <button class="btn go" data-do="${live ? 'resume' : 'startSandbox'}">${live ? 'Resume' : 'Start'}</button>
      ${live ? '<div class="pair"><button class="btn" data-do="restart">Restart</button><button class="btn" data-do="setUp">Change road</button></div><button class="link" data-do="goHome">Quit the sandbox</button>' : ''}</div>`);
    this.bindCheats();
  }

  bindCheats() {
    const { game, root } = this, place = root.querySelector('[for=set-place]'), field = root.querySelector('#set-soldiers');
    const showPlace = () => { if (place) place.hidden = typeof game.cheats.road === 'number'; };
    for (const box of root.querySelectorAll('.switch')) {
      box.addEventListener('change', () => (box.name in game.cheats ? game.cheat(box.name, box.checked) : game.set(box.name, box.checked)));
    }
    for (const list of root.querySelectorAll('select')) {
      list.addEventListener('change', () => {
        const number = Number(list.value);
        game.cheat(list.name, Number.isNaN(number) ? list.value : number);
        showPlace();
      });
    }
    field.addEventListener('change', () => this.muster(parse(field.value)));
    field.addEventListener('focus', () => field.select());
    field.addEventListener('keydown', e => { if (e.key === 'Enter') field.blur(); });
    // A letter typed here is not a shortcut for the game.
    for (const el of [field, ...root.querySelectorAll('select')]) el.addEventListener('keydown', e => { if (e.key !== 'Escape') e.stopPropagation(); });
    showPlace();
  }

  // Puts a number of soldiers in the box and in the game. Nonsense leaves both alone.
  muster(count) {
    const { game } = this;
    if (count) game.cheat('soldiers', count);
    this.root.querySelector('#set-soldiers').value = full(game.cheating ? game.sim.heads : game.cheats.soldiers);
  }

  sandboxOver({ won, level, left, metres, kills, lost }) {
    this.open(`<div class="card">${won ? `<h2>Level ${level} cleared</h2><p class="big">${full(left)} <small>left standing.</small></p>`
      : `<p class="wrong">Wrong way <br>Go back</p><p style="font-size:19px">Overrun after ${full(metres)}&nbsp;m, with ${full(kills)} of them down.</p>`}
      ${causes(lost)}
      <button class="btn go" data-do="restart">Go again</button>
      <div class="pair"><button class="btn" data-do="setUp">Set-up</button><button class="btn" data-do="goHome">Back to menu</button></div></div>`);
  }

  levels() {
    const { save } = this.game;
    const reached = save.reached(LEVEL_COUNT);
    const tile = n => {
      const r = save.data.levels[n], open = n <= reached;
      return `<button class="tile ${n === reached && !r?.stars ? 'next' : ''}" ${open ? '' : 'disabled'} data-do="play" data-arg="${n}" aria-label="Level ${n}${r?.stars ? `, ${r.stars} stars` : open ? '' : ', locked'}">${n}<span>${[0, 1, 2].map(i => star(i < (r?.stars || 0))).join('')}</span></button>`;
    };
    const total = save.stars();
    this.open(`<div class="card board levels"><header><h2>All levels</h2>${CLOSE}</header>
      ${CHAPTERS.map((name, c) => {
        const ns = Array.from({ length: 10 }, (_, i) => c * 10 + i + 1);
        const got = ns.reduce((sum, n) => sum + (save.data.levels[n]?.stars || 0), 0);
        return `<h3>${name}<span>${got} of 30</span></h3><div class="grid">${ns.map(tile).join('')}</div>`;
      }).join('')}
      <p style="opacity:.85;font-size:16px">${total} of ${LEVEL_COUNT * 3} stars. Each level opens when you clear the one before it.</p></div>`, '.next');
    this.root.querySelector('.next')?.scrollIntoView({ block: 'center' });
  }

  settings(confirming = false) {
    const s = this.game.save.data.settings;
    this.open(`<div class="card"><h2>Settings</h2>
      <div>${toggle('music', 'Music', s.music)}${toggle('sound', 'Sound effects', s.sound)}
      ${navigator.vibrate ? toggle('buzz', 'Vibration', s.buzz) : ''}${toggle('shake', 'Screen shake', s.shake)}
      <label class="row" for="set-reach">Steering speed<input type="range" id="set-reach" min="0.7" max="2.2" step="0.05" value="${s.reach}"></label></div>
      <h3 style="font-weight:900;font-size:21px">How it stays fair</h3>
      <ul class="fair"><li>Every number you see is the one the game uses: gates, barrels, bosses, your squad.</li>
        <li>Levels are fixed. Same layout every try, and nothing adjusts to how you are doing.</li>
        <li>A test player with a quarter-second reaction delay beat all ${LEVEL_COUNT}, each from scratch, before they went in.</li>
        <li>The sandbox is kept apart. Its cheats never reach the levels, your stars or your records.</li>
        <li>Nothing to buy, no ads, no timers, no daily rewards.</li></ul>
      <button class="btn go" data-do="goHome">Done</button>
      ${confirming ? '<button class="btn" style="background:var(--stop);color:var(--white)" data-do="wipe">Yes, erase all progress</button>' : '<button class="link" data-do="askWipe">Reset progress</button>'}</div>`);
    this.bindToggles();
    this.root.querySelector('#set-reach').addEventListener('input', e => this.game.set('reach', Number(e.target.value)));
  }

  bindToggles() {
    for (const box of this.root.querySelectorAll('.switch')) box.addEventListener('change', () => this.game.set(box.name, box.checked));
  }
}

const toggle = (key, label, on) => `<label class="row" for="set-${key}">${label}<input type="checkbox" class="switch" id="set-${key}" name="${key}" ${on ? 'checked' : ''}></label>`;

function causes(lost) {
  const rows = Object.entries(lost).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).slice(0, 4);
  if (!rows.length) return '<p>You did not lose a single soldier.</p>';
  const most = rows[0][1];
  return `<div><p style="font-weight:800;margin-bottom:6px">What you lost, and to what</p><div class="causes">${rows.map(([k, n]) => `<div>${CAUSES[k]}<i style="width:${(n / most) * 100}%"></i><b>${brief(n)}</b></div>`).join('')}</div></div>`;
}
