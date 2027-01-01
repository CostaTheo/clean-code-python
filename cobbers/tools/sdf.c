// Tiny signed-distance-field renderer used offline to make all sprites.
// Outputs a G-buffer (material, shade, depth) that Python turns into pixel art.
#include <math.h>
#include <string.h>
typedef struct {
  int type, mat, op, polyoff, polyn;
  float k, scl, p[8], inv[12], bc[3], br;
} Prim;
typedef struct { float x, y, z; } V3;
static inline V3 v3(float x, float y, float z) { V3 v = {x, y, z}; return v; }
static inline V3 add(V3 a, V3 b) { return v3(a.x+b.x, a.y+b.y, a.z+b.z); }
static inline V3 mul(V3 a, float s) { return v3(a.x*s, a.y*s, a.z*s); }
static inline float dot(V3 a, V3 b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
static inline float len(V3 a) { return sqrtf(dot(a, a)); }
static inline V3 norm(V3 a) { float l = len(a); return l > 1e-9f ? mul(a, 1/l) : v3(0,1,0); }
static inline float fmx(float a, float b) { return a > b ? a : b; }
static inline float fmn(float a, float b) { return a < b ? a : b; }
static inline float clampf(float a, float l, float h) { return a < l ? l : a > h ? h : a; }

static float polydist(const float *v, int n, float x, float y) {
  float d = 1e18f; int s = 1;
  for (int i = 0, j = n - 1; i < n; j = i, i++) {
    float ex = v[2*j]-v[2*i], ey = v[2*j+1]-v[2*i+1], wx = x-v[2*i], wy = y-v[2*i+1];
    float t = clampf((wx*ex + wy*ey) / (ex*ex + ey*ey + 1e-12f), 0, 1);
    float bx = wx-ex*t, by = wy-ey*t, q = bx*bx + by*by;
    if (q < d) d = q;
    int c1 = y >= v[2*i+1], c2 = y < v[2*j+1], c3 = ex*wy > ey*wx;
    if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
  }
  return s * sqrtf(d);
}
static float pd(const Prim *r, const float *poly, V3 w) {
  const float *m = r->inv, *p = r->p;
  V3 q = v3(m[0]*w.x+m[1]*w.y+m[2]*w.z+m[3], m[4]*w.x+m[5]*w.y+m[6]*w.z+m[7], m[8]*w.x+m[9]*w.y+m[10]*w.z+m[11]);
  float d = 1e9f;
  switch (r->type) {
  case 0: d = len(q) - p[0]; break;
  case 1: { V3 a = v3(q.x/p[0], q.y/p[1], q.z/p[2]); V3 b = v3(a.x/p[0], a.y/p[1], a.z/p[2]);
    float k0 = len(a), k1 = len(b); d = k1 < 1e-6f ? -fmn(p[0], fmn(p[1], p[2])) : k0*(k0-1)/k1; } break;
  case 2: { float ax = fabsf(q.x)-p[0]+p[3], ay = fabsf(q.y)-p[1]+p[3], az = fabsf(q.z)-p[2]+p[3];
    d = len(v3(fmx(ax,0), fmx(ay,0), fmx(az,0))) + fmn(fmx(ax, fmx(ay, az)), 0) - p[3]; } break;
  case 3: { // round cone along +Y, height p0, radii p1 -> p2
    float h = p[0], r1 = p[1], r2 = p[2], b = (r1-r2)/h; if (b > .999f) b = .999f; if (b < -.999f) b = -.999f;
    float a = sqrtf(1-b*b), qx = sqrtf(q.x*q.x+q.z*q.z), qy = q.y, k = -qx*b + qy*a;
    if (k < 0) d = sqrtf(qx*qx+qy*qy) - r1; else if (k > a*h) d = sqrtf(qx*qx+(qy-h)*(qy-h)) - r2;
    else d = qx*a + qy*b - r1; } break;
  case 4: { // capped cone along Y centred: p0 half height, p1 bottom r, p2 top r, p3 rounding
    float h = p[0]-p[3], r1 = fmx(p[1]-p[3],0), r2 = fmx(p[2]-p[3],0), qx = sqrtf(q.x*q.x+q.z*q.z), qy = q.y;
    float k1x = r2, k1y = h, k2x = r2-r1, k2y = 2*h;
    float cax = qx - fmn(qx, qy < 0 ? r1 : r2), cay = fabsf(qy) - h;
    float t = clampf(((k1x-qx)*k2x + (k1y-qy)*k2y) / (k2x*k2x+k2y*k2y+1e-12f), 0, 1);
    float cbx = qx-k1x+k2x*t, cby = qy-k1y+k2y*t, s = (cbx < 0 && cay < 0) ? -1 : 1;
    d = s*sqrtf(fmn(cax*cax+cay*cay, cbx*cbx+cby*cby)) - p[3]; } break;
  case 5: { float a = sqrtf(q.x*q.x+q.z*q.z)-p[0]; d = sqrtf(a*a+q.y*q.y)-p[1]; } break;
  case 6: { // extruded polygon: p0 half thickness, p1 rounding, p2 edge bevel
    float e = polydist(poly + 2*r->polyoff, r->polyn, q.x, q.y) + p[1];
    float th = p[0]; if (p[2] > 0) th *= clampf(-e/p[2], 0.15f, 1);
    float z = fabsf(q.z) - th + p[1];
    d = fmn(fmx(e, z), 0) + sqrtf(fmx(e,0)*fmx(e,0) + fmx(z,0)*fmx(z,0)) - p[1]; if (p[2] > 0) d *= .7f; } break;
  }
  return d * r->scl;
}
static float scene(const Prim *pr, int n, const float *poly, V3 w, int *mat) {
  float best = 1e9f, g = 1e9f; int bm = 0, gm = 0;
  for (int i = 0; i < n; i++) {
    const Prim *r = pr + i;
    if (r->op == 0) { if (g < best) { best = g; bm = gm; } g = 1e9f; gm = r->mat; }
    V3 c = v3(w.x-r->bc[0], w.y-r->bc[1], w.z-r->bc[2]);
    float lb = len(c) - r->br;
    if (r->op <= 1 && lb > best + 1 && lb > g + r->k + 1) { if (r->op == 0) g = lb > 0 ? lb : g; continue; }
    float d = pd(r, poly, w);
    if (r->op == 0) { g = d; }
    else if (r->op == 1) { if (d < g) gm = r->mat;
      if (r->k > 0) { float h = fmx(r->k - fabsf(g-d), 0)/r->k; g = fmn(g, d) - h*h*r->k*.25f; } else g = fmn(g, d); }
    else if (r->op == 2) { if (-d > g) { g = -d; if (r->mat >= 0) gm = r->mat; } }
    else { if (d > g) g = d; }
  }
  if (g < best) { best = g; bm = gm; }
  if (mat) *mat = bm;
  return best;
}
void render(const Prim *pr, int n, const float *poly, int w, int h, int ss, float ppu, const float *R,
            float cx, float cy, const float *L, unsigned char *mo, float *so, float *zo) {
  float D = 90; int W = w*ss, H = h*ss; float inv = 1/(ppu*ss);
#define TOW(a,b,c) v3(R[0]*(a)+R[3]*(b)+R[6]*(c), R[1]*(a)+R[4]*(b)+R[7]*(c), R[2]*(a)+R[5]*(b)+R[8]*(c))
  V3 dir = TOW(0,0,-1), li = TOW(L[0],L[1],L[2]), up = TOW(0,1,0), hv = norm(add(li, TOW(0,0,1)));
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    int i = y*W+x; mo[i] = 255; so[i] = 0; zo[i] = -1e9f;
    float vx = (x+.5f)*inv - cx, vy = cy - (y+.5f)*inv; V3 o = TOW(vx, vy, D);
    float t = 0; int hit = 0, m = 0;
    for (int s = 0; s < 90 && t < 2*D; s++) { float d = scene(pr, n, poly, add(o, mul(dir, t)), 0); if (d < .02f) { hit = 1; break; } t += fmx(d*.92f, .02f); }
    if (!hit) continue;
    V3 p = add(o, mul(dir, t)); scene(pr, n, poly, p, &m); float e = .05f;
    V3 nn = norm(v3(scene(pr,n,poly,v3(p.x+e,p.y,p.z),0)-scene(pr,n,poly,v3(p.x-e,p.y,p.z),0),
                    scene(pr,n,poly,v3(p.x,p.y+e,p.z),0)-scene(pr,n,poly,v3(p.x,p.y-e,p.z),0),
                    scene(pr,n,poly,v3(p.x,p.y,p.z+e),0)-scene(pr,n,poly,v3(p.x,p.y,p.z-e),0)));
    float df = fmx(dot(nn, li), 0), sh = 1, ao = 1;
    if (df > 0) { float q = .6f; for (int s = 0; s < 18 && q < 26; s++) { float d = scene(pr,n,poly,add(p,add(mul(nn,.25f),mul(li,q))),0); sh = fmn(sh, 5*d/q); if (sh < .02f) break; q += clampf(d,.35f,3); } sh = clampf(sh,0,1); }
    for (int s = 1; s <= 3; s++) { float a = s*1.1f, d = scene(pr,n,poly,add(p,mul(nn,a)),0); ao -= (a-d)*.16f/s; } ao = clampf(ao,.35f,1);
    float sp = powf(fmx(dot(nn, hv),0), 40)*sh;
    mo[i] = m; so[i] = (.27f + .13f*dot(nn, up) + .62f*df*(.25f+.75f*sh))*ao + .45f*sp; zo[i] = D - t;
  }
}
