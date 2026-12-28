// Instanced quads: tracer fire, smoke, ground markings, gate glass and numbers.
// Each class owns one draw call and is refilled every frame.

import { LIGHT, THREE, world } from './kit.js';

class Quads {
  constructor(scene, { max, fields, vertex, fragment, uniforms = {}, order = 5, blending = THREE.NormalBlending, depthTest = true }) {
    this.max = max;
    this.count = 0;
    this.stride = fields.reduce((sum, [, size]) => sum + size, 0);
    this.data = new Float32Array(max * this.stride);
    this.buffer = new THREE.InstancedInterleavedBuffer(this.data, this.stride, 1);
    this.buffer.setUsage(THREE.DynamicDrawUsage);
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    let offset = 0;
    for (const [name, size] of fields) {
      g.setAttribute(name, new THREE.InterleavedBufferAttribute(this.buffer, size, offset));
      offset += size;
    }
    g.instanceCount = 0;
    this.geometry = g;
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: { ...world, ...uniforms }, vertexShader: vertex, fragmentShader: fragment,
      transparent: true, depthWrite: false, depthTest, blending, side: THREE.DoubleSide,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = order;
    scene.add(this.mesh);
  }
  begin() { this.count = 0; }
  put(...values) {
    if (this.count >= this.max) return;
    this.data.set(values, this.count++ * this.stride);
  }
  end() {
    this.buffer.clearUpdateRanges();
    this.buffer.addUpdateRange(0, this.count * this.stride);
    this.buffer.needsUpdate = true;
    this.geometry.instanceCount = this.count;
    this.mesh.visible = this.count > 0;
  }
}

// Streaks of light lying flat above the road. put(x, y, z, slant, length, width, r, g, b, a)
export class Tracers extends Quads {
  constructor(scene) {
    super(scene, {
      max: 1100, order: 8, blending: THREE.AdditiveBlending,
      fields: [['iPos', 3], ['iShape', 3], ['iCol', 4]],
      vertex: `
        attribute vec3 iPos, iShape; attribute vec4 iCol;
        varying vec2 vUv; varying vec4 vCol;
        void main() {
          vUv = position.xy + 0.5;
          vec3 w = iPos;
          w.x += position.x * iShape.z - iShape.x * (1.0 - vUv.y) * iShape.y;
          w.z += (1.0 - vUv.y) * iShape.y;
          vCol = iCol;
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
        }`,
      fragment: `
        varying vec2 vUv; varying vec4 vCol;
        void main() {
          float side = 1.0 - abs(vUv.x - 0.5) * 2.0;
          float a = vUv.y * vUv.y * smoothstep(0.0, 0.7, side);
          gl_FragColor = vec4(mix(vCol.rgb, vec3(1.0), a * side * 0.6) * a * vCol.a * 1.25, 1.0);
        }`,
    });
  }
}

// Soft round sprites. put(x, y, z, size, r, g, b, a)
export class Puffs extends Quads {
  constructor(scene, { glow = false, max = 420 } = {}) {
    super(scene, {
      max, order: glow ? 9 : 7, blending: glow ? THREE.AdditiveBlending : THREE.NormalBlending,
      fields: [['iPos', 4], ['iCol', 4]],
      vertex: `
        attribute vec4 iPos, iCol; varying vec2 vUv; varying vec4 vCol;
        void main() {
          vUv = position.xy * 2.0; vCol = iCol;
          vec4 v = viewMatrix * vec4(iPos.xyz, 1.0);
          v.xy += position.xy * iPos.w;
          gl_Position = projectionMatrix * v;
        }`,
      fragment: glow ? `
        varying vec2 vUv; varying vec4 vCol;
        void main() { float d = 1.0 - length(vUv); if (d <= 0.0) discard; gl_FragColor = vec4(vCol.rgb * vCol.a * d * d * 1.6, 1.0); }` : `
        varying vec2 vUv; varying vec4 vCol;
        void main() { float d = 1.0 - length(vUv); if (d <= 0.0) discard; gl_FragColor = vec4(vCol.rgb + (vUv.y * 0.12), vCol.a * smoothstep(0.0, 0.45, d)); }`,
    });
  }
}

// Markings painted on the road. put(x, z, halfW, halfD, shape, progress, r, g, b, a)
export const DECAL = { zone: 0, lane: 1, ring: 2, splat: 3, glow: 4, groove: 5 };
export class Decals extends Quads {
  constructor(scene) {
    super(scene, {
      max: 180, order: 2,
      fields: [['iPos', 4], ['iInfo', 2], ['iCol', 4]],
      vertex: `
        attribute vec4 iPos, iCol; attribute vec2 iInfo;
        varying vec2 vUv, vInfo, vHalf; varying vec4 vCol;
        void main() {
          vUv = position.xy * 2.0; vInfo = iInfo; vCol = iCol; vHalf = iPos.zw;
          vec3 w = vec3(iPos.x + position.x * 2.0 * iPos.z, 0.04, iPos.y + position.y * 2.0 * iPos.w);
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
        }`,
      fragment: `
        uniform float uTime;
        varying vec2 vUv, vInfo, vHalf; varying vec4 vCol;
        void main() {
          float a = 0.0, d = length(vUv);
          float t = vInfo.y;
          vec3 c = vCol.rgb;
          if (vInfo.x < 0.5) {
            if (d > 1.0) discard;
            float rim = smoothstep(0.84, 0.9, d);
            float fill = 1.0 - step(t, d);
            float hatch = step(0.5, fract((vUv.x + vUv.y) * vHalf.x * 1.4 - uTime * 0.8));
            a = max(rim, max(fill * 0.62, 0.2 + hatch * 0.12));
            c = mix(c, vec3(1.0, 0.86, 0.8), rim * 0.55);
          } else if (vInfo.x < 1.5) {
            float edge = smoothstep(0.93, 0.96, abs(vUv.x));
            float wave = fract((vUv.y * vHalf.y - abs(vUv.x) * vHalf.x * 0.8) * 0.36 - uTime * 1.6);
            a = max(edge, 0.24 + 0.3 * step(0.55, wave) + t * 0.22);
          } else if (vInfo.x < 2.5) {
            float r = t, w = 0.22 * (1.0 - t) + 0.02;
            a = smoothstep(r - w, r, d) * (1.0 - smoothstep(r, r + 0.03, d)) * (1.0 - t);
          } else if (vInfo.x < 3.5) {
            // A puddle: one lopsided blob with a couple of drips thrown off it.
            float s1 = vHalf.x * 41.0, s2 = vHalf.y * 67.0;
            float ang = atan(vUv.y, vUv.x);
            float edge = 0.56 + 0.07 * sin(ang * 3.0 + s1) + 0.05 * sin(ang * 5.0 + s2);
            vec2 d1 = vec2(sin(s1), cos(s1)) * 0.76, d2 = vec2(cos(s2), sin(s2)) * 0.82;
            float drip = min(length(vUv - d1) - 0.13, length(vUv - d2) - 0.09);
            float body = min(d - edge, drip);
            a = (1.0 - smoothstep(-0.03, 0.02, body)) * (1.0 - t);
            c *= 0.82 + 0.4 * smoothstep(-0.12, -0.3, body);
          } else if (vInfo.x < 4.5) {
            a = pow(max(0.0, 1.0 - d), 1.6);
          } else {
            a = 1.0 - smoothstep(0.8, 1.0, abs(vUv.y));
          }
          if (a < 0.01) discard;
          gl_FragColor = vec4(c, a * vCol.a);
        }`,
    });
  }
}

// Gate glass. put(x, z, width, charge, pulse, flags, r, g, b, a)
export class Panels extends Quads {
  constructor(scene) {
    super(scene, {
      max: 40, order: 6,
      fields: [['iPos', 3], ['iInfo', 3], ['iCol', 4]],
      vertex: `
        attribute vec3 iPos, iInfo; attribute vec4 iCol;
        varying vec2 vUv; varying vec3 vInfo; varying vec4 vCol; varying float vWide, vFog;
        ${LIGHT}
        void main() {
          vUv = position.xy + 0.5; vInfo = iInfo; vCol = iCol; vWide = iPos.z;
          vec3 w = vec3(iPos.x + position.x * (iPos.z - 0.3), 0.12 + vUv.y * 2.3, iPos.y);
          vFog = fogAt(w);
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
        }`,
      fragment: `
        uniform float uTime; uniform vec3 uFog;
        varying vec2 vUv; varying vec3 vInfo; varying vec4 vCol; varying float vWide, vFog;
        void main() {
          vec3 c = vCol.rgb;
          float edge = 1.0 - min(min(vUv.x, 1.0 - vUv.x) * vWide, min(vUv.y, 1.0 - vUv.y) * 2.3) * 9.0;
          edge = clamp(edge, 0.0, 1.0);
          float sheen = smoothstep(0.9, 1.0, sin((vUv.x * vWide + vUv.y * 1.4) * 1.1 - uTime * 1.8));
          float a = 0.50 + 0.16 * vUv.y + sheen * 0.12;
          c = mix(c, vec3(1.0), edge * 0.5 + sheen * 0.18 + vInfo.y * 0.45);
          a = max(a, edge * 0.9);
          // Gates that can be shot carry a charge bar along the bottom and rising chevrons.
          if (vInfo.z > 0.5) {
            float y = vUv.y * 2.3, x = (vUv.x - 0.5) * vWide;
            float bar = step(0.12, y) * step(y, 0.34) * step(abs(x), vWide * 0.5 - 0.36);
            float full = step((x + vWide * 0.5 - 0.36) / (vWide - 0.72), vInfo.x);
            c = mix(c, mix(vec3(0.05, 0.07, 0.16), vec3(1.0, 0.9, 0.25), full), bar);
            a = max(a, bar * 0.95);
            float chev = fract(y * 1.5 - abs(x) * 0.7 - uTime * 0.9);
            c += 0.09 * step(0.6, chev) * step(0.45, y);
          }
          gl_FragColor = vec4(mix(c, uFog, vFog), a * vCol.a * (1.0 - vFog * 0.6));
        }`,
    });
  }
}

// --- Lettering ------------------------------------------------------------------

const GLYPHS = '0123456789+-×÷%ABCDEFGHIJKLMNOPQRSTUVWXYZ!. ∞';
const CELL_W = 96, CELL_H = 112, COLS = 10;

export class Lettering extends Quads {
  constructor(scene) {
    const atlas = drawAtlas();
    super(scene, {
      max: 700, order: 10,
      uniforms: { uAtlas: { value: atlas.texture } },
      fields: [['iPos', 3], ['iBox', 4], ['iUv', 2], ['iCol', 4]],
      vertex: `
        attribute vec3 iPos; attribute vec4 iBox; attribute vec2 iUv; attribute vec4 iCol;
        varying vec2 vUv; varying vec4 vCol;
        void main() {
          vUv = iUv + vec2(position.x + 0.5, position.y + 0.5) * vec2(${(1 / COLS).toFixed(6)}, ${(1 / Math.ceil(GLYPHS.length / COLS)).toFixed(6)});
          vCol = iCol;
          vec4 v = viewMatrix * vec4(iPos, 1.0);
          v.xy += iBox.xy + position.xy * iBox.zw;
          v.z += 0.35;
          gl_Position = projectionMatrix * v;
        }`,
      fragment: `
        uniform sampler2D uAtlas; varying vec2 vUv; varying vec4 vCol;
        void main() {
          vec4 t = texture2D(uAtlas, vUv);
          float a = t.a * vCol.a;
          if (a < 0.02) discard;
          gl_FragColor = vec4(mix(vec3(0.055, 0.07, 0.16), vCol.rgb, t.r), a);
        }`,
    });
    this.widths = atlas.widths;
    this.rows = Math.ceil(GLYPHS.length / COLS);
  }

  // The face may arrive after the first frame, so the atlas can be redrawn.
  redraw() {
    const atlas = drawAtlas();
    this.widths = atlas.widths;
    this.mesh.material.uniforms.uAtlas.value = atlas.texture;
  }

  write(text, x, y, z, size, r, g, b, a = 1) {
    let width = 0;
    for (const ch of text) width += this.widths[ch] || 0.5;
    let pen = (-width / 2) * size;
    for (const ch of text) {
      const i = GLYPHS.indexOf(ch), adv = (this.widths[ch] || 0.5) * size;
      if (i > 0 || ch === '0') {
        this.put(x, y, z, pen + adv / 2, 0, (size * CELL_W) / CELL_H * 1.2, size * 1.2,
          (i % COLS) / COLS, 1 - (Math.floor(i / COLS) + 1) / this.rows, r, g, b, a);
      }
      pen += adv;
    }
  }
}

function drawAtlas() {
  const rows = Math.ceil(GLYPHS.length / COLS);
  const canvas = document.createElement('canvas');
  canvas.width = CELL_W * COLS;
  canvas.height = CELL_H * rows;
  const ctx = canvas.getContext('2d');
  const size = 78;
  ctx.font = `900 ${size}px Overpass, "Arial Black", system-ui, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'alphabetic';
  ctx.lineJoin = 'round';
  const widths = {};
  [...GLYPHS].forEach((ch, i) => {
    const cx = (i % COLS + 0.5) * CELL_W, cy = Math.floor(i / COLS) * CELL_H + CELL_H * 0.76;
    ctx.save();
    ctx.translate(cx, cy);
    const lying = ch === '∞', drawn = lying ? '8' : ch;   // the typeface has no infinity sign, but it has an eight
    if (lying) { ctx.translate(-size * 0.47, -size * 0.36); ctx.rotate(Math.PI / 2); ctx.scale(1.3, 1.3); }
    ctx.lineWidth = lying ? 13 : 17;
    ctx.strokeStyle = '#000';          // red channel 0 = outline colour
    ctx.strokeText(drawn, 0, 0);
    ctx.fillStyle = '#f00';            // red channel 1 = tint colour
    ctx.fillText(drawn, 0, 0);
    ctx.restore();
    widths[ch] = ch === ' ' ? 0.3 : lying ? 1.05 : (ctx.measureText(ch).width + 3) / (CELL_H / 1.2);
  });
  const texture = new THREE.CanvasTexture(canvas);
  texture.anisotropy = 4;
  texture.generateMipmaps = true;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  return { texture, widths };
}
