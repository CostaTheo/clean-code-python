// Every number that decides a fight lives here. The renderer and the test bot
// read the same table, so what you see on screen is what the simulation uses.

export const TICK = 1 / 60;        // seconds per simulation step
export const ROAD_HALF = 4;        // the road runs from x = -4 to x = 4
export const SPAWN_Z = 48;         // distance ahead at which things appear
export const STEER = 11;           // top sideways speed, units per second
export const MAX_SQUAD = 300;
export const MAX_FOES = 520;
export const MAX_SHOTS = 1100;

// The squad fires from at most this many muzzles. Above it each shot carries
// proportionally more damage, so total firepower always equals the head count.
export const MUZZLES = 48;

// power   damage per soldier per second against one target
// crowd   how many times more a dense horde soaks up, from pierce or splash
// falloff what is left of a piercing shot after each foe it goes through
export const GUNS = [
  { id: 'pistol',  name: 'Pistols',       rate: 3.0,  dmg: 1.0,  pellets: 1, spread: 0,    speed: 38, range: 24, power: 3.0 },
  { id: 'smg',     name: 'Submachine guns', rate: 8.0, dmg: 0.62, pellets: 1, spread: 0.02, speed: 40, range: 24, power: 5.0 },
  { id: 'rifle',   name: 'Rifles',        rate: 5.0,  dmg: 1.5,  pellets: 1, spread: 0.008, speed: 46, range: 27, power: 7.5 },
  { id: 'shotgun', name: 'Shotguns',      rate: 2.0,  dmg: 1.2,  pellets: 5, spread: 0.075, speed: 36, range: 16, power: 10 },
  { id: 'minigun', name: 'Miniguns',      rate: 13,   dmg: 0.95, pellets: 1, spread: 0.03, speed: 44, range: 25, power: 12.3 },
  { id: 'flamer',  name: 'Flamethrowers', rate: 9.0,  dmg: 1.4,  pellets: 1, spread: 0.10, speed: 21, range: 12, power: 12.6, crowd: 1.7, falloff: 0.75 },
  { id: 'rocket',  name: 'Rockets',       rate: 1.1,  dmg: 11.5, pellets: 1, spread: 0.01, speed: 30, range: 26, power: 12.6, crowd: 1.7, splash: 1.4 },
  { id: 'laser',   name: 'Lasers',        rate: 5.0,  dmg: 3.4,  pellets: 1, spread: 0,    speed: 70, range: 30, power: 17, crowd: 1.7, falloff: 0.55 },
];
export const GUN = Object.fromEntries(GUNS.map((g, i) => [g.id, i]));

// hp      multiplies the health set by the level
// pace    walking speed added to the squad's own
// bite    soldiers a full-health foe takes with it on contact; a wounded one
//         takes proportionally fewer, so damage is never wasted
// home    sideways speed when it closes in on the squad
export const FOES = [
  { id: 'walker',  name: 'Shambler',   hp: 1,    pace: 1.2, r: 0.34, bite: 1,  home: 2.4 },
  { id: 'runner',  name: 'Runner',     hp: 0.6,  pace: 4.6, r: 0.32, bite: 1,  home: 3.6 },
  { id: 'tradie',  name: 'Hard hat',   hp: 1.1,  pace: 1.0, r: 0.36, bite: 1,  home: 2.0, armour: 5 },
  { id: 'gasser',  name: 'Gas bottle', hp: 1.6,  pace: 1.4, r: 0.38, bite: 1,  home: 2.2, blast: 2.2 },
  { id: 'spitter', name: 'Spitter',    hp: 5,    pace: 1.6, r: 0.46, bite: 2,  home: 1.4, holdZ: 19, reload: 2.6 },
  { id: 'brute',   name: 'Bouncer',    hp: 14,   pace: 0.8, r: 0.72, bite: 10, home: 1.6 },
  { id: 'giant',   name: 'Giant',      hp: 1,    pace: 0.4, r: 1.25, bite: 45, home: 1.1 },
];
export const FOE = Object.fromEntries(FOES.map((f, i) => [f.id, i]));

export const BARREL_R = 0.85;
export const DRUM_R = 0.5;
export const DRUM_BLAST = 2.7;     // radius of a red drum going up
export const BLADE_R = 0.6;
export const HOME_Z = 15;          // foes start converging inside this range

// Formation: a sunflower spiral, so any head count packs into a tidy disc.
const GOLDEN = 2.399963229728653;
export const SLOT_X = new Float32Array(MAX_SQUAD);
export const SLOT_Z = new Float32Array(MAX_SQUAD);
for (let i = 0; i < MAX_SQUAD; i++) {
  const reach = Math.sqrt(i + 0.35);
  SLOT_X[i] = Math.cos(i * GOLDEN) * reach;
  SLOT_Z[i] = Math.sin(i * GOLDEN) * reach * 0.92;
}
export const slotSpacing = n => (n <= 70 ? 0.25 : 0.25 * Math.pow(70 / n, 0.24));
export const squadRadius = n => slotSpacing(n) * Math.sqrt(n + 0.35);

// Share of a centred squad's fire that lands on something `half` wide each side.
export function focus(n, half) {
  const radius = Math.max(0.2, squadRadius(n));
  if (half >= radius) return 1;
  const k = half / radius;
  return (2 / Math.PI) * (Math.asin(k) + k * Math.sqrt(1 - k * k));
}
