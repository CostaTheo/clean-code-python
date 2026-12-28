// Shared building blocks for the 3D view: one light, one fog, a tiny modelling
// kit, and the instanced crowd that draws hundreds of animated bodies per call.

import * as THREE from '../../vendor/three.module.min.js';

// Colours are authored as they appear on screen, so three.js should not convert them.
THREE.ColorManagement.enabled = false;
export { THREE };

// Every material reads these, so a change of scenery is a change of a few values.
export const world = {
  uSun: { value: new THREE.Vector3(-0.42, 0.78, 0.46).normalize() },
  uLight: { value: new THREE.Color(1.08, 1.05, 0.98) },
  uShade: { value: new THREE.Color(0.52, 0.58, 0.78) },
  uFog: { value: new THREE.Color(0xbfe6f2) },
  uFogRange: { value: new THREE.Vector2(34, 74) },
  uShadow: { value: new THREE.Vector4(0.05, 0.08, 0.2, 0.34) },
  uTime: { value: 0 },
};

export const LIGHT = /* glsl */`
  uniform vec3 uSun, uLight, uShade, uFog;
  uniform vec2 uFogRange;
  uniform vec4 uShadow;
  uniform float uTime;
  vec3 lit(vec3 base, vec3 n) {
    float d = dot(n, uSun) * 0.5 + 0.5;
    d = d * d * (3.0 - 2.0 * d);
    return base * (mix(uShade, uLight, d) + 0.10 * max(n.y, 0.0));
  }
  float fogAt(vec3 w) { return smoothstep(uFogRange.x, uFogRange.y, distance(w, cameraPosition)); }
`;

const scratch = {
  m: new THREE.Matrix4(), q: new THREE.Quaternion(), e: new THREE.Euler(),
  p: new THREE.Vector3(), s: new THREE.Vector3(), v: new THREE.Vector3(), nm: new THREE.Matrix3(), c: new THREE.Color(),
};

// Limbs understood by the crowd shader.
export const PART = { body: 0, legL: 1, legR: 2, armL: 3, armR: 4, head: 5, hat: 6 };
// Which instance colour a surface takes: its own, the clothing tint or the skin tint.
export const TINT = { own: 0, cloth: 1, skin: 2, glow: 3 };

export class Model {
  constructor() { this.pos = []; this.nor = []; this.col = []; this.part = []; this.idx = []; }

  add(geo, colour, { at = [0, 0, 0], turn = [0, 0, 0], size = [1, 1, 1], part = 0, pivot = 0, tint = 0 } = {}) {
    const { m, q, e, p, s, v, nm, c } = scratch;
    m.compose(p.set(...at), q.setFromEuler(e.set(...turn)), s.set(...size));
    nm.getNormalMatrix(m);
    c.set(colour);
    const base = this.pos.length / 3;
    const gp = geo.attributes.position, gn = geo.attributes.normal;
    for (let i = 0; i < gp.count; i++) {
      v.fromBufferAttribute(gp, i).applyMatrix4(m);
      this.pos.push(v.x, v.y, v.z);
      v.fromBufferAttribute(gn, i).applyMatrix3(nm).normalize();
      this.nor.push(v.x, v.y, v.z);
      this.col.push(c.r, c.g, c.b);
      this.part.push(part, pivot, tint);
    }
    if (geo.index) for (let i = 0; i < geo.index.count; i++) this.idx.push(base + geo.index.getX(i));
    else for (let i = 0; i < gp.count; i++) this.idx.push(base + i);
    return this;
  }

  // A long one is cut into lengths. One slab that runs from far ahead to right behind the
  // camera trips up some software renderers, and its fog would only be worked out at the ends.
  box(w, h, d, colour, opts) {
    return this.add(cached(`b${w},${h},${d}`, () => new THREE.BoxGeometry(w, h, d, 1, 1, Math.ceil(d / 10))), colour, opts);
  }
  tube(top, bottom, h, colour, opts, seg = 7) {
    return this.add(cached(`t${top},${bottom},${h},${seg}`, () => new THREE.CylinderGeometry(top, bottom, h, seg)), colour, opts);
  }
  ball(r, colour, opts, seg = 8, rings = 6) {
    return this.add(cached(`s${r},${seg},${rings}`, () => new THREE.SphereGeometry(r, seg, rings)), colour, opts);
  }
  dome(r, colour, opts, seg = 8) {
    return this.add(cached(`d${r},${seg}`, () => new THREE.SphereGeometry(r, seg, 3, 0, Math.PI * 2, 0, Math.PI * 0.55)), colour, opts);
  }
  pill(r, len, colour, opts, seg = 6) {
    return this.add(cached(`c${r},${len},${seg}`, () => new THREE.CapsuleGeometry(r, len, 2, seg)), colour, opts);
  }
  cone(r, h, colour, opts, seg = 7) {
    return this.add(cached(`k${r},${h},${seg}`, () => new THREE.ConeGeometry(r, h, seg)), colour, opts);
  }

  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nor, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.setAttribute('part', new THREE.Float32BufferAttribute(this.part, 3));
    g.setIndex(this.idx);
    return g;
  }
}

const geoCache = new Map();
function cached(key, make) {
  if (!geoCache.has(key)) geoCache.set(key, make());
  return geoCache.get(key);
}

// --- Instanced crowd ----------------------------------------------------------

const BODY_VERTEX = /* glsl */`
  attribute vec3 color, part;
  attribute vec4 iPos;    // x, y, z, heading
  attribute vec4 iAnim;   // stride phase, stride size, arm lift, pitch
  attribute vec4 iMisc;   // scale, hat, flash, squash
  attribute vec3 iCloth, iSkin;
  varying vec3 vCol;
  varying float vFog;
  ${LIGHT}
  void main() {
    vec3 p = position, n = normal;
    float s = sin(iAnim.x), c = cos(iAnim.x), k = part.x, a = 0.0;
    if (k > 0.5 && k < 1.5) a = s * iAnim.y;
    else if (k > 1.5 && k < 2.5) a = -s * iAnim.y;
    else if (k > 2.5 && k < 3.5) a = -s * iAnim.y * 0.3 - iAnim.z;
    else if (k > 3.5 && k < 4.5) a = s * iAnim.y * 0.3 - iAnim.z;
    else if (k > 4.5 && k < 5.5) a = c * 0.07;
    if (a != 0.0) {
      float ca = cos(a), sa = sin(a);
      p.y -= part.y;
      p.yz = vec2(p.y * ca - p.z * sa, p.y * sa + p.z * ca);
      p.y += part.y;
      n.yz = vec2(n.y * ca - n.z * sa, n.y * sa + n.z * ca);
    }
    if (k > 5.5) p = mix(vec3(0.0, part.y, 0.0), p, iMisc.y);
    float roll = c * 0.07 * iAnim.y, cr = cos(roll), sr = sin(roll);
    p.xy = vec2(p.x * cr - p.y * sr, p.x * sr + p.y * cr);
    p.y += abs(c) * 0.07 * iAnim.y;
    p.y *= iMisc.w;
    p.xz *= 2.0 - iMisc.w;
    float low = p.y;
    float cp = cos(iAnim.w), sp = sin(iAnim.w);
    p.yz = vec2(p.y * cp - p.z * sp, p.y * sp + p.z * cp);
    n.yz = vec2(n.y * cp - n.z * sp, n.y * sp + n.z * cp);
    float ch = cos(iPos.w), sh = sin(iPos.w);
    p.xz = vec2(p.x * ch + p.z * sh, -p.x * sh + p.z * ch);
    n.xz = vec2(n.x * ch + n.z * sh, -n.x * sh + n.z * ch);
    vec3 w = p * iMisc.x + iPos.xyz;
    #ifdef SHADOW
      w.xz -= uSun.xz / uSun.y * max(w.y, 0.0);
      w.y = 0.03;
      vFog = 1.0 - fogAt(w);
      vCol = vec3(0.0);
    #else
      vec3 base = part.z < 0.5 ? color : part.z < 1.5 ? color * iCloth : part.z < 2.5 ? color * iSkin : color;
      vCol = part.z > 2.5 ? base : lit(base, n) * mix(0.72, 1.0, smoothstep(0.0, 0.55, low));
      vCol = mix(vCol, vec3(1.0, 0.97, 0.9), clamp(iMisc.z, 0.0, 1.0) * 0.75);
      vFog = fogAt(w);
    #endif
    gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
  }
`;
const BODY_FRAGMENT = /* glsl */`
  varying vec3 vCol; varying float vFog;
  uniform vec3 uFog;
  void main() { gl_FragColor = vec4(mix(vCol, uFog, vFog), 1.0); }
`;
const SHADOW_FRAGMENT = /* glsl */`
  varying vec3 vCol; varying float vFog;
  uniform vec4 uShadow;
  void main() { gl_FragColor = vec4(uShadow.rgb, uShadow.a * vFog); }
`;

// Overlapping shadows must not darken twice, so each pixel is only painted once.
export const flatShadow = {
  transparent: true, depthWrite: false,
  stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp,
};

const bodyMaterial = new THREE.ShaderMaterial({ uniforms: world, vertexShader: BODY_VERTEX, fragmentShader: BODY_FRAGMENT });
const bodyShadow = new THREE.ShaderMaterial({
  uniforms: world, defines: { SHADOW: 1 }, vertexShader: BODY_VERTEX, fragmentShader: SHADOW_FRAGMENT, ...flatShadow,
});

const FIELDS = [['iPos', 4], ['iAnim', 4], ['iMisc', 4], ['iCloth', 3], ['iSkin', 3]];
const STRIDE = 18;

export class Crowd {
  constructor(scene, geometry, max, outline = geometry) {
    this.max = max;
    this.count = 0;
    this.data = new Float32Array(max * STRIDE);
    this.buffer = new THREE.InstancedInterleavedBuffer(this.data, STRIDE, 1);
    this.buffer.setUsage(THREE.DynamicDrawUsage);
    this.scene = scene;
    this.skins = [];
    this.dress(geometry, outline);
  }

  // Several geometries (a body and the gun it carries) can share one set of poses.
  // The outline is what casts the shadow: a simpler shape will do, or null for none.
  dress(geometry, outline = geometry) {
    const skin = { meshes: [this.mesh(geometry, bodyMaterial)], off: false };
    if (outline) {
      const shadow = this.mesh(outline, bodyShadow);
      shadow.renderOrder = 1;
      skin.meshes.push(shadow);
    }
    this.skins.push(skin);
    return skin;
  }

  mesh(geometry, material) {
    const g = new THREE.InstancedBufferGeometry();
    g.index = geometry.index;
    for (const name of ['position', 'normal', 'color', 'part']) g.setAttribute(name, geometry.attributes[name]);
    let offset = 0;
    for (const [name, size] of FIELDS) {
      g.setAttribute(name, new THREE.InterleavedBufferAttribute(this.buffer, size, offset));
      offset += size;
    }
    const mesh = new THREE.Mesh(g, material);
    mesh.frustumCulled = false;
    this.scene.add(mesh);
    return mesh;
  }

  begin() { this.count = 0; }

  put(x, y, z, heading, phase, stride, arms, pitch, scale, hat, flash, squash, cloth, skin) {
    if (this.count >= this.max) return;
    const d = this.data, o = this.count++ * STRIDE;
    d[o] = x; d[o + 1] = y; d[o + 2] = z; d[o + 3] = heading;
    d[o + 4] = phase; d[o + 5] = stride; d[o + 6] = arms; d[o + 7] = pitch;
    d[o + 8] = scale; d[o + 9] = hat; d[o + 10] = flash; d[o + 11] = squash;
    d[o + 12] = cloth.r; d[o + 13] = cloth.g; d[o + 14] = cloth.b;
    d[o + 15] = skin.r; d[o + 16] = skin.g; d[o + 17] = skin.b;
  }

  end() {
    this.buffer.clearUpdateRanges();
    this.buffer.addUpdateRange(0, this.count * STRIDE);
    this.buffer.needsUpdate = true;
    for (const { meshes, off } of this.skins) {
      for (const mesh of meshes) {
        mesh.geometry.instanceCount = this.count;
        mesh.visible = this.count > 0 && !off;
      }
    }
  }
}

// --- Plain lit meshes (scenery and props) ---------------------------------------

const PROP_VERTEX = /* glsl */`
  attribute vec3 color, part;
  varying vec3 vCol; varying float vFog;
  ${LIGHT}
  void main() {
    vec4 w = modelMatrix * vec4(position, 1.0);
    #ifdef SHADOW
      float high = max(w.y, 0.0);
      w.xz -= uSun.xz / uSun.y * high;
      w.y = 0.025;
      vFog = 1.0 - fogAt(w.xyz);
      vCol = vec3(0.0);
    #else
      vec3 n = normalize(mat3(modelMatrix) * normal);
      vCol = part.z > 2.5 ? color : lit(color, n);
      vFog = fogAt(w.xyz);
      #ifdef FARAWAY
        vFog = min(vFog, 0.8);      // the skyline fades but never quite vanishes
      #endif
    #endif
    gl_Position = projectionMatrix * viewMatrix * w;
  }
`;
export const horizonMaterial = new THREE.ShaderMaterial({
  uniforms: world, defines: { FARAWAY: 1 }, vertexShader: PROP_VERTEX, fragmentShader: BODY_FRAGMENT,
});
export const propMaterial = new THREE.ShaderMaterial({ uniforms: world, vertexShader: PROP_VERTEX, fragmentShader: BODY_FRAGMENT });
export const propShadow = new THREE.ShaderMaterial({
  uniforms: world, defines: { SHADOW: 1 }, vertexShader: PROP_VERTEX, fragmentShader: SHADOW_FRAGMENT, ...flatShadow,
});

export const colour = hex => new THREE.Color(hex);
