// The five stretches of road. Each is a sky, a road surface, two alternating
// 40-unit chunks of roadside that scroll past, something on the horizon, and
// sometimes weather.

import { LIGHT, Model, THREE, TINT, horizonMaterial, propMaterial, propShadow, world } from './kit.js';
import { makeRng } from '../sim/rng.js';

const CHUNK = 40;
const glow = { tint: TINT.glow };

export class Place {
  constructor(scene, index) {
    const design = DESIGNS[index];
    this.scene = scene;
    this.group = new THREE.Group();
    this.uDist = { value: 0 };
    this.uHorizon = { value: 0.8 };
    this.disposables = [];

    this.applyLight(design);
    this.addSky(design);
    this.addRoad(design);
    if (design.water) this.addWater(design.water);
    if (design.ground !== undefined) this.addGround(design);

    this.chunks = [];
    for (let variant = 0; variant < 2; variant++) {
      const rng = makeRng(index * 101 + variant * 7 + 3);
      const model = new Model();
      design.roadside(model, rng, variant);
      const geometry = this.keep(model.build());
      for (let copy = 0; copy < 2; copy++) {
        const mesh = this.addMesh(geometry, design.castsShadow !== false);
        this.chunks.push({ mesh, variant });
      }
    }
    if (design.horizon) {
      const model = new Model();
      design.horizon(model, makeRng(index + 40));
      this.addMesh(this.keep(model.build()), false, horizonMaterial);
    }
    if (design.weather) this.addWeather(design.weather);
    scene.add(this.group);
    this.design = design;
  }

  keep(resource) { this.disposables.push(resource); return resource; }

  addMesh(geometry, shadow, material = propMaterial) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    if (shadow) {
      const s = new THREE.Mesh(geometry, propShadow);
      s.frustumCulled = false;
      s.renderOrder = 1;
      mesh.add(s);
    }
    this.group.add(mesh);
    return mesh;
  }

  applyLight(d) {
    world.uLight.value.setRGB(...d.light);
    world.uShade.value.setRGB(...d.shade);
    world.uFog.value.set(d.fog);
    world.uFogRange.value.set(d.fogNear || 34, d.fogFar || 78);
    world.uShadow.value.set(...(d.shadow || [0.05, 0.08, 0.2, 0.32]));
  }

  shader(vertex, fragment, uniforms = {}, extra = {}) {
    return this.keep(new THREE.ShaderMaterial({
      uniforms: { ...world, uDist: this.uDist, uHorizon: this.uHorizon, ...uniforms },
      vertexShader: vertex, fragmentShader: fragment, ...extra,
    }));
  }

  addSky(d) {
    const material = this.shader(
      'varying vec2 vP; void main() { vP = position.xy * 2.0; gl_Position = vec4(vP, 0.9999, 1.0); }',
      `uniform vec3 uFog, uZenith, uSunTint; uniform float uHorizon, uTime, uStars; varying vec2 vP;
       float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
       float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
         return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
       void main() {
         float up = max(0.0, vP.y - uHorizon);
         vec3 c = mix(uFog, uZenith, clamp(pow(up * 1.6, 0.75), 0.0, 1.0));
         vec2 q = vec2(vP.x * 1.6, up * 7.0) + vec2(uTime * 0.008, 0.0);
         float cloud = smoothstep(0.52, 0.8, noise(q * 1.3) * 0.65 + noise(q * 3.1) * 0.35) * smoothstep(0.0, 0.1, up);
         c = mix(c, mix(uFog, vec3(1.0), 0.6) * uSunTint, cloud * 0.55 * (1.0 - uStars));
         c += uStars * step(0.9965, hash(floor(vP * vec2(120.0, 200.0)))) * smoothstep(0.02, 0.2, up) * 0.8;
         gl_FragColor = vec4(c, 1.0);
       }`,
      { uZenith: { value: new THREE.Color(d.zenith) }, uSunTint: { value: new THREE.Color(d.sunTint || 0xffffff) }, uStars: { value: d.stars ? 1 : 0 } },
      { depthWrite: false, depthTest: false });
    const sky = new THREE.Mesh(this.keep(new THREE.PlaneGeometry(1, 1)), material);
    sky.frustumCulled = false;
    sky.renderOrder = -10;
    this.group.add(sky);
  }

  addRoad(d) {
    const texture = this.keep(paintRoad(d.road));
    const material = this.shader(
      `varying vec2 vUv; varying float vFog; uniform float uDist; ${LIGHT}
       void main() { vec4 w = modelMatrix * vec4(position, 1.0); vUv = vec2(w.x / 8.0 + 0.5, (uDist - w.z) / 8.0); vFog = fogAt(w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }`,
      `uniform sampler2D uMap; uniform vec3 uFog; varying vec2 vUv; varying float vFog;
       void main() { gl_FragColor = vec4(mix(texture2D(uMap, vUv).rgb, uFog, vFog), 1.0); }`,
      { uMap: { value: texture } });
    const road = new THREE.Mesh(this.keep(new THREE.PlaneGeometry(8, 130, 1, 26)), material);
    road.rotation.x = -Math.PI / 2;
    road.position.z = -48;
    road.frustumCulled = false;
    this.group.add(road);
  }

  addGround(d) {
    const material = this.shader(
      `varying vec3 vW; varying float vFog; ${LIGHT}
       void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vFog = fogAt(w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }`,
      `uniform vec3 uFog, uA, uB; uniform float uDist; varying vec3 vW; varying float vFog;
       float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
       float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
         return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
       void main() {
         vec2 q = vec2(vW.x, mod(vW.z - uDist, 400.0));
         float n = noise(q * 0.35) * 0.6 + noise(q * 1.7) * 0.4;
         gl_FragColor = vec4(mix(mix(uA, uB, smoothstep(0.35, 0.7, n)), uFog, vFog), 1.0);
       }`,
      { uA: { value: new THREE.Color(d.ground) }, uB: { value: new THREE.Color(d.ground2) } });
    const mesh = new THREE.Mesh(this.keep(new THREE.PlaneGeometry(260, 200, 20, 20)), material);
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set(0, -0.06, -80);
    mesh.frustumCulled = false;
    this.group.add(mesh);
  }

  addWater({ deep, shallow, level, chop = 1 }) {
    const material = this.shader(
      `varying vec3 vW; varying float vFog; ${LIGHT}
       void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vFog = smoothstep(uFogRange.x + 14.0, uFogRange.y + 60.0, distance(w.xyz, cameraPosition)); gl_Position = projectionMatrix * viewMatrix * w; }`,
      `uniform vec3 uFog, uDeep, uShallow; uniform float uDist, uTime, uChop; varying vec3 vW; varying float vFog;
       void main() {
         vec2 q = vec2(vW.x, vW.z - uDist) * 0.55; float t = uTime * 0.9;
         float a = sin(q.x * 0.9 + sin(q.y * 0.45 + t) * 1.5 * uChop);
         float b = sin(q.y * 1.1 - t * 1.2 + sin(q.x * 0.6 + t * 0.4) * 1.8 * uChop);
         float n = a * b;
         vec3 c = mix(uDeep, uShallow, 0.42 + 0.38 * n);
         c = mix(c, vec3(1.0), smoothstep(0.78, 0.98, n) * 0.5 * (1.0 - vFog));
         gl_FragColor = vec4(mix(c, uFog, vFog), 1.0);
       }`,
      { uDeep: { value: new THREE.Color(deep) }, uShallow: { value: new THREE.Color(shallow) }, uChop: { value: chop } });
    const mesh = new THREE.Mesh(this.keep(new THREE.PlaneGeometry(420, 300, 24, 24)), material);
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set(0, level, -120);
    mesh.frustumCulled = false;
    this.group.add(mesh);
  }

  // Snow or rain that wraps around the camera, moved entirely on the GPU.
  addWeather({ count, size, fall, drift, tint, alpha }) {
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    const rng = makeRng(5), seeds = new Float32Array(count * 3);
    for (let i = 0; i < seeds.length; i++) seeds[i] = rng.next();
    g.setAttribute('iSeed', new THREE.InstancedBufferAttribute(seeds, 3));
    g.instanceCount = count;
    this.keep(g);
    const material = this.shader(
      `attribute vec3 iSeed; uniform float uTime, uDist, uFall, uDrift; uniform vec2 uSize; varying vec2 vUv;
       void main() {
         vec3 box = vec3(22.0, 16.0, 44.0);
         vec3 w = vec3(iSeed.x * box.x + uTime * uDrift + sin(uTime + iSeed.z * 20.0) * 0.4 * step(uFall, 6.0), iSeed.y * box.y - uTime * uFall * (0.8 + iSeed.z * 0.4), iSeed.z * box.z + uDist);
         w = mod(w, box) + vec3(-11.0, 0.0, -36.0);
         vUv = position.xy * 2.0;
         vec4 v = viewMatrix * vec4(w, 1.0);
         v.xy += position.xy * uSize + vec2(position.y * uDrift * 0.02, 0.0);
         gl_Position = projectionMatrix * v;
       }`,
      `uniform vec3 uTint; uniform float uAlpha; varying vec2 vUv;
       void main() { float d = 1.0 - length(vUv); if (d <= 0.0) discard; gl_FragColor = vec4(uTint, uAlpha * smoothstep(0.0, 0.5, d)); }`,
      { uSize: { value: new THREE.Vector2(...size) }, uFall: { value: fall }, uDrift: { value: drift }, uTint: { value: new THREE.Color(tint) }, uAlpha: { value: alpha } },
      { transparent: true, depthWrite: false });
    const mesh = new THREE.Mesh(g, material);
    mesh.frustumCulled = false;
    mesh.renderOrder = 11;
    this.group.add(mesh);
  }

  update(dist, horizon) {
    this.uDist.value = dist % 4000;
    this.uHorizon.value = horizon;
    const base = Math.floor(dist / CHUNK) - 1;
    const used = [0, 0];
    for (let k = base; k < base + 4; k++) {
      const variant = ((k % 2) + 2) % 2;
      const { mesh } = this.chunks[variant * 2 + used[variant]++];
      mesh.position.z = dist - k * CHUNK;
    }
  }

  dispose() {
    this.scene.remove(this.group);
    for (const d of this.disposables) d.dispose();
  }
}

// --- Road surfaces ----------------------------------------------------------------

function paintRoad(kind) {
  const S = 1024, U = S / 8;       // 8 x 8 units, 128 pixels to the unit
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = S;
  const c = canvas.getContext('2d');
  const rng = makeRng(kind.length * 31 + kind.charCodeAt(0));
  const base = { asphalt: '#667084', dusty: '#6f6059', snowy: '#66738a', wet: '#2a2742', planks: '#6b5a4c' }[kind];
  c.fillStyle = base;
  c.fillRect(0, 0, S, S);
  const speck = (n, colours, lo, hi) => {
    for (let i = 0; i < n; i++) {
      c.fillStyle = rng.pick(colours);
      const r = rng.range(lo, hi);
      c.fillRect(rng.range(0, S), rng.range(0, S), r, r);
    }
  };
  if (kind === 'planks') {
    for (let y = 0; y < S; y += 64) {
      c.fillStyle = rng.pick(['#6f5d4e', '#64543f', '#775f4d', '#5d5046', '#6a5a50']);
      c.fillRect(0, y, S, 62);
      c.fillStyle = 'rgba(20,14,18,.75)';
      c.fillRect(0, y + 61, S, 5);
      c.strokeStyle = 'rgba(30,22,20,.25)';
      for (let k = 0; k < 7; k++) {
        const yy = y + rng.range(5, 56);
        c.beginPath(); c.moveTo(rng.range(0, S * 0.5), yy); c.lineTo(rng.range(S * 0.5, S), yy + rng.range(-4, 4)); c.stroke();
      }
      c.fillStyle = '#2b2430';
      for (const x of [0.6, 4, 7.4]) c.fillRect(x * U, y + 26, 9, 9);
    }
    const g = c.createLinearGradient(0, 0, S, 0);
    g.addColorStop(0, 'rgba(12,20,30,.5)'); g.addColorStop(0.14, 'rgba(12,20,30,0)');
    g.addColorStop(0.86, 'rgba(12,20,30,0)'); g.addColorStop(1, 'rgba(12,20,30,.5)');
    c.fillStyle = g; c.fillRect(0, 0, S, S);
    c.fillStyle = 'rgba(255,214,90,.85)';
    c.fillRect(S / 2 - 5, 0, 10, S * 0.42);
  } else {
    speck(5200, ['rgba(255,255,255,.07)', 'rgba(0,0,0,.10)', 'rgba(255,255,255,.04)', 'rgba(0,0,0,.06)'], 2, 7);
    for (const x of [1.1, 2.9, 5.1, 6.9]) {                       // wheel tracks
      const g = c.createLinearGradient((x - 0.55) * U, 0, (x + 0.55) * U, 0);
      g.addColorStop(0, 'rgba(10,12,28,0)'); g.addColorStop(0.5, 'rgba(10,12,28,.17)'); g.addColorStop(1, 'rgba(10,12,28,0)');
      c.fillStyle = g; c.fillRect((x - 0.55) * U, 0, 1.1 * U, S);
    }
    c.strokeStyle = 'rgba(10,12,28,.35)'; c.lineWidth = 4;        // sealed cracks
    for (let i = 0; i < 3; i++) {
      let x = rng.range(0.8, 7.2) * U, y = rng.range(80, S - 380);
      c.beginPath(); c.moveTo(x, y);
      for (let k = 0; k < 6; k++) { x += rng.range(-46, 46); y += 44; c.lineTo(x, y); }
      c.stroke();
    }
    if (kind === 'dusty' || kind === 'snowy') {
      const tone = kind === 'dusty' ? '200,88,44' : '240,247,253';
      for (let i = 0; i < 260; i++) {
        const edge = rng.chance(0.5) ? rng.next() ** 2 * 1.5 : 8 - rng.next() ** 2 * 1.5;
        const x = edge * U, y = rng.range(0, S), r = rng.range(14, 60);
        for (const dy of [-S, 0, S]) {
          const g = c.createRadialGradient(x, y + dy, 0, x, y + dy, r);
          g.addColorStop(0, `rgba(${tone},.42)`); g.addColorStop(1, `rgba(${tone},0)`);
          c.fillStyle = g; c.fillRect(x - r, y + dy - r, r * 2, r * 2);
        }
      }
    }
    if (kind === 'wet') {
      const tones = ['255,72,150', '40,220,255', '255,170,60', '140,90,255'];
      for (let i = 0; i < 26; i++) {
        const x = rng.chance(0.5) ? rng.range(0, 2.6) * U : rng.range(5.4, 8) * U, y = rng.range(0, S), w = rng.range(16, 46), h = rng.range(140, 420);
        for (const dy of [-S, 0, S]) {
          const g = c.createLinearGradient(0, y + dy, 0, y + dy + h), t = rng.pick(tones);
          g.addColorStop(0, `rgba(${t},0)`); g.addColorStop(0.5, `rgba(${t},.20)`); g.addColorStop(1, `rgba(${t},0)`);
          c.fillStyle = g; c.fillRect(x, y + dy, w, h);
        }
      }
    }
    const line = kind === 'wet' ? 'rgba(255,214,90,.9)' : kind === 'dusty' ? 'rgba(250,240,222,.8)' : 'rgba(255,255,255,.9)';
    c.fillStyle = line;
    c.fillRect(S / 2 - 8, 40, 16, S * 0.42);
    c.fillRect(0.22 * U, 0, 13, S);
    c.fillRect(7.78 * U - 13, 0, 13, S);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = THREE.ClampToEdgeWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.anisotropy = 8;
  return texture;
}

// --- Roadside kits ----------------------------------------------------------------

const spots = (rng, n, near, far) => Array.from({ length: n }, () => [rng.side() * rng.range(near, far), -rng.range(0, CHUNK)]);

function lampPost(m, x, z, lamp, height = 4.6, post = 0x5d6779) {
  const s = Math.sign(x);
  m.tube(0.07, 0.1, height, post, { at: [x, height / 2, z] }, 6);
  m.box(1.1, 0.08, 0.1, post, { at: [x - s * 0.5, height, z] });
  m.box(0.5, 0.08, 0.22, lamp, { at: [x - s * 0.95, height - 0.07, z], ...glow });
}

function gumTree(m, x, z, s, rng) {
  m.tube(0.1 * s, 0.17 * s, 2.6 * s, 0xe9dfd0, { at: [x, 1.3 * s, z], turn: [0, 0, rng.range(-0.12, 0.12)] }, 6);
  m.tube(0.06 * s, 0.09 * s, 1.3 * s, 0xe9dfd0, { at: [x + 0.4 * s, 2.7 * s, z], turn: [0, 0, -0.65] }, 5);
  for (let i = 0; i < 4; i++) {
    m.ball(0.8 * s, rng.pick([0x6d8f4a, 0x7da055, 0x5f7f45]), {
      at: [x + rng.range(-0.8, 0.9) * s, (3.0 + rng.range(0, 0.9)) * s, z + rng.range(-0.6, 0.6) * s], size: [1.15, 0.55, 1.05],
    }, 7, 5);
  }
}

function pine(m, x, z, s) {
  m.tube(0.1 * s, 0.14 * s, 0.8 * s, 0x5b4236, { at: [x, 0.4 * s, z] }, 5);
  for (let i = 0; i < 3; i++) {
    m.cone((1.15 - i * 0.28) * s, 1.25 * s, 0x2e6b5a, { at: [x, (1.1 + i * 0.75) * s, z] }, 7);
    m.cone((0.82 - i * 0.2) * s, 0.62 * s, 0xf7fbff, { at: [x, (1.5 + i * 0.75) * s, z] }, 7);
  }
}

function yellowSign(m, x, z) {
  m.tube(0.05, 0.05, 2, 0x8d98a8, { at: [x, 1, z] }, 5);
  m.box(0.95, 0.95, 0.05, 0x171b2b, { at: [x, 2.3, z], turn: [0, 0, Math.PI / 4] });
  m.box(0.85, 0.85, 0.07, 0xffc20e, { at: [x, 2.3, z], turn: [0, 0, Math.PI / 4] });
  m.ball(0.13, 0x171b2b, { at: [x, 2.48, z + 0.04], size: [1, 1, 0.3] }, 7, 5);
  m.box(0.2, 0.26, 0.04, 0x171b2b, { at: [x, 2.23, z + 0.04] });
  m.box(0.34, 0.06, 0.04, 0x171b2b, { at: [x + 0.12, 2.3, z + 0.04] });
}

function towers(m, rng, { near, z0, z1, low, high, tones, lit = null, count = 16 }) {
  for (let i = 0; i < count; i++) {
    const w = rng.range(4, 9), h = rng.range(low, high), x = (i % 2 ? 1 : -1) * rng.range(near, near + 46), z = -rng.range(z0, z1);
    m.box(w, h, w, rng.pick(tones), { at: [x, h / 2 - 9, z] });
    if (!lit) continue;
    for (let k = 0; k < 7; k++) m.box(rng.range(0.6, 1.6), 0.5, 0.1, rng.pick(lit), { at: [x + rng.range(-w / 3, w / 3), rng.range(1, Math.max(2, h - 10)), z + w / 2], ...glow });
  }
}

const DESIGNS = [
  { // Harbour crossing
    zenith: 0x2f94e6, fog: 0xc4eaf6, light: [1.1, 1.06, 0.98], shade: [0.52, 0.6, 0.82], road: 'asphalt',
    water: { deep: 0x0b7ba6, shallow: 0x2fc3cb, level: -9 },
    roadside(m, rng) {
      const steel = 0x6f8499, pale = 0xdfe4ea;
      for (const s of [-1, 1]) {
        m.box(0.3, 0.3, CHUNK, pale, { at: [s * 4.15, 0.05, -CHUNK / 2] });
        m.box(1.5, 0.16, CHUNK, 0xaeb8c6, { at: [s * 5.05, 0.02, -CHUNK / 2] });
        m.box(0.35, 0.9, CHUNK, steel, { at: [s * 5.95, -0.4, -CHUNK / 2] });
        for (const y of [0.55, 0.95]) m.box(0.07, 0.07, CHUNK, 0x8fa2b5, { at: [s * 5.7, y, -CHUNK / 2] });
        for (let z = 1; z < CHUNK; z += 2) m.box(0.09, 1, 0.09, 0x8fa2b5, { at: [s * 5.7, 0.5, -z] });
        for (let z = 5; z < CHUNK; z += 10) {
          m.box(0.34, 17, 0.34, steel, { at: [s * 6.3, 8.2, -z] });
          m.box(0.5, 0.5, 0.7, 0x5b6e82, { at: [s * 6.3, 0.2, -z] });
        }
        lampPost(m, s * 5.5, -20, 0xfff3c4);
      }
      m.box(13, 0.6, CHUNK, 0x54677b, { at: [0, -0.62, -CHUNK / 2] });
      for (const [x, z] of spots(rng, 4, 16, 44)) {                // yachts
        m.box(1, 0.6, 3.2, 0xffffff, { at: [x, -8.6, z] });
        m.cone(1.3, 5, rng.pick([0xffffff, 0xffe9d2, 0xff7a59]), { at: [x, -5.6, z], size: [0.18, 1, 1] }, 4);
      }
    },
    horizon(m, rng) {
      // The great arch we are crossing under, its stone towers, and a city beyond.
      const from = -46, span = 104, steps = 26;
      const rise = t => Math.sin(t * Math.PI);
      for (const s of [-1, 1]) {
        const x = s * 9.5;
        for (const [height, thick] of [[37, 1.0], [30, 0.7]]) {
          for (let i = 0; i < steps; i++) {
            const a = i / steps, b = (i + 1) / steps;
            const ya = rise(a) * height, yb = rise(b) * height, dz = span / steps;
            m.box(thick, thick, Math.hypot(yb - ya, dz) + 0.4, 0x6d879e, { at: [x, (ya + yb) / 2 - 1, from - (a + b) / 2 * span], turn: [Math.atan2(yb - ya, dz), 0, 0] });
          }
        }
        for (let i = 1; i < steps; i++) {
          const t = i / steps, y = rise(t), z = from - t * span;
          m.box(0.4, y * 7 + 0.3, 0.4, 0x7b95ab, { at: [x, y * 33.5 - 1, z] });
          m.box(0.22, y * 30, 0.22, 0x86a0b5, { at: [x, y * 15 - 1, z] });
        }
        const z = from - span - 4;
        m.box(6, 40, 7, 0xdcc9a6, { at: [s * 12.6, 2, z] });
        m.box(6.8, 2, 7.8, 0xc9b592, { at: [s * 12.6, 22.4, z] });
        m.box(5, 2.4, 6, 0xdcc9a6, { at: [s * 12.6, 24.4, z] });
      }
      towers(m, rng, { near: 20, z0: 165, z1: 195, low: 22, high: 62, tones: [0x7fa9c2, 0x6f9dba, 0x8fb8cd], count: 22 });
    },
  },
  { // Red highway
    zenith: 0x4c8fe0, fog: 0xffdcae, sunTint: 0xffd9b0, light: [1.16, 1.0, 0.82], shade: [0.6, 0.46, 0.62], road: 'dusty',
    shadow: [0.22, 0.06, 0.12, 0.36], ground: 0xcf5a2c, ground2: 0xdf7a40,
    roadside(m, rng, variant) {
      for (const s of [-1, 1]) {
        m.box(0.7, 0.1, CHUNK, 0xb9512c, { at: [s * 4.3, 0, -CHUNK / 2] });
        for (let z = 4; z < CHUNK; z += 8) {
          m.box(0.13, 1, 0.13, 0xffffff, { at: [s * 4.7, 0.5, -z] });
          m.box(0.15, 0.15, 0.15, 0xe5352b, { at: [s * 4.7, 0.85, -z] });
        }
        for (let z = 2; z < CHUNK; z += 4) m.box(0.12, 1.3, 0.12, 0x7a5a45, { at: [s * 9.2, 0.6, -z] });
        for (const y of [0.5, 0.95]) m.box(0.03, 0.03, CHUNK, 0x9b8576, { at: [s * 9.2, y, -CHUNK / 2] });
      }
      for (const [x, z] of spots(rng, 26, 5.6, 26)) {              // spinifex
        const r = rng.range(0.35, 0.75);
        m.ball(r, rng.pick([0xc9b65a, 0xb5a94e, 0x9fa04a]), { at: [x, r * 0.35, z], size: [1.1, 0.7, 1.1] }, 6, 4);
      }
      for (const [x, z] of spots(rng, 7, 6.5, 22)) {               // termite mounds
        const h = rng.range(0.9, 2.2);
        m.cone(h * 0.32, h, 0xb0492a, { at: [x, h / 2 - 0.1, z], turn: [0, 0, rng.range(-0.1, 0.1)] }, 7);
        m.cone(h * 0.2, h * 0.6, 0xbd5533, { at: [x + h * 0.25, h * 0.28, z + 0.2] }, 6);
      }
      for (const [x, z] of spots(rng, 4, 8, 17)) gumTree(m, x, z, rng.range(1, 1.5), rng);
      if (variant) yellowSign(m, 5.5, -26);
      else {                                                       // wind pump and tank
        for (const [dx, dz] of [[-0.7, -0.7], [0.7, -0.7], [-0.7, 0.7], [0.7, 0.7]]) m.box(0.1, 6, 0.1, 0x8d98a8, { at: [-12 + dx * 0.6, 3, -18 + dz * 0.6], turn: [dz * 0.09, 0, -dx * 0.09] });
        for (let i = 0; i < 10; i++) m.box(0.34, 1.3, 0.05, 0xdfe6ee, { at: [-12 + Math.sin(i * 0.628) * 0.9, 6.2 + Math.cos(i * 0.628) * 0.9, -17.8], turn: [0, 0, -i * 0.628] });
        m.tube(1.3, 1.3, 1.6, 0xb7c0cb, { at: [-14.5, 0.8, -20] }, 12);
      }
    },
    horizon(m, rng) {
      for (let i = 0; i < 9; i++) {
        const w = rng.range(14, 34), h = rng.range(5, 13), x = -78 + i * 20;
        m.tube(w * 0.42, w * 0.55, h, 0xd98a63, { at: [x, h / 2, -112 - rng.range(0, 12)], size: [1, 1, 0.4] }, 8);
      }
    },
  },
  { // High country
    zenith: 0x5aa9ec, fog: 0xe3f0fa, light: [1.08, 1.07, 1.05], shade: [0.58, 0.68, 0.95], road: 'snowy',
    shadow: [0.1, 0.2, 0.45, 0.3], ground: 0xeef5fb, ground2: 0xdbe8f5,
    weather: { count: 260, size: [0.09, 0.09], fall: 1.7, drift: 0.7, tint: 0xffffff, alpha: 0.9 },
    roadside(m, rng, variant) {
      for (const s of [-1, 1]) {
        for (let z = 0; z < CHUNK; z += 2.4) {
          const r = rng.range(0.55, 0.85);
          m.ball(r, 0xf6fafe, { at: [s * (4.75 + rng.range(0, 0.25)), 0, -z], size: [1.1, 0.8, 1.9] }, 8, 5);
        }
        for (let z = 5; z < CHUNK; z += 10) {                      // snow poles
          m.tube(0.05, 0.05, 2.5, 0xff7a1a, { at: [s * 5.3, 1.2, -z] }, 5);
          m.tube(0.055, 0.055, 0.35, 0xf2ffd0, { at: [s * 5.3, 2.2, -z] }, 5);
        }
      }
      for (const [x, z] of spots(rng, 13, 7, 26)) pine(m, x, z, rng.range(0.9, 1.7));
      for (const [x, z] of spots(rng, 6, 6.4, 20)) {
        const r = rng.range(0.5, 1.1);
        m.ball(r, 0x7f8da3, { at: [x, r * 0.3, z], size: [1.2, 0.8, 1] }, 6, 4);
        m.ball(r * 0.86, 0xf9fcff, { at: [x, r * 0.62, z], size: [1.15, 0.55, 0.95] }, 6, 4);
      }
      if (variant) {                                               // a ski hut
        m.box(4.4, 2.4, 3.6, 0x8a4a32, { at: [11, 1.2, -16] });
        m.box(1.0, 0.8, 0.1, 0xffd98a, { at: [10.2, 1.4, -14.15], ...glow });
        for (const s of [-1, 1]) m.box(3.0, 0.3, 4.2, 0xfafdff, { at: [11 + s * 1.2, 3.05, -16], turn: [0, 0, -s * 0.62] });
        m.box(0.6, 1.4, 0.6, 0x5d6779, { at: [12.2, 3.6, -16.6] });
      }
    },
    horizon(m, rng) {
      for (let i = 0; i < 11; i++) {
        const h = rng.range(16, 34), x = -90 + i * 18;
        m.cone(h * 0.95, h, 0xa9c2dc, { at: [x, h / 2 - 3, -118] }, 5);
        m.cone(h * 0.46, h * 0.48, 0xffffff, { at: [x, h * 0.76 - 2.8, -117.4] }, 5);
      }
    },
  },
  { // Night market
    zenith: 0x0e0a2e, fog: 0x34205f, stars: true, light: [1.0, 0.92, 1.06], shade: [0.48, 0.42, 0.8], road: 'wet',
    shadow: [0.02, 0.0, 0.1, 0.45], ground: 0x1d1838, ground2: 0x272049,
    roadside(m, rng, variant) {
      const neon = [0xff4896, 0x2fe3ff, 0xffb03c, 0x9b6bff, 0x6dff9a];
      for (const s of [-1, 1]) {
        m.box(0.35, 0.25, CHUNK, 0x4c4470, { at: [s * 4.2, 0.05, -CHUNK / 2] });
        m.box(4.6, 0.14, CHUNK, 0x2c2650, { at: [s * 6.6, 0.0, -CHUNK / 2] });
        for (let z = 3; z < CHUNK; z += 6.6) {                     // stalls
          const tone = rng.pick(neon), x = s * 6.4;
          m.box(1.5, 0.95, 3.6, 0x4b3a72, { at: [x, 0.48, -z] });
          m.box(1.6, 0.08, 3.8, 0x7a68a8, { at: [x, 0.98, -z] });
          for (const dz of [-1.7, 1.7]) m.box(0.09, 2.5, 0.09, 0x8d80b8, { at: [x - s * 0.7, 1.25, -z + dz] });
          for (let k = 0; k < 6; k++) m.box(2.0, 0.09, 0.62, k % 2 ? 0xf5eefc : tone, { at: [x, 2.5, -z - 1.6 + k * 0.64], turn: [0, 0, s * 0.24] });
          m.box(0.05, 0.12, 3.6, tone, { at: [x - s * 0.95, 2.2, -z], ...glow });
          for (let k = 0; k < 5; k++) m.ball(0.17, rng.pick([0xff8a3c, 0x9be15d, 0xffd23e, 0xff5a6e]), { at: [x + rng.range(-0.5, 0.5), 1.1, -z + rng.range(-1.5, 1.5)] }, 5, 4);
        }
        for (let z = 1.5; z < CHUNK; z += 3) {                     // lanterns
          m.ball(0.2, rng.pick([0xffb03c, 0xff6a4d, 0xffd98a]), { at: [s * 4.6, 3.4 + Math.sin(z) * 0.18, -z], size: [1, 1.15, 1], ...glow }, 7, 5);
        }
        m.box(0.03, 0.03, CHUNK, 0x6b5fa0, { at: [s * 4.6, 3.66, -CHUNK / 2] });
        for (let z = 2; z < CHUNK; z += 9) {                       // shopfronts
          const h = rng.range(6, 13);
          m.box(4, h, 8.4, rng.pick([0x2a2152, 0x33265f, 0x241d49]), { at: [s * 11, h / 2, -z - 3] });
          for (let k = 0; k < 6; k++) m.box(0.1, 0.8, 0.8, rng.pick([0xffd98a, 0x8fd6ff, 0x41336f, 0x41336f]), { at: [s * 8.98, 2.4 + (k % 3) * 1.6, -z - 1 - Math.floor(k / 3) * 3.4], ...glow });
          m.box(0.12, 0.7, rng.range(2, 4), rng.pick(neon), { at: [s * 8.95, Math.min(h - 0.8, 5.4 + variant), -z - 3], ...glow });
        }
      }
    },
    horizon(m, rng) {
      towers(m, rng, { near: 14, z0: 96, z1: 126, low: 22, high: 58, tones: [0x2a1c55, 0x241a4a, 0x33235f], lit: [0xffd98a, 0x8fd6ff, 0xff8ac0], count: 20 });
      m.ball(6, 0xfff1d0, { at: [-22, 52, -138], ...glow }, 16, 12);
    },
  },
  { // Storm jetty
    zenith: 0x233746, fog: 0x7f9ea6, light: [0.95, 1.0, 1.04], shade: [0.46, 0.55, 0.7], road: 'planks', storm: true,
    shadow: [0.02, 0.05, 0.1, 0.34], water: { deep: 0x123640, shallow: 0x3a6d72, level: -3.4, chop: 1.5 },
    weather: { count: 320, size: [0.035, 1.15], fall: 24, drift: -3.2, tint: 0xd7ecf4, alpha: 0.42 },
    roadside(m, rng, variant) {
      m.box(8.7, 0.4, CHUNK, 0x43382f, { at: [0, -0.26, -CHUNK / 2] });
      for (const s of [-1, 1]) {
        m.box(0.34, 0.3, CHUNK, 0x54463b, { at: [s * 4.2, 0.12, -CHUNK / 2] });
        for (let z = 2.5; z < CHUNK; z += 5) {
          m.tube(0.24, 0.27, 5.4, 0x5a4a3d, { at: [s * 4.7, -1.4, -z] }, 8);
          m.tube(0.27, 0.27, 0.14, 0xe9eef0, { at: [s * 4.7, 1.34, -z] }, 8);
          for (let k = 0; k < 4; k++) m.box(0.05, 0.05, 1.32, 0xc9b48a, { at: [s * 4.7, 0.98 - Math.sin(((k + 0.5) / 4) * Math.PI) * 0.36, -z - 0.62 - k * 1.25] });
        }
        for (let z = 10; z < CHUNK; z += 20) lampPost(m, s * 4.75, -z, 0xffd98a, 4.2, 0x2b3a44);
      }
      for (const z of [12, 31]) {                                  // life rings, crab pots, crates
        const s = rng.side();
        m.box(0.9, 0.7, 0.9, 0x7a5f45, { at: [s * 5.4, 0.35, -z] });
        m.tube(0.42, 0.42, 0.12, 0xff5a2c, { at: [s * 4.98, 0.8, -z + 2.5], turn: [0, 0, 1.57] }, 12);
      }
      if (variant) {                                               // a trawler riding it out
        m.box(3, 1.6, 7.5, 0xc6362c, { at: [-13, -2.6, -20], turn: [0.06, 0.2, 0.1] });
        m.box(2.2, 1.9, 2.4, 0xf2f2ec, { at: [-13, -0.9, -21.6], turn: [0.06, 0.2, 0.1] });
        m.tube(0.07, 0.07, 6, 0x2b3a44, { at: [-13.2, 1.6, -18.4], turn: [0.06, 0, 0.1] }, 5);
      }
    },
    horizon(m) {
      m.ball(12, 0x3d5a63, { at: [24, -5, -112], size: [1.8, 0.6, 1] }, 10, 6);
      m.tube(1.6, 2.4, 17, 0xf2f2ec, { at: [24, 9, -110] }, 12);
      m.tube(1.95, 2.1, 3.4, 0xe5352b, { at: [24, 8, -110] }, 12);
      m.tube(2.2, 2.2, 0.5, 0x2b3a44, { at: [24, 17.6, -110] }, 12);
      m.tube(1.3, 1.3, 2, 0xffe9a0, { at: [24, 18.8, -110], ...glow }, 10);
      m.cone(1.9, 1.6, 0xe5352b, { at: [24, 20.6, -110] }, 12);
    },
  },
];
