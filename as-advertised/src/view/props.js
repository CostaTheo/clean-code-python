// Things that sit on the road. All of them are drawn through the Crowd class,
// so a barrel can flash, squash and cast a shadow exactly like a soldier does.

import { Model, TINT } from './kit.js';

const INK = 0x171b2b, SIGN = 0xffc20e, STEEL = 0x9aa5b5, WHITE = 0xf7f7f2;
const cloth = { tint: TINT.cloth }, glow = { tint: TINT.glow };

export function gateFrame(width) {
  const m = new Model(), half = width / 2 - 0.09;
  for (const s of [-1, 1]) {
    m.box(0.16, 2.5, 0.16, STEEL, { at: [s * half, 1.25, 0] });
    m.box(0.34, 0.12, 0.42, 0x5d6779, { at: [s * half, 0.06, 0] });
    m.box(0.172, 0.34, 0.172, 0xffffff, { at: [s * half, 0.55, 0], ...cloth });
    m.box(0.172, 0.34, 0.172, 0xffffff, { at: [s * half, 1.3, 0], ...cloth });
  }
  m.box(width, 0.2, 0.2, STEEL, { at: [0, 2.5, 0] });
  m.box(width * 0.9, 0.1, 0.22, 0xffffff, { at: [0, 2.5, 0], ...cloth });
  return m.build();
}

// A traffic drum: orange with reflective bands, big enough to hide behind.
export function barrel() {
  const m = new Model();
  m.tube(0.9, 0.92, 0.14, INK, { at: [0, 0.07, 0] }, 18);
  m.tube(0.74, 0.8, 1.3, 0xffffff, { at: [0, 0.72, 0], ...cloth }, 18);
  m.tube(0.795, 0.805, 0.2, WHITE, { at: [0, 0.4, 0] }, 18);
  m.tube(0.755, 0.765, 0.2, WHITE, { at: [0, 1.08, 0] }, 18);
  m.tube(0.8, 0.8, 0.07, 0xe8e8e8, { at: [0, 1.38, 0], ...cloth }, 18);
  m.tube(0.68, 0.68, 0.02, 0x39425a, { at: [0, 1.42, 0] }, 18);
  return m.build();
}

export function drum() {
  const m = new Model();
  m.tube(0.44, 0.44, 0.9, 0xd8261c, { at: [0, 0.45, 0] }, 14);
  for (const y of [0.06, 0.45, 0.84]) m.tube(0.47, 0.47, 0.06, 0xa81810, { at: [0, y, 0] }, 14);
  m.box(0.4, 0.4, 0.04, SIGN, { at: [0, 0.5, 0.45], turn: [0, 0, Math.PI / 4] });
  m.box(0.07, 0.2, 0.05, INK, { at: [0, 0.54, 0.46] });
  m.box(0.07, 0.07, 0.05, INK, { at: [0, 0.37, 0.46] });
  m.tube(0.07, 0.07, 0.06, INK, { at: [0.2, 0.92, 0.1] }, 6);
  return m.build();
}

export function blade() {
  const m = new Model(), teeth = 12;
  m.tube(0.52, 0.52, 0.05, 0xdfe6ee, { at: [0, 0.34, 0] }, 24);
  for (let i = 0; i < teeth; i++) {
    const a = (i / teeth) * Math.PI * 2;
    m.cone(0.09, 0.2, 0xf3f6fa, { at: [Math.cos(a) * 0.57, 0.34, Math.sin(a) * 0.57], turn: [0, -a - 0.5, -Math.PI / 2], size: [1, 1, 0.4] }, 4);
  }
  m.tube(0.2, 0.24, 0.12, 0xe5352b, { at: [0, 0.36, 0] }, 12);
  m.tube(0.07, 0.07, 0.36, 0x5d6779, { at: [0, 0.18, 0] }, 8);
  return m.build();
}

export function bit() {
  const m = new Model();
  m.box(0.16, 0.16, 0.16, 0xffffff, { at: [0, 0, 0], ...cloth });
  return m.build();
}

export function rocketBody() {
  const m = new Model();
  m.tube(0.07, 0.07, 0.34, WHITE, { at: [0, 0, 0], turn: [1.57, 0, 0] }, 7);
  m.cone(0.07, 0.14, 0xe5352b, { at: [0, 0, -0.24], turn: [-1.57, 0, 0] }, 7);
  m.box(0.24, 0.02, 0.1, 0xe5352b, { at: [0, 0, 0.14] });
  m.ball(0.07, 0xffd23e, { at: [0, 0, 0.2], ...glow }, 6, 5);
  return m.build();
}
