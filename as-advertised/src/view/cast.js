// Everyone in the game, modelled from primitives. Soldiers face away from the
// camera (-z), foes face it (+z). One unit is roughly one soldier tall.

import { Model, PART, TINT } from './kit.js';

const legL = { part: PART.legL, pivot: 0.4 }, legR = { part: PART.legR, pivot: 0.4 };
const cloth = { tint: TINT.cloth }, skin = { tint: TINT.skin }, glow = { tint: TINT.glow };
const INK = 0x171b2b, SIGN = 0xffc20e, STEEL = 0x8d98a8, WHITE = 0xffffff;

export function soldier() {
  const m = new Model();
  for (const [side, leg] of [[-1, legL], [1, legR]]) {
    m.box(0.13, 0.1, 0.21, INK, { at: [side * 0.09, 0.05, -0.02], ...leg });
    m.box(0.125, 0.3, 0.15, 0x8a8a96, { at: [side * 0.09, 0.25, 0], ...leg, ...cloth });
  }
  m.box(0.34, 0.32, 0.23, 0xe6e6ee, { at: [0, 0.55, 0], ...cloth });
  m.box(0.36, 0.05, 0.25, INK, { at: [0, 0.41, 0] });
  m.box(0.25, 0.24, 0.13, 0x9a9aa8, { at: [0, 0.59, 0.17], ...cloth });
  m.box(0.27, 0.055, 0.12, SIGN, { at: [0, 0.52, 0.185] });
  m.pill(0.06, 0.17, 0xd0d0da, { at: [-0.19, 0.6, -0.09], turn: [1.15, 0, -0.35], ...cloth });
  m.pill(0.06, 0.17, 0xd0d0da, { at: [0.2, 0.6, -0.08], turn: [1.0, 0, 0.3], ...cloth });
  m.ball(0.055, 0xe9ab80, { at: [-0.09, 0.55, -0.24] }, 5, 4);
  m.ball(0.055, 0xe9ab80, { at: [0.13, 0.53, -0.18] }, 5, 4);
  m.ball(0.13, 0xe9ab80, { at: [0, 0.83, -0.02] }, 7, 5);
  m.dome(0.175, WHITE, { at: [0, 0.845, 0], ...cloth }, 9);
  m.tube(0.182, 0.186, 0.045, SIGN, { at: [0, 0.845, 0] }, 9);
  return m.build();
}

// Guns sit in the soldier's hands and share the soldier's pose. `barrelTop`
// versions are the same models, drawn large on top of a barrel.
export const gunModels = {
  pistol() {
    const m = new Model();
    m.box(0.05, 0.07, 0.24, INK, { at: [0.03, 0.59, -0.33] });
    m.box(0.045, 0.12, 0.06, 0x3a4152, { at: [0.03, 0.52, -0.24] });
    return m.build();
  },
  smg() {
    const m = new Model();
    m.box(0.07, 0.09, 0.34, 0x2b3246, { at: [0.03, 0.59, -0.34] });
    m.tube(0.02, 0.02, 0.16, STEEL, { at: [0.03, 0.6, -0.57], turn: [1.57, 0, 0] }, 5);
    m.box(0.045, 0.19, 0.06, INK, { at: [0.03, 0.47, -0.36] });
    return m.build();
  },
  rifle() {
    const m = new Model();
    m.box(0.07, 0.1, 0.42, 0x2b3246, { at: [0.03, 0.59, -0.36] });
    m.box(0.075, 0.08, 0.2, 0xb5713a, { at: [0.03, 0.57, -0.5] });
    m.tube(0.022, 0.022, 0.3, STEEL, { at: [0.03, 0.61, -0.72], turn: [1.57, 0, 0] }, 5);
    m.box(0.05, 0.2, 0.08, 0xb5713a, { at: [0.03, 0.47, -0.38], turn: [0.35, 0, 0] });
    m.box(0.06, 0.1, 0.16, 0xb5713a, { at: [0.05, 0.57, -0.1] });
    return m.build();
  },
  shotgun() {
    const m = new Model();
    m.tube(0.034, 0.034, 0.56, 0x4b5468, { at: [0.0, 0.61, -0.52], turn: [1.57, 0, 0] }, 6);
    m.tube(0.034, 0.034, 0.56, 0x4b5468, { at: [0.07, 0.61, -0.52], turn: [1.57, 0, 0] }, 6);
    m.box(0.13, 0.08, 0.2, 0x9b4f24, { at: [0.035, 0.56, -0.48] });
    m.box(0.09, 0.13, 0.22, 0x9b4f24, { at: [0.05, 0.56, -0.14] });
    return m.build();
  },
  minigun() {
    const m = new Model();
    m.box(0.2, 0.2, 0.24, 0x3b4560, { at: [0.05, 0.54, -0.26] });
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      m.tube(0.022, 0.022, 0.5, STEEL, { at: [0.05 + Math.cos(a) * 0.065, 0.54 + Math.sin(a) * 0.065, -0.6], turn: [1.57, 0, 0] }, 4);
    }
    m.tube(0.095, 0.095, 0.05, INK, { at: [0.05, 0.54, -0.78], turn: [1.57, 0, 0] }, 8);
    m.tube(0.095, 0.095, 0.05, SIGN, { at: [0.05, 0.54, -0.46], turn: [1.57, 0, 0] }, 8);
    return m.build();
  },
  flamer() {
    const m = new Model();
    m.tube(0.055, 0.055, 0.42, 0xd8432b, { at: [0.04, 0.58, -0.4], turn: [1.57, 0, 0] }, 7);
    m.tube(0.085, 0.05, 0.12, INK, { at: [0.04, 0.58, -0.66], turn: [-1.57, 0, 0] }, 7);
    m.ball(0.035, 0xffd23e, { at: [0.04, 0.62, -0.72], ...glow }, 5, 4);
    m.tube(0.09, 0.09, 0.34, 0xd8432b, { at: [-0.09, 0.62, 0.27] }, 7);
    m.tube(0.09, 0.09, 0.34, 0xf06a3c, { at: [0.09, 0.62, 0.27] }, 7);
    return m.build();
  },
  rocket() {
    const m = new Model();
    m.tube(0.09, 0.09, 0.9, 0x4f6b46, { at: [0.17, 0.79, -0.18], turn: [1.57, 0, 0] }, 8);
    m.tube(0.12, 0.09, 0.12, 0x2f4330, { at: [0.17, 0.79, 0.3], turn: [1.57, 0, 0] }, 8);
    m.cone(0.085, 0.2, 0xe23b2e, { at: [0.17, 0.79, -0.72], turn: [-1.57, 0, 0] }, 8);
    m.box(0.05, 0.14, 0.06, INK, { at: [0.15, 0.67, -0.24] });
    return m.build();
  },
  laser() {
    const m = new Model();
    m.box(0.11, 0.13, 0.36, 0xf4f7fb, { at: [0.04, 0.59, -0.32] });
    m.box(0.035, 0.04, 0.44, 0x35f0ff, { at: [0.04, 0.665, -0.36], ...glow });
    m.tube(0.035, 0.05, 0.3, 0x3b4560, { at: [0.04, 0.59, -0.62], turn: [-1.57, 0, 0] }, 7);
    m.ball(0.045, 0x9bfbff, { at: [0.04, 0.59, -0.78], ...glow }, 6, 5);
    m.box(0.06, 0.16, 0.08, 0x3b4560, { at: [0.04, 0.47, -0.24] });
    return m.build();
  },
};

// The same soldier and guns in a fifth of the detail, for a sandbox army. With more than
// a thousand on the road, caps, packs and a bit of gun are all there is to see of them.
export function ranker() {
  const m = new Model();
  for (const [side, leg] of [[-1, legL], [1, legR]]) m.box(0.13, 0.4, 0.17, 0x7c7c88, { at: [side * 0.09, 0.2, 0], ...leg, ...cloth });
  m.box(0.4, 0.34, 0.24, 0xdedee6, { at: [0, 0.56, -0.01], ...cloth });
  m.box(0.25, 0.24, 0.13, 0x9a9aa8, { at: [0, 0.59, 0.17], ...cloth });
  m.box(0.27, 0.055, 0.12, SIGN, { at: [0, 0.52, 0.185] });
  m.dome(0.175, WHITE, { at: [0, 0.845, 0], ...cloth }, 6);
  m.tube(0.184, 0.188, 0.05, SIGN, { at: [0, 0.84, 0] }, 6);
  return m.build();
}

export const rankerGuns = {
  pistol: () => plainGun([0.05, 0.08, 0.24, INK, 0.03, 0.59, -0.33]),
  smg: () => plainGun([0.07, 0.1, 0.42, 0x2b3246, 0.03, 0.59, -0.38]),
  rifle: () => plainGun([0.07, 0.1, 0.62, 0x2b3246, 0.03, 0.59, -0.46], [0.08, 0.09, 0.2, 0xb5713a, 0.03, 0.57, -0.5]),
  shotgun: () => plainGun([0.13, 0.08, 0.6, 0x4b5468, 0.035, 0.6, -0.48], [0.14, 0.09, 0.2, 0x9b4f24, 0.035, 0.56, -0.48]),
  minigun: () => plainGun([0.18, 0.18, 0.7, STEEL, 0.05, 0.54, -0.44], [0.2, 0.2, 0.08, SIGN, 0.05, 0.54, -0.46]),
  flamer: () => plainGun([0.1, 0.1, 0.5, 0xd8432b, 0.04, 0.58, -0.42], [0.32, 0.34, 0.16, 0xe5522f, 0, 0.62, 0.28]),
  rocket: () => plainGun([0.16, 0.16, 0.95, 0x4f6b46, 0.17, 0.79, -0.18], [0.13, 0.13, 0.16, 0xe23b2e, 0.17, 0.79, -0.7]),
  laser: () => plainGun([0.1, 0.12, 0.6, 0xf4f7fb, 0.04, 0.59, -0.42], [0.04, 0.05, 0.5, 0x35f0ff, 0.04, 0.67, -0.4, glow]),
};
function plainGun(...boxes) {
  const m = new Model();
  for (const [w, h, d, colour, x, y, z, look] of boxes) m.box(w, h, d, colour, { at: [x, y, z], ...look });
  return m.build();
}

// Rough shapes for casting shadows. There can be hundreds of people on the road, and
// a shadow needs only a tenth of the detail.
export const outlines = {
  soldier() {
    const m = new Model();
    for (const [side, leg] of [[-1, legL], [1, legR]]) m.box(0.13, 0.42, 0.18, INK, { at: [side * 0.09, 0.21, 0], ...leg });
    m.box(0.42, 0.34, 0.32, INK, { at: [0, 0.57, 0.04] });
    m.box(0.08, 0.1, 0.46, INK, { at: [0.03, 0.58, -0.38] });
    m.ball(0.18, INK, { at: [0, 0.87, 0] }, 6, 4);
    return m.build();
  },
  ranker() {
    const m = new Model();
    m.box(0.4, 0.74, 0.3, INK, { at: [0, 0.37, 0.03] });
    m.box(0.3, 0.26, 0.3, INK, { at: [0, 0.87, 0] });
    return m.build();
  },
  shambler() {
    const m = new Model();
    for (const [side, leg] of [[-1, legL], [1, legR]]) m.box(0.13, 0.42, 0.18, INK, { at: [side * 0.09, 0.21, 0.01], ...leg });
    m.box(0.34, 0.36, 0.22, INK, { at: [0, 0.55, 0.02], turn: [0.16, 0, 0] });
    for (const [side, part] of [[-1, PART.armL], [1, PART.armR]]) m.box(0.09, 0.09, 0.44, INK, { at: [side * 0.19, 0.66, 0.27], part, pivot: 0.66 });
    m.ball(0.18, INK, { at: [0, 0.88, 0.08], part: PART.head, pivot: 0.74 }, 6, 4);
    return m.build();
  },
};

function face(m, y, z, s = 1) {
  m.box(0.075 * s, 0.07 * s, 0.03 * s, INK, { at: [-0.07 * s, y, z], part: PART.head, pivot: y - 0.1 });
  m.box(0.075 * s, 0.07 * s, 0.03 * s, INK, { at: [0.07 * s, y, z], part: PART.head, pivot: y - 0.1 });
  m.box(0.045 * s, 0.045 * s, 0.03 * s, 0xfff27a, { at: [-0.068 * s, y, z + 0.012 * s], part: PART.head, pivot: y - 0.1, ...glow });
  m.box(0.045 * s, 0.045 * s, 0.03 * s, 0xfff27a, { at: [0.068 * s, y, z + 0.012 * s], part: PART.head, pivot: y - 0.1, ...glow });
  m.box(0.14 * s, 0.06 * s, 0.03 * s, 0x4a1220, { at: [0, y - 0.115 * s, z - 0.012 * s], part: PART.head, pivot: y - 0.1 });
  m.box(0.1 * s, 0.018 * s, 0.03 * s, 0xf4efd2, { at: [0, y - 0.095 * s, z - 0.004 * s], part: PART.head, pivot: y - 0.1 });
}

function legs(m, { trouser = 0x39425a, y = 0.38, w = 0.09, thick = 0.12 } = {}) {
  for (const [side, leg] of [[-1, legL], [1, legR]]) {
    const at = { ...leg, pivot: y };
    m.box(thick, 0.08, 0.2, INK, { at: [side * w, 0.04, 0.03], ...at });
    m.box(thick, y - 0.06, 0.13, trouser, { at: [side * w, y / 2 + 0.03, 0], ...at });
  }
}

function reachingArms(m, y = 0.66, w = 0.2, r = 0.05) {
  for (const [side, part] of [[-1, PART.armL], [1, PART.armR]]) {
    const at = { part, pivot: y };
    m.pill(r, 0.12, 0xdcdce4, { at: [side * w, y, 0.1], turn: [1.57, 0, 0], ...at, ...cloth }, 5);
    m.pill(r * 0.92, 0.2, WHITE, { at: [side * w * 0.92, y - 0.01, 0.3], turn: [1.5, 0, 0], ...at, ...skin }, 5);
    m.box(0.09, 0.05, 0.09, 0xe6e6e6, { at: [side * w * 0.9, y - 0.01, 0.45], ...at, ...skin });
  }
}

function shambler(m, { trouser } = {}) {
  legs(m, { trouser });
  m.box(0.33, 0.32, 0.21, WHITE, { at: [0, 0.55, 0.02], turn: [0.16, 0, 0], ...cloth });
  m.box(0.13, 0.1, 0.02, 0xb8b8b8, { at: [0.07, 0.5, 0.135], turn: [0.16, 0, 0.3], ...skin });
  m.box(0.34, 0.06, 0.22, 0x7a7a86, { at: [0, 0.4, 0], ...cloth });
  reachingArms(m);
  m.ball(0.165, WHITE, { at: [0, 0.86, 0.08], size: [1, 1.05, 0.95], part: PART.head, pivot: 0.74, ...skin }, 8, 6);
  face(m, 0.885, 0.225);
  return m;
}

export const foeModels = {
  walker() {
    const m = shambler(new Model());
    m.dome(0.172, 0x4a3b32, { at: [0, 0.885, 0.06], size: [1, 0.85, 0.95], part: PART.head, pivot: 0.74 }, 7);
    return m.build();
  },

  runner() {
    const m = new Model();
    legs(m, { trouser: 0xe8e4da, thick: 0.1 });
    m.box(0.28, 0.33, 0.18, WHITE, { at: [0, 0.56, 0.05], turn: [0.34, 0, 0], ...cloth });
    m.box(0.285, 0.05, 0.19, WHITE, { at: [0, 0.6, 0.065], turn: [0.34, 0, 0] });
    for (const [side, part] of [[-1, PART.legR], [1, PART.legL]]) {
      const at = { part, pivot: 0.7 };
      m.pill(0.045, 0.16, WHITE, { at: [side * 0.19, 0.61, 0.1], turn: [0.5, 0, side * 0.25], ...at, ...skin }, 5);
      m.pill(0.042, 0.16, 0xe2e2e2, { at: [side * 0.21, 0.58, 0.24], turn: [1.9, 0, 0], ...at, ...skin }, 5);
    }
    m.ball(0.15, WHITE, { at: [0, 0.85, 0.17], part: PART.head, pivot: 0.74, ...skin }, 8, 6);
    m.tube(0.156, 0.156, 0.05, 0xff3b30, { at: [0, 0.915, 0.165], part: PART.head, pivot: 0.74 }, 9);
    face(m, 0.865, 0.305, 0.9);
    return m.build();
  },

  tradie() {
    const m = shambler(new Model(), { trouser: 0x33405e });
    m.box(0.36, 0.3, 0.235, 0xff7a1a, { at: [0, 0.56, 0.02], turn: [0.16, 0, 0] });
    m.box(0.365, 0.045, 0.24, 0xf2ffd0, { at: [0, 0.51, 0.02], turn: [0.16, 0, 0] });
    m.box(0.05, 0.3, 0.24, 0xf2ffd0, { at: [-0.1, 0.56, 0.021], turn: [0.16, 0, 0] });
    m.box(0.05, 0.3, 0.24, 0xf2ffd0, { at: [0.1, 0.56, 0.021], turn: [0.16, 0, 0] });
    const hat = { part: PART.hat, pivot: 0.95 };
    m.dome(0.2, 0xffd400, { at: [0, 0.91, 0.07], ...hat }, 10);
    m.tube(0.235, 0.235, 0.03, 0xffd400, { at: [0, 0.905, 0.1], ...hat }, 10);
    m.box(0.05, 0.05, 0.36, 0xffe45c, { at: [0, 1.09, 0.07], ...hat });
    return m.build();
  },

  gasser() {
    const m = shambler(new Model(), { trouser: 0x5a4632 });
    m.tube(0.17, 0.17, 0.3, 0xe5352b, { at: [0, 0.52, 0.34] }, 10);
    m.dome(0.17, 0xe5352b, { at: [0, 0.67, 0.34] }, 10);
    m.tube(0.172, 0.172, 0.08, WHITE, { at: [0, 0.54, 0.34] }, 10);
    m.tube(0.05, 0.05, 0.1, SIGN, { at: [0, 0.86, 0.34] }, 6);
    m.tube(0.085, 0.085, 0.03, STEEL, { at: [0, 0.92, 0.34] }, 8);
    return m.build();
  },

  spitter() {
    const m = new Model();
    legs(m, { trouser: 0x4c3a66, y: 0.26, w: 0.14, thick: 0.15 });
    m.ball(0.33, WHITE, { at: [0, 0.55, 0], size: [1.05, 1, 0.95], ...skin }, 10, 8);
    m.ball(0.2, 0x9dff3c, { at: [0, 0.47, 0.2], size: [1, 0.95, 0.7], ...glow }, 9, 6);
    m.ball(0.2, WHITE, { at: [0, 0.94, 0.1], size: [1.2, 0.85, 1], part: PART.head, pivot: 0.8, ...skin }, 9, 6);
    m.box(0.26, 0.1, 0.05, 0x9dff3c, { at: [0, 0.86, 0.28], part: PART.head, pivot: 0.8, ...glow });
    m.ball(0.055, 0xfff27a, { at: [-0.12, 1.05, 0.22], part: PART.head, pivot: 0.8, ...glow }, 6, 5);
    m.ball(0.055, 0xfff27a, { at: [0.12, 1.05, 0.22], part: PART.head, pivot: 0.8, ...glow }, 6, 5);
    m.pill(0.05, 0.18, WHITE, { at: [-0.36, 0.58, 0.12], turn: [1.1, 0, -0.4], part: PART.armL, pivot: 0.62, ...skin }, 5);
    m.pill(0.05, 0.18, WHITE, { at: [0.36, 0.58, 0.12], turn: [1.1, 0, 0.4], part: PART.armR, pivot: 0.62, ...skin }, 5);
    return m.build();
  },

  // Built at soldier scale and drawn larger.
  brute() {
    const m = new Model();
    legs(m, { trouser: 0x2a2f42, y: 0.32, w: 0.14, thick: 0.19 });
    m.ball(0.3, WHITE, { at: [0, 0.6, 0], size: [1.22, 0.95, 0.85], ...cloth }, 10, 7);
    m.ball(0.2, 0xd8d8de, { at: [0, 0.42, 0.04], size: [1.2, 0.9, 1], ...cloth }, 9, 6);
    for (const [side, part] of [[-1, PART.armL], [1, PART.armR]]) {
      const at = { part, pivot: 0.72 };
      m.ball(0.14, WHITE, { at: [side * 0.38, 0.72, 0.02], ...at, ...cloth }, 8, 6);
      m.pill(0.095, 0.2, WHITE, { at: [side * 0.43, 0.52, 0.08], turn: [0.35, 0, side * 0.1], ...at, ...skin }, 7);
      m.ball(0.13, 0xe8e8e8, { at: [side * 0.44, 0.34, 0.15], ...at, ...skin }, 8, 6);
    }
    m.ball(0.15, WHITE, { at: [0, 0.93, 0.12], size: [1, 1, 0.95], part: PART.head, pivot: 0.82, ...skin }, 9, 7);
    m.box(0.24, 0.045, 0.06, 0xbdbdbd, { at: [0, 0.985, 0.235], part: PART.head, pivot: 0.82, ...skin });
    face(m, 0.93, 0.25, 0.85);
    return m.build();
  },
};

// Bosses share one frame. Each stretch of road dresses it differently.
export function bossModel(chapter) {
  const m = new Model();
  const head = { part: PART.head, pivot: 0.86 };
  legs(m, { trouser: [0x33405e, 0x4a5a80, 0x243a66, 0x2c2c34, 0x2b3a44][chapter], y: 0.32, w: 0.13, thick: 0.17 });
  m.ball(0.29, WHITE, { at: [0, 0.62, 0], size: [1.2, 1, 0.82], ...cloth }, 14, 10);
  m.ball(0.215, 0xe2e2e8, { at: [0, 0.43, 0.04], size: [1.15, 0.9, 1], ...cloth }, 12, 8);
  for (const [side, part] of [[-1, PART.armL], [1, PART.armR]]) {
    const at = { part, pivot: 0.74 };
    m.ball(0.13, WHITE, { at: [side * 0.36, 0.74, 0.02], ...at, ...cloth }, 10, 8);
    m.pill(0.088, 0.16, WHITE, { at: [side * 0.42, 0.56, 0.05], turn: [0.25, 0, side * 0.12], ...at, ...skin }, 9);
    m.ball(0.12, 0xeeeeee, { at: [side * 0.44, 0.38, 0.1], ...at, ...skin }, 10, 8);
    for (let f = -1; f <= 1; f++) m.pill(0.026, 0.07, 0xd6d6d6, { at: [side * 0.44 + f * 0.055, 0.27, 0.13], turn: [0.3, 0, 0], ...at, ...skin }, 5);
  }
  m.ball(0.165, WHITE, { at: [0, 0.98, 0.1], size: [1, 1.02, 0.96], ...head, ...skin }, 12, 9);
  m.box(0.27, 0.05, 0.07, 0xb4b4b4, { at: [0, 1.045, 0.225], ...head, ...skin });
  m.box(0.2, 0.09, 0.04, 0x4a1220, { at: [0, 0.87, 0.24], ...head });
  for (let t = -1; t <= 1; t++) m.box(0.035, 0.04, 0.045, 0xf4efd2, { at: [t * 0.06, 0.9, 0.245], ...head });
  face(m, 0.99, 0.255, 1);

  const dress = [
    () => {                                            // the foreman
      m.box(0.5, 0.3, 0.02, 0xff7a1a, { at: [0, 0.62, 0.245] });
      m.box(0.5, 0.04, 0.026, 0xf2ffd0, { at: [0, 0.56, 0.247] });
      for (const s of [-1, 1]) m.box(0.05, 0.3, 0.026, 0xf2ffd0, { at: [s * 0.14, 0.62, 0.247] });
      m.dome(0.205, 0xf7f7f2, { at: [0, 1.03, 0.09], ...head }, 14);
      m.tube(0.245, 0.245, 0.03, 0xf7f7f2, { at: [0, 1.03, 0.13], ...head }, 14);
    },
    () => {                                            // the drover, corks and all
      m.tube(0.36, 0.38, 0.028, 0x8a5a30, { at: [0, 1.09, 0.1], ...head }, 16);
      m.tube(0.15, 0.19, 0.16, 0x8a5a30, { at: [0, 1.17, 0.1], ...head }, 12);
      m.tube(0.192, 0.194, 0.035, 0x3b2413, { at: [0, 1.115, 0.1], ...head }, 12);
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2;
        m.tube(0.018, 0.018, 0.05, 0xe8cf9a, { at: [Math.cos(a) * 0.35, 1.0, 0.1 + Math.sin(a) * 0.35], ...head }, 5);
      }
    },
    () => {                                            // the skier
      m.dome(0.19, 0xe5352b, { at: [0, 1.03, 0.09], size: [1, 1.15, 1], ...head }, 12);
      m.tube(0.196, 0.196, 0.06, WHITE, { at: [0, 1.04, 0.09], ...head }, 12);
      m.ball(0.065, WHITE, { at: [0, 1.27, 0.09], ...head }, 8, 6);
      m.tube(0.2, 0.24, 0.1, 0xffc20e, { at: [0, 0.83, 0.08] }, 12);
      m.box(0.1, 0.26, 0.03, 0xffc20e, { at: [0.12, 0.68, 0.255], turn: [-0.1, 0, 0.1] });
    },
    () => {                                            // the cook
      m.tube(0.17, 0.165, 0.12, WHITE, { at: [0, 1.13, 0.09], ...head }, 12);
      m.ball(0.21, WHITE, { at: [0, 1.25, 0.09], size: [1, 0.6, 1], ...head }, 12, 7);
      m.box(0.4, 0.42, 0.02, 0xf2efe6, { at: [0, 0.5, 0.262], turn: [-0.04, 0, 0] });
      m.box(0.2, 0.2, 0.025, 0xb8323a, { at: [0.06, 0.46, 0.268], turn: [-0.04, 0, 0.3] });
    },
    () => {                                            // the skipper
      m.dome(0.2, 0xffc20e, { at: [0, 1.04, 0.09], ...head }, 14);
      m.tube(0.2, 0.32, 0.05, 0xf0b000, { at: [0, 1.045, 0.05], turn: [-0.18, 0, 0], ...head }, 14);
      m.box(0.05, 0.42, 0.02, 0xb98500, { at: [0, 0.6, 0.262] });
      for (let i = 0; i < 3; i++) m.box(0.09, 0.03, 0.03, INK, { at: [0, 0.48 + i * 0.12, 0.27] });
    },
  ];
  dress[chapter]();
  return m.build();
}
