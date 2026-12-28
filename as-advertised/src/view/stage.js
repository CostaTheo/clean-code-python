// Draws a Sim. It reads the simulation and never writes to it.
// Simulation z runs away from the player; three.js looks down -z, hence the minus signs.

import { Crowd, THREE, colour, world } from './kit.js';
import { bossModel, foeModels, gunModels, outlines, ranker, rankerGuns, soldier } from './cast.js';
import { barrel, bit, blade, drum, gateFrame, rocketBody } from './props.js';
import { DECAL, Decals, Lettering, Panels, Puffs, Tracers } from './fx.js';
import { Place } from './places.js';
import { FOE, FOES, GUN, GUNS, MAX_SQUAD } from '../sim/rules.js';
import { brief } from '../numbers.js';

const CLOTHES = [0x7d4fa3, 0xa83f4c, 0x3f7396, 0x9a7336, 0x557a4f, 0x77778a, 0xc46a3a].map(colour);
const SKINS = [0x9ccf5f, 0x82b86c, 0xa9c65b, 0x8cc48f].map(colour);
const NEUTRAL = colour(0xffffff), CHEEK = colour(0xe9ab80);
// A big crowd in one flat blue looks like a carpet, so there the shades vary.
const BLUES = [0x2f7bff, 0x1f5fd6, 0x4b92ff, 0x2a6cea, 0x66a5ff].map(colour);
const SHADE = Array.from({ length: 997 }, () => BLUES[Math.floor(Math.random() * BLUES.length)]);
const BLUE = colour(0x2f7bff), RED = colour(0xf0342b), GOLD = colour(0xffb400), ALARM = colour(0xff4a26);
const ORANGE = colour(0xff6b1a), GREY = colour(0x8b93a3), GOO = colour(0x8be03c), DUST = colour(0xcfd6e0);
const BOSS_LOOKS = [
  { cloth: colour(0x3d5a8f), skin: colour(0x86b95e) },
  { cloth: colour(0xb8432f), skin: colour(0xa3b04f) },
  { cloth: colour(0x2f6bb5), skin: colour(0x9fc7b9) },
  { cloth: colour(0x5a4a86), skin: colour(0x9fce6a) },
  { cloth: colour(0xf0b400), skin: colour(0x7fb394) },
];
const GIANT_LOOK = { cloth: colour(0x6a4c8f), skin: colour(0x93bf5a) };
const BRUTE_LOOK = { cloth: colour(0x3a3f55), skin: colour(0x8fc06a) };
const SCALE = { brute: 1.95, giant: 3.5, boss: [4.3, 4.6, 5.1] };
// Streak length, width and colour for each gun, in GUNS order.
const TRACER = [
  [1.2, 0.17, 1.0, 0.82, 0.34], [1.2, 0.15, 1.0, 0.74, 0.24], [1.9, 0.17, 1.0, 0.6, 0.18], [0.9, 0.19, 1.0, 0.66, 0.26],
  [1.7, 0.16, 1.0, 0.84, 0.36], null, null, [4.2, 0.2, 0.25, 0.9, 1.0],
];

export class Stage {
  constructor(canvas) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, stencil: true, powerPreference: 'high-performance' });
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(58, 0.5, 1, 420);
    const s = this.scene;

    this.squad = armed(new Crowd(s, soldier(), 420, outlines.soldier()), gunModels);
    this.army = null;              // the same, simpler, for a crowd that no level can reach
    this.pickups = GUNS.map(g => new Crowd(s, gunModels[g.id]().translate(-0.04, -0.58, 0.42), 8));
    const crowdSize = { walker: 460, runner: 200, tradie: 160, gasser: 90, spitter: 24, brute: 24 };
    const plain = outlines.shambler(), manShaped = ['walker', 'runner', 'tradie'];
    this.foes = FOES.map(({ id }) => new Crowd(s, foeModels[id === 'giant' ? 'brute' : id](), crowdSize[id] || 8, manShaped.includes(id) ? plain : undefined));
    this.bosses = [];
    this.gateWide = new Crowd(s, gateFrame(4), 24);
    this.gateSlim = new Crowd(s, gateFrame(2.6), 12);
    this.barrels = new Crowd(s, barrel(), 24);
    this.drums = new Crowd(s, drum(), 16);
    this.blades = new Crowd(s, blade(), 16);
    this.bitsCrowd = new Crowd(s, bit(), 320);
    this.rockets = new Crowd(s, rocketBody(), 90);
    this.crowds = [this.squad, ...this.pickups, ...this.foes, this.gateWide, this.gateSlim, this.barrels, this.drums, this.blades, this.bitsCrowd, this.rockets];

    this.decals = new Decals(s);
    this.panels = new Panels(s);
    this.smoke = new Puffs(s);
    this.flare = new Puffs(s, { glow: true, max: 700 });
    this.tracers = new Tracers(s);
    this.letters = new Lettering(s);
    this.quads = [this.decals, this.panels, this.smoke, this.flare, this.tracers, this.letters];

    this.bits = [];
    this.puffs = [];
    this.fallen = [];
    this.floats = [];
    this.rings = [];
    this.splats = [];
    this.born = new Float32Array(MAX_SQUAD);
    this.squadColour = BLUE;
    this.shake = 0;
    this.kick = 0;
    this.time = 0;
    this.countPulse = 0;
    this.settings = { shake: true };
    this.placeIndex = -1;
    this.lastCount = this.lastHeads = 0;
    this.view = { x: 0, lift: 0 };
    this.setPlace(0);
  }

  setPlace(index) {
    if (index === this.placeIndex) return;
    if (this.place) this.place.dispose();
    this.place = new Place(this.scene, index);
    this.placeIndex = index;
  }

  boss(chapter) {
    if (!this.bosses[chapter]) this.bosses[chapter] = new Crowd(this.scene, bossModel(chapter), 2);
    return this.bosses[chapter];
  }

  // Who is drawn for the squad, and how big. Only the sandbox ever has more than a full one.
  troops(sim) {
    if (sim.n <= MAX_SQUAD) return this.squad;
    if (!this.army) this.crowds.push(this.army = armed(new Crowd(this.scene, ranker(), sim.room, outlines.ranker()), rankerGuns));
    return this.army;
  }

  // Clears leftovers from the previous run.
  reset(sim) {
    for (const list of [this.bits, this.puffs, this.fallen, this.floats, this.rings, this.splats]) list.length = 0;
    if (this.born.length < sim.room) this.born = new Float32Array(sim.room);
    this.born.fill(-1);
    this.lastCount = sim.n;
    this.lastHeads = sim.heads;
    this.shake = 0;
    this.view.x = 0;
    this.view.lift = 0;
  }

  resize(width, height, ratio) {
    this.renderer.setPixelRatio(ratio);
    this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
    // Fit the full road across a phone; on wider screens hold a sensible distance.
    const pitch = 0.455, t = Math.tan((58 / 2) * (Math.PI / 180)), foot = 0.6;
    const d = Math.max(15.8, 4.75 / (t * this.camera.aspect));
    this.rig = {
      y: d * (Math.sin(pitch) + foot * t * Math.cos(pitch)),
      z: d * (Math.cos(pitch) - foot * t * Math.sin(pitch)),
      pitch, horizon: Math.tan(pitch) / t,
    };
    this.camera.updateProjectionMatrix();
  }

  // Slides the picture up so the squad's centre lands at `share` of the screen
  // height. The title screen uses it to keep the squad clear of its buttons.
  frameSquadAt(share) {
    const { width, height } = this.renderer.domElement;
    if (share === null) { this.camera.clearViewOffset(); return; }
    this.camera.clearViewOffset();
    this.camera.position.set(0, this.rig.y, this.rig.z);
    this.camera.rotation.set(-this.rig.pitch, 0, 0);
    this.camera.updateMatrixWorld();
    const natural = 0.5 - new THREE.Vector3(0, 0.6, 0).project(this.camera).y / 2;
    this.camera.setViewOffset(width, height, 0, Math.round(Math.max(0, natural - share) * height), width, height);
  }

  // Width of the world, in road units, across the screen at the squad's feet.
  roadUnitsAcross() {
    const t = Math.tan((this.camera.fov / 2) * (Math.PI / 180));
    const depth = this.rig.y * Math.sin(this.rig.pitch) + this.rig.z * Math.cos(this.rig.pitch);
    return 2 * depth * t * this.camera.aspect;
  }

  render(sim, dt, ahead) {
    this.time += dt;
    world.uTime.value = this.time;
    this.react(sim);
    this.animate(sim, dt);
    for (const c of this.crowds) c.begin();
    for (const c of this.bosses) if (c) c.begin();
    for (const q of this.quads) q.begin();

    this.drawSquad(sim, ahead, dt);
    this.drawFoes(sim, ahead);
    if (sim.boss) this.drawBoss(sim, ahead);
    this.drawRoadThings(sim, ahead);
    this.drawMarks(sim);
    this.drawShots(sim, ahead);
    this.drawLoose(sim);

    for (const c of this.crowds) c.end();
    for (const c of this.bosses) if (c) c.end();
    for (const q of this.quads) q.end();
    this.aimCamera(sim, dt);
    this.place.update(sim.dist + sim.speed * ahead, this.rig.horizon);
    this.renderer.render(this.scene, this.camera);
  }

  aimCamera(sim, dt) {
    const ease = 1 - Math.exp(-5 * dt);
    this.view.x += (sim.x * 0.2 - this.view.x) * ease;
    this.view.lift += ((sim.boss && sim.boss.state !== 'enter' ? 1 : 0) - this.view.lift) * (1 - Math.exp(-1.6 * dt));
    this.shake = Math.max(0, this.shake - dt * 2.4);
    const jolt = this.settings.shake ? this.shake * this.shake * 0.5 : 0;
    const t = this.time * 38;
    this.camera.position.set(this.view.x + Math.sin(t) * jolt, this.rig.y + Math.sin(t * 1.3) * jolt + this.view.lift * 0.4, this.rig.z + this.view.lift * 1.0);
    this.camera.rotation.set(-this.rig.pitch + this.view.lift * 0.012, 0, Math.sin(t * 0.9) * jolt * 0.02);
  }

  // --- Drawing the simulation ------------------------------------------------------

  drawSquad(sim, ahead, dt) {
    const running = Math.min(1, sim.speed / 4), stride = 0.25 + running * 0.75;
    const troops = this.troops(sim), scale = 1.06 * (sim.figure || 1);
    const gap = Math.min(0.006, 1.8 / (sim.n - this.lastCount));
    for (let i = this.lastCount; i < sim.n; i++) this.born[i] = this.time + (i - this.lastCount) * gap;
    if (sim.heads !== this.lastHeads) this.countPulse = 1;
    this.lastCount = sim.n;
    this.lastHeads = sim.heads;
    this.countPulse = Math.max(0, this.countPulse - dt * 5);
    for (const crowd of [this.squad, troops]) crowd.guns.forEach((skin, i) => { skin.off = i !== sim.gun; });
    for (let i = 0; i < sim.n; i++) {
      const age = Math.max(0, this.time - this.born[i]);
      const pop = this.born[i] < 0 ? 1 : age < 0.28 ? Math.min(1.15, age * 5.2) : 1;
      const phase = this.time * 11.5 + (i * 2.4) % 6.28;
      const cloth = sim.marks.length && inDanger(sim, i) ? ALARM : troops === this.squad ? this.squadColour : SHADE[i % SHADE.length];
      troops.put(sim.sx[i], 0, -sim.sz[i], 0, phase, stride * 0.75 * running, 0, 0, scale * pop, 1, age < 0.2 && this.born[i] >= 0 ? 0.8 : 0, 1, cloth, CHEEK);
    }
    if (sim.n > 0) {
      const size = 1.05 + this.countPulse * 0.32;
      const x = sim.middle, z = -sim.reach * 0.35;
      this.letters.write(brief(sim.heads), x, 2.15, z, size, 1, 1, 1);
      if (sim.n === sim.limit) this.letters.write('MAX', x, 1.2, z, 0.5, 1, 0.9, 0.3);
    }
  }

  drawFoes(sim, ahead) {
    for (let i = 0; i < sim.foes; i++) {
      const type = sim.ftype[i], kind = FOES[type];
      const z = sim.fz[i] - (sim.speed + sim.fpace[i]) * ahead;
      if (z > 72) continue;
      const seed = Math.floor(sim.fgait[i] * 97);
      const phase = sim.fgait[i] + this.time * (type === FOE.runner ? 15 : kind.r > 0.5 ? 4.2 : 7.5);
      const big = type === FOE.brute ? BRUTE_LOOK : type === FOE.giant ? GIANT_LOOK : null;
      const scale = big ? SCALE[kind.id] : 0.98 + (seed % 9) * 0.022;
      const heading = Math.max(-0.5, Math.min(0.5, sim.fvx[i] * 0.18));
      this.foes[type].put(sim.fx[i], 0, -z, heading, phase, type === FOE.runner ? 0.95 : 0.55, Math.sin(phase * 0.5) * 0.12, 0,
        scale, sim.farm[i] > 0 ? 1 : 0, sim.fhurt[i], 1, big ? big.cloth : CLOTHES[seed % CLOTHES.length], big ? big.skin : SKINS[seed % SKINS.length]);
      if (big) this.healthTag(sim.fx[i], scale * 1.28, -z, sim.fhp[i], type === FOE.giant ? 1.25 : 0.72);
    }
  }

  healthTag(x, y, z, hp, size) {
    this.letters.write(brief(hp), x, y, z, size, 1, 0.36, 0.3);
  }

  drawBoss(sim) {
    const b = sim.boss, look = BOSS_LOOKS[b.chapter], scale = SCALE.boss[b.rank];
    const walking = b.state === 'enter' || b.state === 'stalk';
    let arms = 0.35 + Math.sin(this.time * 3) * 0.06;
    if (b.state === 'tell') arms = 0.35 + 2.4 * Math.min(1, b.t / (b.tell * 0.6));
    if (b.state === 'rest') arms = 1.1 * (1 - b.t / 0.55);
    const heading = Math.atan2(sim.x - b.x, b.z + 6) * 0.8;
    this.boss(b.chapter).put(b.x, 0, -b.z, heading, this.time * (b.state === 'enter' ? 9 : 5), walking ? 0.5 : 0.08, arms, 0, scale, 1, b.hurt * 0.55, 1, look.cloth, look.skin);
    const pct = b.hp / b.max;
    this.letters.write(brief(b.hp), b.x, scale * 1.36 + 0.5, -b.z, 1.9, 1, 0.25 + pct * 0.2, 0.22);
  }

  drawRoadThings(sim, ahead) {
    const slide = sim.speed * ahead;
    for (const g of sim.gates) {
      const z = -(g.z - slide), kind = gateLook(g);
      if (-z > 74) continue;
      const fade = g.used ? Math.max(0, 1 + (g.z - 0.4) * 0.6) : 1;
      if (g.used && fade <= 0) continue;
      (g.w > 3 ? this.gateWide : this.gateSlim).put(g.x, g.used ? (fade - 1) * 3 : 0, z, 0, 0, 0, 0, 0, 1, 1, 0, 1, kind.colour, NEUTRAL);
      if (g.used) continue;
      const live = g.cost > 0 && g.val < g.max;
      const c = kind.colour, pulse = Math.max(0, g.pulse);
      this.panels.put(g.x, z, g.w, g.cost ? (g.val - g.min) / (g.max - g.min) : 0, pulse, g.cost ? 1 : 0, c.r, c.g, c.b, 1);
      // Fade the wording as the squad walks through so it never covers the head count.
      const clear = Math.max(0, Math.min(1, (-z - 0.7) / 1.6));
      if (clear <= 0) continue;
      const size = (kind.text.length > 3 ? 1.12 : 1.45) * (1 + pulse * 0.14) * (g.w > 3 ? 1 : 0.86);
      this.letters.write(kind.text, g.x, kind.label ? 1.6 : 1.42, z + 0.12, size, 1, 1, 1, clear);
      if (kind.label) this.letters.write(kind.label, g.x, 0.7, z + 0.12, 0.46, 1, 1, 1, clear);
      else if (g.cost && !live) this.letters.write('MAX', g.x, 0.56, z + 0.12, 0.42, 1, 0.9, 0.3, clear);
    }
    for (const b of sim.barrels) {
      const z = -(b.z - (sim.speed + b.v) * ahead);
      if (-z > 74) continue;
      const hurt = Math.max(0, b.hurt), wobble = hurt * 0.05 * Math.sin(this.time * 70);
      this.barrels.put(b.x + wobble, 0, z, 0, 0, 0, 0, 0, 1, 1, hurt * 0.5, 1 - hurt * 0.04, b.give ? ORANGE : GREY, NEUTRAL);
      this.letters.write(brief(b.hp), b.x, 0.74, z + 0.95, b.hp >= 1000 ? 0.62 : 0.78, 1, 1, 1);
      if (!b.give) continue;
      if (b.give.squad) this.drawPassengers(b, z);
      else {
        this.pickups[b.give.gun].put(b.x, 2.15 + Math.sin(this.time * 3) * 0.1, z, this.time * 1.6, 0, 0, 0, 0.12, 2.5, 1, 0, 1, NEUTRAL, NEUTRAL);
        this.decals.put(b.x, z, 1.7, 1.7, DECAL.glow, 0, 1, 0.8, 0.2, 0.55);
      }
    }
    for (const d of sim.drums) {
      const z = -(d.z - slide);
      if (-z < 74) this.drums.put(d.x, 0, z, 0.2, 0, 0, 0, 0, 1.12, 1, Math.max(0, d.hurt) * 0.7, 1, NEUTRAL, NEUTRAL);
    }
    for (const b of sim.blades) {
      const z = -(b.z - slide);
      if (-z > 74) continue;
      this.blades.put(b.x, 0, z, this.time * 16, 0, 0, 0, 0, 1.1, 1, 0, 1, NEUTRAL, NEUTRAL);
      this.decals.put(b.x0, z, b.amp + 0.55, 0.13, DECAL.groove, 0, 0.09, 0.1, 0.17, 0.85);
      this.decals.put(b.x, z, 1.05, 1.05, DECAL.glow, 0, 1, 0.1, 0.05, 0.55);
    }
  }

  // Rescued soldiers ride on the barrel until it breaks, one figure per few heads.
  drawPassengers(b, z) {
    const n = b.give.squad, shown = n < 4 ? n : n < 10 ? 3 : 4;
    for (let k = 0; k < shown; k++) {
      const a = (k / shown) * Math.PI * 2 + 0.6, r = shown === 1 ? 0 : 0.34;
      this.squad.put(b.x + Math.cos(a) * r, 1.42, z + Math.sin(a) * r * 0.8, Math.PI, this.time * 4 + k, 0.12, 0, 0, 1, 1, 0, 1, this.squadColour, CHEEK);
    }
    this.letters.write(`+${n}`, b.x, 3.0, z, 0.82, 0.45, 0.8, 1);
  }

  drawMarks(sim) {
    for (const m of sim.marks) {
      const p = m.t / m.T;
      const [r, g, b] = m.cause === 'goo' ? [0.55, 0.95, 0.15] : [1, 0.16, 0.1];
      if (m.shape === 'lane') { this.decals.put(m.x, -15, m.r, 19, DECAL.lane, p, r, g, b, 0.85); continue; }
      this.decals.put(m.x, -m.z, m.r, m.r, DECAL.zone, p, r, g, b, 0.95);
      const x = m.from + (m.x - m.from) * p, z = m.fromZ + (m.z - m.fromZ) * p;
      if (m.cause === 'goo') {
        const y = 1.1 + 4 * 5 * p * (1 - p);
        this.flare.put(x, y, -z, 1.1, 0.5, 1, 0.1, 0.9);
        this.bitsCrowd.put(x, y, -z, this.time * 9, 0, 0, 0, this.time * 7, 2.4, 1, 0, 1, GOO, NEUTRAL);
      } else {
        const y = 4 * (1 - p) + 4 * 9 * p * (1 - p);
        this.drums.put(x, y, -z, this.time * 5, 0, 0, 0, this.time * 6, 1.5, 1, 0, 1, NEUTRAL, NEUTRAL);
      }
    }
  }

  drawShots(sim, ahead) {
    for (let i = 0; i < sim.shots; i++) {
      const gun = sim.bgun[i], step = sim.bspd[i] * ahead;
      const x = sim.bx[i] + sim.bvx[i] * ahead, z = -(sim.bz[i] + step);
      if (gun === GUN.flamer) {
        const age = 1 - (sim.bend[i] - sim.bz[i]) / GUNS[gun].range;
        this.flare.put(x, 0.6 + age * 0.5, z, 0.42 + age * 1.5, 1, 0.62 - age * 0.45, 0.16 * (1 - age), 0.85 * (1 - age * 0.8));
      } else if (gun === GUN.rocket) {
        this.rockets.put(x, 0.82, z, 0, 0, 0, 0, 0, 1.2, 1, 0, 1, NEUTRAL, NEUTRAL);
        this.flare.put(x, 0.82, z + 0.45, 0.7, 1, 0.6, 0.15, 0.8);
      } else {
        const [len, width, r, g, b] = TRACER[gun];
        this.tracers.put(x, 0.62, z, sim.bvx[i] / sim.bspd[i], len, width, r, g, b, 1);
      }
    }
    // Muzzle flashes, on the front rank only.
    const flashes = Math.min(sim.n, 26);
    for (let k = 0; k < flashes; k++) {
      const i = Math.floor((k * sim.n) / flashes);
      const beat = (sim.clock + ((k * 0.618) % 1)) % 1;
      if (beat > 0.4 || sim.gun === GUN.flamer) continue;
      const cool = sim.gun === GUN.laser;
      this.flare.put(sim.sx[i] + 0.03, 0.66, -sim.sz[i] - 0.75, 0.5 * (1 - beat), cool ? 0.4 : 1, cool ? 0.95 : 0.75, cool ? 1 : 0.3, 0.8);
    }
  }

  // Bodies, debris, smoke and numbers that live only on screen.
  drawLoose() {
    for (const f of this.fallen) {
      const out = Math.min(1, f.t * 3.2), sink = Math.max(0, f.t - 0.55) * 1.6;
      f.crowd.put(f.x, f.y - sink, f.z, f.heading, f.phase, 0.7 * (1 - out), f.arms * out, f.lean * out, f.scale, 0, Math.max(0, 0.7 - f.t * 5), 1, f.cloth, f.skin);
    }
    for (const b of this.bits) this.bitsCrowd.put(b.x, b.y, b.z, b.turn, 0, 0, 0, b.turn * 1.7, b.size * Math.min(1, b.life * 4), 1, 0, 1, b.colour, NEUTRAL);
    for (const p of this.puffs) {
      const k = p.t / p.life, size = p.size * (0.5 + k * p.grow);
      (p.glow ? this.flare : this.smoke).put(p.x, p.y, p.z, size, p.c.r, p.c.g, p.c.b, p.a * (1 - k));
    }
    for (const r of this.rings) this.decals.put(r.x, r.z, r.size, r.size, DECAL.ring, r.t / r.life, r.c.r, r.c.g, r.c.b, 1);
    for (const s of this.splats) this.decals.put(s.x, s.z, s.size, s.size * 0.9, DECAL.splat, Math.max(0, s.t / s.life - 0.6) * 2.5, s.c.r, s.c.g, s.c.b, 0.62);
    for (const f of this.floats) {
      const k = f.t / f.life, pop = k < 0.12 ? 0.4 + k * 6.2 : 1.14 - Math.min(0.14, (k - 0.12) * 1.2);
      this.letters.write(f.text, f.x, f.y + k * f.rise, f.z, f.size * pop, f.c.r, f.c.g, f.c.b, k > 0.7 ? (1 - k) / 0.3 : 1);
    }
  }

  // --- Reactions to what just happened ---------------------------------------------

  react(sim) {
    for (const e of sim.feed) {
      const x = e.x, z = -e.z;
      switch (e.type) {
        case 'kill': this.onKill(x, z, e.a, e.b); break;
        case 'fall': this.onFall(sim, x, z); break;
        case 'smash':
          this.burst(x, 0.8, z, 14, e.a ? ORANGE : GREY, 5.5, 1.3);
          this.burst(x, 0.8, z, 6, NEUTRAL, 5, 1.1);
          this.puff(x, 0.8, z, 1.9, DUST, 0.55, 0.45);
          this.ring(x, z, 2.2, GOLD, 0.35);
          this.shake = Math.max(this.shake, 0.35);
          break;
        case 'join': this.float(`+${brief(e.a)}`, x, 2.2, z, 1.25, BLUE_TEXT, 0.9, 1.7); break;
        case 'gun':
          this.float(GUNS[e.a].name.toUpperCase(), sim.x, 3.3, -1, 0.72, GOLD_TEXT, 1.5, 1.2);
          this.ring(sim.x, 0, 4, GOLD, 0.55);
          break;
        case 'gate': this.onGate(sim, e); break;
        case 'boom': this.onBoom(x, z, e.a, e.b); break;
        case 'strike': this.onStrike(sim, e); break;
        case 'helmet': this.burst(x, 1, z, 2, GOLD, 3.5, 1); break;
        case 'boss': case 'roar': this.shake = Math.max(this.shake, 0.6); break;
        case 'bossdown': this.onBossDown(x, z, e.a, e.b); break;
      }
    }
  }

  onKill(x, z, type, gait) {
    const seed = Math.floor(gait * 97), big = type === FOE.brute ? BRUTE_LOOK : type === FOE.giant ? GIANT_LOOK : null;
    const skin = big ? big.skin : SKINS[seed % SKINS.length];
    if (this.fallen.length < 130) {
      this.fallen.push({
        crowd: this.foes[type], x, y: 0, z, vx: (Math.random() - 0.5) * 2.2, vy: big ? 1 : 2 + Math.random() * 2, vz: -(2.5 + Math.random() * 3),
        heading: (Math.random() - 0.5) * 0.8, phase: gait, lean: -1.5, arms: 1.6, scale: big ? SCALE[FOES[type].id] : 1, t: 0,
        cloth: big ? big.cloth : CLOTHES[seed % CLOTHES.length], skin,
      });
    }
    this.burst(x, big ? 1.6 : 0.7, z, big ? 14 : 2, skin, big ? 6 : 3.4, big ? 1.6 : 0.75);
    if (big || Math.random() < 0.35) this.splat(x, z, big ? 1.6 : 0.55 + Math.random() * 0.35, GOO);
    if (big) { this.shake = Math.max(this.shake, 0.55); this.puff(x, 1, z, 3, DUST, 0.5, 0.5); }
  }

  onFall(sim, x, z) {
    if (this.fallen.length < 170) {
      this.fallen.push({
        crowd: this.squad, x, y: 0, z, vx: (Math.random() - 0.5) * 3.4, vy: 3 + Math.random() * 2, vz: 2.5 + Math.random() * 2.5,
        heading: (Math.random() - 0.5) * 1.6, phase: Math.random() * 6, lean: 1.5, arms: 0, scale: 1.06 * (sim.figure || 1), t: 0, cloth: this.squadColour, skin: CHEEK,
      });
    }
    this.puff(x, 0.6, z, 0.8, NEUTRAL, 0.5, 0.3);
    this.shake = Math.max(this.shake, 0.2);
  }

  onGate(sim, e) {
    const gain = e.a, op = e.b;
    const good = op === 'rate' || op === 'dmg' || gain >= 0;
    const text = op === 'rate' ? 'FASTER FIRE' : op === 'dmg' ? 'MORE DAMAGE' : `${gain >= 0 ? '+' : '-'}${brief(Math.abs(gain))}`;
    this.float(text, sim.x, 3.1, -0.6, text.length > 5 ? 0.8 : 1.7, op === 'rate' || op === 'dmg' ? GOLD_TEXT : good ? BLUE_TEXT : RED_TEXT, 1.0, 1.6);
    this.ring(sim.x, 0, good ? 3.6 : 3, good ? BLUE : RED, 0.45);
    if (!good) this.shake = Math.max(this.shake, 0.6);
  }

  onBoom(x, z, r, look) {
    const small = look === 'rocket';
    this.puff(x, 0.7, z, r * (small ? 1.5 : 2.4), FIRE, 0.95, 0.26, true);
    this.puff(x, 0.9, z, r * (small ? 1.0 : 1.7), YOLK, 0.95, 0.18, true);
    for (let k = 0; k < (small ? 1 : 5); k++) this.puff(x + (Math.random() - 0.5) * r, 0.8 + Math.random(), z + (Math.random() - 0.5) * r, r * 0.9, SOOT, 0.5, 0.6 + Math.random() * 0.4);
    this.ring(x, z, r * 1.25, YOLK, small ? 0.22 : 0.4);
    if (!small) { this.burst(x, 0.6, z, 10, ORANGE, 8, 1.2); this.splat(x, z, r * 0.8, SOOT); }
    this.shake = Math.max(this.shake, small ? 0.18 : 0.7);
  }

  onStrike(sim, e) {
    const m = e.b, goo = m.cause === 'goo';
    if (m.shape === 'lane') {
      for (let k = 0; k < 9; k++) { this.puff(m.x + (Math.random() - 0.5) * 2, 0.6, -k * 3.4, 2.6, DUST, 0.7, 0.5); this.burst(m.x, 0.3, -k * 3.4, 3, GREY, 5, 1.2); }
      this.shake = 1;
      return;
    }
    const c = goo ? GOO : GREY;
    this.ring(m.x, -m.z, m.r * 1.35, goo ? GOO : YOLK, 0.4);
    this.burst(m.x, 0.4, -m.z, goo ? 9 : 16, c, goo ? 4 : 7, 1.2);
    this.puff(m.x, 0.6, -m.z, m.r * 1.7, goo ? GOO : DUST, 0.7, 0.45);
    this.splat(m.x, -m.z, m.r * 0.95, goo ? GOO : SOOT);
    this.shake = Math.max(this.shake, goo ? 0.35 : 0.9);
  }

  onBossDown(x, z, rank, chapter) {
    const look = BOSS_LOOKS[chapter];
    this.fallen.push({
      crowd: this.boss(chapter), x, y: 0, z, vx: 0, vy: 0, vz: -1.2, heading: 0, phase: 0, lean: -1.45, arms: 1.4,
      scale: SCALE.boss[rank], t: -0.4, slow: true, cloth: look.cloth, skin: look.skin,
    });
    for (let k = 0; k < 26; k++) {
      this.puff(x + (Math.random() - 0.5) * 4, Math.random() * 4, z + (Math.random() - 0.5) * 3, 2.6, k % 3 ? DUST : YOLK, 0.75, 0.6 + Math.random() * 0.7, k % 3 === 0);
    }
    this.burst(x, 2.4, z, 46, GOO, 9, 2);
    this.burst(x, 2.4, z, 22, GOLD, 10, 1.6);
    this.ring(x, z, 9, GOLD, 0.9);
    this.shake = 1.25;
  }

  // --- Loose effects -----------------------------------------------------------------

  burst(x, y, z, n, c, speed, size) {
    for (let k = 0; k < n && this.bits.length < 300; k++) {
      const a = Math.random() * 6.283, s = speed * (0.35 + Math.random() * 0.65);
      this.bits.push({ x, y, z, vx: Math.cos(a) * s * 0.7, vy: s * (0.5 + Math.random() * 0.6), vz: Math.sin(a) * s * 0.7, turn: a, spin: 6 + Math.random() * 10, size: size * (0.6 + Math.random() * 0.7), life: 0.55 + Math.random() * 0.4, colour: c });
    }
  }
  puff(x, y, z, size, c, a, life, isGlow = false) {
    if (this.puffs.length < 380) this.puffs.push({ x, y, z, size, c, a, life, t: 0, grow: isGlow ? 0.7 : 1.1, glow: isGlow });
  }
  ring(x, z, size, c, life) { if (this.rings.length < 40) this.rings.push({ x, z, size, c, life, t: 0 }); }
  splat(x, z, size, c) {
    if (this.splats.length > 70) this.splats.shift();
    this.splats.push({ x, z, size, c, t: 0, life: 6 });
  }
  // Long words are pulled towards the middle so they never run off a narrow screen.
  float(text, x, y, z, size, c, life, rise) {
    const room = Math.max(0, 4.3 - text.length * size * 0.36);
    if (this.floats.length > 14) this.floats.shift();
    this.floats.push({ text, x: Math.max(-room, Math.min(room, x)), y, z, size, c, life, rise, t: 0 });
  }

  animate(sim, dt) {
    const slide = sim.speed * dt;
    step(this.bits, b => {
      b.life -= dt;
      b.vy -= 17 * dt;
      b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt + slide;
      b.turn += b.spin * dt;
      if (b.y < 0.06) { b.y = 0.06; b.vy *= -0.35; b.vx *= 0.6; b.vz *= 0.6; b.spin *= 0.5; }
      return b.life > 0;
    });
    step(this.puffs, p => { p.t += dt; p.z += slide; p.y += dt * 0.7; return p.t < p.life; });
    step(this.fallen, f => {
      f.t += dt * (f.slow ? 0.55 : 1);
      f.vy -= 14 * dt;
      f.x += f.vx * dt; f.z += f.vz * dt + slide;
      f.y = Math.max(0, f.y + f.vy * dt);
      if (f.y === 0) { f.vx *= 0.9; f.vz *= 0.9; }
      return f.t < (f.slow ? 2 : 1);
    });
    step(this.rings, r => { r.t += dt; r.z += slide; return r.t < r.life; });
    step(this.splats, s => { s.t += dt; s.z += slide; return s.t < s.life && s.z < 14; });
    step(this.floats, f => { f.t += dt; return f.t < f.life; });
  }
}

const BLUE_TEXT = colour(0x9fdcff), RED_TEXT = colour(0xff6a5e), GOLD_TEXT = colour(0xffd84a);
const FIRE = colour(0xff7a1e), YOLK = colour(0xffd65a), SOOT = colour(0x3c3a48);

// Gives a crowd all eight guns to carry, one of which shows at a time.
function armed(crowd, models) {
  crowd.guns = GUNS.map(g => crowd.dress(models[g.id](), null));
  return crowd;
}

function step(list, alive) {
  let keep = 0;
  for (let i = 0; i < list.length; i++) if (alive(list[i])) list[keep++] = list[i];
  list.length = keep;
}

function gateLook(g) {
  switch (g.op) {
    case 'mul': return { text: `×${g.val}`, colour: BLUE };
    case 'div': return { text: `÷${g.val}`, colour: RED };
    case 'rate': return { text: `+${g.val}%`, label: 'FIRE RATE', colour: GOLD };
    case 'dmg': return { text: `+${g.val}%`, label: 'DAMAGE', colour: GOLD };
    default: return { text: g.val > 0 ? `+${g.val}` : g.val < 0 ? `-${-g.val}` : '0', colour: g.val < 0 ? RED : BLUE };
  }
}

// A big squad hides the red shape it is standing on, so whoever is inside one turns red.
function inDanger(sim, i) {
  for (const m of sim.marks) {
    const dx = sim.sx[i] - m.x, dz = sim.sz[i] - m.z;
    if (m.shape === 'lane' ? Math.abs(dx) < m.r : dx * dx + dz * dz < m.r * m.r) return true;
  }
  return false;
}
