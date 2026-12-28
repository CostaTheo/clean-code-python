// All sound is synthesised here, so there is nothing to download.

import { GUN, GUNS } from './sim/rules.js';

const SHOTS = {                                // [filter Hz, length s, loudness, minimum gap s]
  pistol: [2100, 0.07, 0.13, 0.09], smg: [2700, 0.05, 0.1, 0.07], rifle: [1700, 0.08, 0.13, 0.085],
  shotgun: [900, 0.16, 0.2, 0.16], minigun: [2300, 0.045, 0.1, 0.055], flamer: [600, 0.2, 0.09, 0.12],
  rocket: [420, 0.3, 0.2, 0.2], laser: [0, 0.1, 0.07, 0.09],
};
const SCALE = [0, 3, 5, 7, 10];                // minor pentatonic
const CHORDS = [0, 0, -4, -2];
const BASS = [0, null, 0, null, 0, null, null, 0, 0, null, 0, null, 3, null, 5, null];

export class Audio {
  constructor(settings) {
    this.settings = settings;
    this.ctx = null;
    this.lastShot = 0;
    this.lastBeat = 0;
    this.gates = {};
    this.step = 0;
    this.heat = 0;                             // 0 calm, 1 horde, 2 boss
    this.playing = false;
  }

  // Browsers only allow sound after a tap, so this runs from the first one.
  wake() {
    if (this.ctx) { if (this.ctx.state !== 'running') this.ctx.resume(); return; }
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    const ctx = this.ctx = new Ctx();
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -14;
    limiter.ratio.value = 8;
    limiter.connect(ctx.destination);
    this.sfx = ctx.createGain();
    this.sfx.connect(limiter);
    this.band = ctx.createGain();
    this.band.connect(limiter);
    const n = ctx.sampleRate;
    this.noise = ctx.createBuffer(1, n, n);
    const d = this.noise.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    this.apply();
  }

  apply() {
    if (!this.ctx) return;
    this.sfx.gain.value = this.settings.sound ? 0.9 : 0;
    this.band.gain.value = this.settings.music ? 0.34 : 0;
  }

  sleep() { this.ctx?.suspend?.(); }

  // --- Voices ---

  hiss({ at = 0, len = 0.1, hz = 1200, to = hz, q = 0.8, gain = 0.2, type = 'bandpass', out = this.sfx }) {
    const { ctx } = this, t = ctx.currentTime + at;
    const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    src.buffer = this.noise;
    f.type = type; f.Q.value = q;
    f.frequency.setValueAtTime(hz, t);
    f.frequency.exponentialRampToValueAtTime(Math.max(30, to), t + len);
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.0008, t + len);
    src.connect(f).connect(g).connect(out);
    src.start(t, Math.random() * 0.8, len + 0.02);
  }

  tone({ at = 0, len = 0.15, hz = 440, to = hz, gain = 0.15, type = 'triangle', out = this.sfx, soft = 0.004 }) {
    const { ctx } = this, t = ctx.currentTime + at;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(hz, t);
    o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + len);
    g.gain.setValueAtTime(0.0008, t);
    g.gain.exponentialRampToValueAtTime(gain, t + soft);
    g.gain.exponentialRampToValueAtTime(0.0008, t + len);
    o.connect(g).connect(out);
    o.start(t);
    o.stop(t + len + 0.02);
  }

  // Lets a sound through at most once per `gap` seconds.
  allow(key, gap) {
    const now = this.ctx.currentTime;
    if (now - (this.gates[key] || -9) < gap) return false;
    this.gates[key] = now;
    return true;
  }

  // --- Game events ---

  react(sim) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    this.gunfire(sim);
    for (const e of sim.feed) {
      switch (e.type) {
        case 'kill': if (this.allow('kill', 0.05)) this.hiss({ len: 0.09, hz: 520 + Math.random() * 300, to: 160, gain: 0.16, q: 1.4 }); break;
        case 'fall': if (this.allow('fall', 0.06)) this.tone({ len: 0.16, hz: 420, to: 130, gain: 0.13, type: 'sawtooth' }); break;
        case 'ping': if (this.allow('ping', 0.07)) this.tone({ len: 0.05, hz: 1500 - 700 * e.a, gain: 0.05, type: 'square' }); break;
        case 'clank': if (this.allow('clank', 0.06)) this.tone({ len: 0.06, hz: 2100, to: 1700, gain: 0.06, type: 'square' }); break;
        case 'charge': if (this.allow('charge', 0.045)) this.tone({ len: 0.07, hz: 420 + 620 * e.b, gain: 0.1 }); break;
        case 'smash':
          this.hiss({ len: 0.28, hz: 2600, to: 300, gain: 0.4, q: 0.5 });
          this.tone({ len: 0.2, hz: 170, to: 50, gain: 0.35, type: 'sine' });
          break;
        case 'join': [0, 4, 7].forEach((s, i) => this.tone({ at: 0.04 + i * 0.05, len: 0.14, hz: note(s, 660), gain: 0.13 })); break;
        case 'gun':
          this.hiss({ at: 0.02, len: 0.07, hz: 3200, gain: 0.25 }); this.hiss({ at: 0.13, len: 0.09, hz: 1900, gain: 0.3 });
          [0, 7, 12].forEach((s, i) => this.tone({ at: 0.16 + i * 0.06, len: 0.2, hz: note(s, 392), gain: 0.13, type: 'sawtooth' }));
          break;
        case 'gate':
          if (e.a >= 0) [0, 4, 7, 12].forEach((s, i) => this.tone({ at: i * 0.045, len: 0.2, hz: note(s, 523), gain: 0.15 }));
          else { this.tone({ len: 0.35, hz: 240, to: 90, gain: 0.25, type: 'sawtooth' }); this.tone({ at: 0.05, len: 0.35, hz: 226, to: 84, gain: 0.2, type: 'square' }); }
          break;
        case 'boom':
          if (!this.allow(e.b === 'rocket' ? 'rocket' : 'boom', e.b === 'rocket' ? 0.08 : 0.05)) break;
          this.hiss({ len: e.b === 'rocket' ? 0.25 : 0.6, hz: 900, to: 60, gain: e.b === 'rocket' ? 0.25 : 0.6, q: 0.4, type: 'lowpass' });
          this.tone({ len: 0.35, hz: 130, to: 32, gain: e.b === 'rocket' ? 0.25 : 0.55, type: 'sine' });
          break;
        case 'spit': this.hiss({ len: 0.22, hz: 500, to: 1500, gain: 0.16, q: 3 }); break;
        case 'tell': this.tone({ len: 0.5, hz: 150, to: 300, gain: 0.2, type: 'sawtooth', soft: 0.1 }); this.beep(e.a); break;
        case 'strike':
          this.tone({ len: 0.4, hz: 110, to: 30, gain: e.b.cause === 'goo' ? 0.25 : 0.7, type: 'sine' });
          this.hiss({ len: 0.3, hz: e.b.cause === 'goo' ? 900 : 500, to: 80, gain: 0.35, q: 0.5, type: 'lowpass' });
          break;
        case 'roar': case 'boss': this.roar(); break;
        case 'bossdown':
          this.roar(0.6);
          for (let i = 0; i < 5; i++) this.hiss({ at: 0.15 + i * 0.14, len: 0.5, hz: 700, to: 50, gain: 0.45, q: 0.4, type: 'lowpass' });
          break;
      }
    }
  }

  gunfire(sim) {
    if (sim.status !== 'running') return;
    const id = GUNS[sim.gun].id, [hz, len, loud, gap] = SHOTS[id];
    const now = this.ctx.currentTime;
    if (now - this.lastShot < gap / Math.min(1.4, sim.rateMul)) return;
    this.lastShot = now;
    const gain = loud * (0.45 + Math.min(1, sim.n / 60) * 0.55);
    if (sim.gun === GUN.laser) this.tone({ len, hz: 1500 + Math.random() * 120, to: 420, gain, type: 'sawtooth' });
    else this.hiss({ len, hz: hz * (0.9 + Math.random() * 0.2), to: hz * 0.35, gain, q: 0.6 });
    if (len > 0.1 && sim.gun !== GUN.laser) this.tone({ len: 0.08, hz: 160, to: 70, gain: gain * 0.7, type: 'sine' });
  }

  beep(seconds) {
    for (let k = 0; k < 3; k++) this.tone({ at: (seconds * k) / 3, len: 0.08, hz: 880 + k * 110, gain: 0.11, type: 'square' });
  }
  roar(pitch = 1) {
    this.tone({ len: 0.9, hz: 95 * pitch, to: 48 * pitch, gain: 0.4, type: 'sawtooth', soft: 0.08 });
    this.tone({ len: 0.9, hz: 71 * pitch, to: 40 * pitch, gain: 0.35, type: 'square', soft: 0.1 });
    this.hiss({ len: 0.8, hz: 420, to: 120, gain: 0.3, q: 1.5 });
  }

  tap() { if (this.ctx) this.tone({ len: 0.06, hz: 520, to: 700, gain: 0.1 }); }
  nope() { if (this.ctx) this.tone({ len: 0.14, hz: 190, to: 140, gain: 0.14, type: 'square' }); }
  won(stars) {
    if (!this.ctx) return;
    [0, 4, 7, 12, 16].forEach((s, i) => this.tone({ at: i * 0.09, len: 0.32, hz: note(s, 523), gain: 0.18 }));
    for (let k = 0; k < stars; k++) this.star(0.7 + k * 0.32, k);
  }
  star(at, k) { this.tone({ at, len: 0.4, hz: note([0, 4, 7][k], 1046), gain: 0.2 }); this.hiss({ at, len: 0.12, hz: 5200, gain: 0.12 }); }
  lost() { if (this.ctx) [7, 3, 0, -5].forEach((s, i) => this.tone({ at: i * 0.15, len: 0.34, hz: note(s, 294), gain: 0.18, type: 'sawtooth' })); }

  // --- Music: a short sequencer, scheduled slightly ahead of time ---

  music(on, heat = 0) {
    this.playing = on;
    this.heat = heat;
  }

  tick() {
    const { ctx } = this;
    if (!ctx || ctx.state !== 'running' || !this.playing || !this.settings.music) { this.nextStep = 0; return; }
    const beat = 60 / (this.heat === 2 ? 138 : 124) / 4;
    if (!this.nextStep || this.nextStep < ctx.currentTime - 0.2) this.nextStep = ctx.currentTime + 0.05;
    while (this.nextStep < ctx.currentTime + 0.14) {
      this.playStep(this.step++, this.nextStep - ctx.currentTime);
      this.nextStep += beat;
    }
  }

  playStep(i, at) {
    const s = i % 16, bar = Math.floor(i / 16), root = 55 * 2 ** (CHORDS[bar % 4] / 12);
    const out = this.band;
    if (s % 4 === 0) this.tone({ at, len: 0.16, hz: 150, to: 42, gain: 0.9, type: 'sine', out });
    if (s === 4 || s === 12) this.hiss({ at, len: 0.13, hz: 1900, to: 900, gain: 0.45, q: 0.5, out });
    if (s % 2 === 0) this.hiss({ at, len: 0.035, hz: 8200, gain: s % 4 === 2 ? 0.26 : 0.12, q: 1, type: 'highpass', out });
    if (BASS[s] !== null) this.tone({ at, len: 0.17, hz: root * 2 ** (BASS[s] / 12), gain: 0.5, type: 'sawtooth', out });
    if (this.heat >= 1 && [0, 3, 6, 10, 13].includes(s)) {
      const step = SCALE[(s + bar * 2) % SCALE.length];
      this.tone({ at, len: 0.16, hz: root * 8 * 2 ** (step / 12), gain: 0.15, type: 'square', out });
    }
    if (this.heat === 2 && s % 2 === 1) this.tone({ at, len: 0.08, hz: root * 4 * 2 ** (SCALE[(s * 3 + bar) % 5] / 12), gain: 0.16, type: 'sawtooth', out });
  }
}

const note = (semitones, base) => base * 2 ** (semitones / 12);
