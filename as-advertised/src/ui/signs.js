// Road-sign pictograms, drawn as thick black strokes the way real ones are.
// Each entry is the inside of a 100 x 100 SVG.

const limb = (d, w = 8) => `<path d="${d}" stroke-width="${w}"/>`;
const dot = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" class="fill"/>`;
const text = (x, y, size, t) => `<text x="${x}" y="${y}" font-size="${size}">${t}</text>`;

const shambler = dot(45, 17, 9) + limb('M45 33 L41 56', 14) + limb('M46 34 L73 31', 7) + limb('M46 41 L72 43', 7)
  + limb('M42 58 L54 72 L51 89', 9) + limb('M41 58 L31 74 L18 85', 9);
const scaled = (inner, x, y, s) => `<g transform="translate(${x} ${y}) scale(${s})">${inner}</g>`;
const gate = (x, y, w, h, sw = 5) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" stroke-width="${sw}" rx="2"/>`;

export const PICTURES = {
  horde: scaled(shambler, -6, 26, 0.7) + scaled(shambler, 26, 0, 0.98),
  charge: gate(14, 26, 72, 46) + limb('M29 49 H43', 7) + limb('M57 49 H75', 7) + limb('M66 40 V58', 7) + limb('M14 72 V88 M86 72 V88', 5),
  dilemma: limb('M50 92 V66 L26 42 V20', 9) + limb('M50 66 L74 42 V20', 9) + limb('M15 28 L26 14 L37 28', 8) + limb('M63 28 L74 14 L85 28', 8),
  train: gate(12, 46, 76, 36, 6) + gate(23, 27, 54, 24, 5) + gate(32, 13, 36, 16, 4) + limb('M41 64 H59 M50 55 V73', 7),
  bouncers: dot(50, 17, 9) + `<path d="M27 32 H73 L63 62 H37 Z" class="fill" stroke-width="7"/>` + limb('M25 34 L16 55 L24 64', 10)
    + limb('M75 34 L84 55 L76 64', 10) + limb('M43 64 V88', 12) + limb('M57 64 V88', 12),
  runners: dot(60, 16, 9) + limb('M55 31 L43 53', 14) + limb('M55 34 L68 45 L80 35', 7) + limb('M52 34 L35 38 L29 52', 7)
    + limb('M44 56 L61 64 L56 86', 9) + limb('M42 56 L33 73 L13 73', 9),
  blades: `<path class="fill" stroke-width="2" d="${teeth(50, 46, 24, 33, 12)}"/><circle cx="50" cy="46" r="8" class="hole"/>` + limb('M12 88 H88', 6) + limb('M20 80 L12 88 L20 96 M80 80 L88 88 L80 96', 5),
  hardhats: shambler + `<path d="M31 14 a14 14 0 0 1 28 0 Z" class="fill" stroke-width="3"/>` + limb('M27 15 H65', 5),
  drums: `<path d="M33 40 H67 V86 H33 Z" class="fill" stroke-width="5"/>` + limb('M50 28 V10 M34 30 L24 16 M66 30 L76 16', 6) + `<path d="M50 50 L62 71 H38 Z" class="hole"/>`,
  giants: scaled(shambler, -2, -2, 1.02) + dot(82, 66, 4.5) + limb('M82 74 V84', 7) + limb('M82 84 L78 95 M82 84 L86 95', 4),
  sliders: gate(28, 24, 44, 38, 6) + limb('M41 43 H59 M50 34 V52', 7) + limb('M10 78 H90', 7) + limb('M22 67 L10 78 L22 89 M78 67 L90 78 L78 89', 7),
  gassers: `<path d="M32 44 q0 -10 10 -10 h16 q10 0 10 10 V84 H32 Z" class="fill" stroke-width="5"/>` + limb('M43 26 H57 M50 26 V33', 6)
    + `<path d="M50 48 q12 12 5 22 q-2 5 -5 5 q-9 0 -9 -10 q0 -6 5 -9 q0 4 3 5 q3 -5 1 -13 Z" class="hole"/>`,
  spitters: `<ellipse cx="34" cy="56" rx="19" ry="21" class="fill"/>` + dot(37, 27, 11) + limb('M27 78 V90 M42 78 V90', 9) + dot(60, 24, 4) + dot(73, 27, 5) + dot(84, 40, 5.5) + limb('M74 78 H94', 6) + limb('M78 68 L84 58 L90 68', 5),
};

function teeth(cx, cy, inner, outer, n) {
  let d = '';
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2, b = ((i + 0.75) / n) * Math.PI * 2;
    d += `${i ? 'L' : 'M'}${(cx + Math.cos(a) * inner).toFixed(1)} ${(cy + Math.sin(a) * inner).toFixed(1)}`;
    d += `L${(cx + Math.cos(b) * outer).toFixed(1)} ${(cy + Math.sin(b) * outer).toFixed(1)}`;
  }
  return `${d}Z`;
}

export const picture = id => `<svg viewBox="0 0 100 100" aria-hidden="true">${PICTURES[id]}</svg>`;

// What the warning sign says the first time something turns up.
export const WARNINGS = {
  charge: ['Red gates', 'They cost you soldiers. Shoot one long enough and it turns blue and pays out instead.'],
  dilemma: ['Split road', 'Barrels in one lane, a horde in the other. You only shoot straight ahead, so choose.'],
  train: ['Gate run', 'Every gate climbs while you shoot it. Mind who is walking up the other lane.'],
  bouncers: ['Bouncers', 'Each one takes up to ten soldiers with it. The more you hurt it first, the fewer it takes.'],
  runners: ['Runners', 'Weak but quick. From the moment you see them you have about five seconds.'],
  blades: ['Saw blades', 'You cannot shoot them. Watch the slot in the road to see how far they reach.'],
  hardhats: ['Hard hats', 'The helmet stops five hits of any size. Fast guns strip it, slow guns waste shots.'],
  drums: ['Red drums', 'More horde than you can shoot. Hit the drum when they are standing around it.'],
  giants: ['Giants', 'The number is its real health. At full strength it takes 45 soldiers, so wear it down before it arrives.'],
  sliders: ['Sliding gates', 'A good one and a bad one, swapping sides. Time your run.'],
  gassers: ['Gas bottles', 'They blow up when they drop and take the crowd with them. Never let one reach you.'],
  spitters: ['Spitters', 'They hang back and lob goo at where you are standing. Move off the circle.'],
};
