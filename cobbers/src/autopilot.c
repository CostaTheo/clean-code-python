// Self-playing test build: follows the guide arrow from "New game" to the credits, talking, fighting and re-kitting like a sensible player.
#ifdef AUTOPILOT
#include "world.h"
#include "gfx.h"
#include "menu.h"
#include "battle.h"
#if !GBA
#include <stdio.h>
#include <stdlib.h>
#define LOG(...) printf(__VA_ARGS__)
#else
#define LOG(...) ((void)0)
#endif
// results are left at a fixed spot so an emulator harness can read them: magic, step, frames, stuck flag, map, wins, done, money
EWRAM volatile u32 ap_report[16];
static u32 t, last_move, idle_press; static int last_step = -1, path[256], plen, pi, lmap = -1, wander; static u8 lx, ly; static u32 step_t, seed = 77;
static u32 arnd(void) { seed = seed * 1664525u + 1013904223u; return seed >> 8; }
void autopilot_begin(void) {
#if !GBA
  const char *s = getenv("AP_SEED"); if (s) seed = (u32)atoi(s) * 7919u + 1;
#endif
  ap_report[0] = 0x434F4221;
}
static int part_score(int p, int slot) { const Part *q = &parts[p]; int tn = 100 + 6 * G.tune[p]; if (slot == 3) return q->hp + q->pow + q->acc + q->wind; int k = actions[q->act].kind, v = q->pow * 30 / (4 + q->wind + q->rec); if (k >= AK_MEND) v = slot ? 30 : 46; return v + q->hp * tn / 130; }
static void kit_up(void) { // a player who fits good parts and spends scrap
  for (int i = 0; i < 3; i++) { if (G.team[i].opal == 255) continue; for (int s = 0; s < 4; s++) { int cur = G.team[i].part[s], best = cur, bs = part_score(cur, s); for (int p = s; p < N_PARTS; p += 4) { if (!G.own[p]) continue; int used = 0; for (int k = 0; k < 3; k++) if (G.team[k].opal != 255 && G.team[k].part[s] == p) used++; if (G.own[p] <= used) continue; int v = part_score(p, s); if (v > bs) { bs = v; best = p; } } G.team[i].part[s] = (u8)best; } }
  for (int pass = 0; pass < 12; pass++) { int low = 99, lp = -1; for (int i = 0; i < 3; i++) if (G.team[i].opal != 255) for (int s = 0; s < 4; s++) { int p = G.team[i].part[s]; if (G.tune[p] < low) { low = G.tune[p]; lp = p; } } if (lp < 0) break; int c = (G.tune[lp] + 1) * (2 + parts[lp].tier); if (low >= 9 || G.scrap < c) break; G.scrap = (u16)(G.scrap - c); G.tune[lp]++; }
}
static int plan(int tx, int ty) { // fills path with directions, returns 1 when a route exists; ends next to solid targets
  nav_flood(); int best = -1, g = ty * 64 + tx; static const s8 dx[4] = {0, 0, 1, -1}, dy[4] = {1, -1, 0, 0}; if (navmap[g] && navmap[g] != 16) best = g; else for (int r = 1; r <= 2 && best < 0; r++) for (int d = 0; d < 4 && best < 0; d++) { int x = tx + dx[d] * r, y = ty + dy[d] * r; if (x < 0 || y < 0 || x > 63 || y > 63) continue; if (navmap[y * 64 + x] && navmap[y * 64 + x] != 16) best = y * 64 + x; }
  if (best < 0 && navmap[g] == 16) { /* slid across: head for any stop beyond it */ for (int i = 0; i < 4096 && best < 0; i++) if (navmap[i] && navmap[i] != 16) { int f = nav_from[i]; if (((i & 63) == tx && (f & 63) == tx) || (i >> 6 == ty && f >> 6 == ty)) best = i; } }
  if (best < 0) return 0; int n = 0, c = best; while (navmap[c] != 32 && n < 255) { path[n++] = (navmap[c] & 15) - 1; c = nav_from[c]; } for (int i = 0; i < n / 2; i++) { int q = path[i]; path[i] = path[n - 1 - i]; path[n - 1 - i] = q; } plen = n; pi = 0; return 1;
}
static u8 tried[128]; static int exi = -1, exn, exm = -1;
static int explore(int *tx, int *ty, int *kd) { // no way forward: try levers, signs and people on this map, then leave by some exit
  const Map *m = &maps[G.map]; if (exm != G.map) { exm = G.map; exi = -1; for (int i = 0; i < 128; i++) tried[i] = 0; }
  if (exi >= 0 && (exn > 400 || !cond_ok(m->ents[exi].cond))) { tried[exi]++; exi = -1; }
  if (exi < 0) { nav_flood(); int best = 999, n = 0; for (int i = 0; i < m->ne; i++) { const Ent *e = m->ents + i; int w = e->type == E_WARP; if (!(w || e->type == E_SIGN || e->type == E_NPC || e->type == E_ITEM) || !cond_ok(e->cond) || (!w && e->type != E_ITEM && e->script == 0xFFFFFF)) continue; int x = e->x, y = e->y; Actor *a = e->type == E_NPC ? actor_of(i) : 0; if (e->type == E_NPC && !a) continue; if (a) { x = a->cx; y = a->cy; }
      int ok = navmap[y * 64 + x] != 0; for (int d = 0; d < 4 && !ok; d++) { static const s8 dx[4] = {0, 0, 1, -1}, dy[4] = {1, -1, 0, 0}; int nx = x + dx[d], ny = y + dy[d]; if (nx >= 0 && ny >= 0 && nx < 64 && ny < 64) ok = navmap[ny * 64 + nx] != 0; } if (!ok) continue;
      int c = tried[i] * 4 + (e->type == E_SIGN ? 0 : e->type == E_ITEM ? 0 : w ? 3 : 1); if (c < best) { best = c; n = 0; } if (c == best && arnd() % (u32)++n == 0) exi = i; }
    exn = 0; plen = pi = 0; if (exi < 0) return 0; }
  const Ent *e = m->ents + exi; *tx = e->x; *ty = e->y; *kd = e->type == E_WARP ? 2 : 1; if (e->type == E_NPC) { Actor *a = actor_of(exi); if (a) { *tx = a->cx; *ty = a->cy; } } exn++; return 1;
}
static u16 dir_key(int d) { static const u16 k[4] = {K_DOWN, K_UP, K_RIGHT, K_LEFT}; return k[d]; }
static u16 blink(u16 k) { return t & 1 ? k : 0; } // press on alternate frames
static u16 walk(void) {
  Actor *p = act; if (script_on || p->t || p->qn || fade_level) return 0;
  if (p->cx != lx || p->cy != ly || G.map != lmap) { lx = p->cx; ly = p->cy; last_move = t; if (G.map != lmap) { lmap = G.map; plen = 0; kit_up(); } }
  if (G.step != last_step) { LOG("t=%u step %d %s | map %s lv %d wins %d money %u scrap %d\n", (unsigned)frames, G.step, steps[G.step].text, maps[G.map].name, G.nopal ? G.opal[0].lv : 0, G.wins, (unsigned)G.money, G.scrap); last_step = G.step; step_t = t; plen = 0; guide_reset(); ap_report[1] = G.step; ap_report[2] = frames; ap_report[4] = G.map; ap_report[5] = G.wins; ap_report[7] = G.money; }
  if (t - step_t > 60000) { LOG("STUCK on step %d (%s) map %s at %d,%d\n", G.step, steps[G.step].text, maps[G.map].name, p->cx, p->cy); ap_report[3] = 1;
#if !GBA
    extern void ap_stop(int); ap_stop(2);
#endif
  }
  if (wander) { wander--; return dir_key((int)(arnd() >> 3) & 3); }
  int tx, ty, kd; if (!guide(&tx, &ty, &kd)) { if (steps[G.step].map == 255) { ap_report[6] = 1; LOG("DONE t=%u wins %d lv %d\n", (unsigned)frames, G.wins, G.opal[0].lv);
#if !GBA
      extern void ap_stop(int); ap_stop(0);
#endif
      return 0; } guide_reset(); if (!guide(&tx, &ty, &kd) && !explore(&tx, &ty, &kd)) { wander = 8; return 0; } }
  if (pi >= plen) { int d = -1; if (ABS(tx - p->cx) + ABS(ty - p->cy) <= 2 && kd != 2) { d = tx > p->cx ? D_RIGHT : tx < p->cx ? D_LEFT : ty > p->cy ? D_DOWN : D_UP; if (p->dir != d) return dir_key(d); idle_press++; if (exi >= 0) exn += 30; if (idle_press % 40 == 39) { wander = 6; return 0; } if (t & 1) return K_A; }
    if (!plan(tx, ty)) { wander = 10; return 0; } if (!plen) return d >= 0 ? 0 : (wander = 3, 0); }
  if (t - last_move > 90) { last_move = t; plen = 0; guide_reset(); wander = 5; return 0; }
  return (u16)(dir_key(path[pi]) | K_B);
}
u16 autopilot(void) {
  static u8 px, py; static int pm; t++; ap_report[9] = frames; ap_report[10] = ap_ui | (u32)script_on << 8 | (u32)fade_level << 16; Actor *p = act;
  switch (ap_ui) {
  case UI_TITLE: G.o_text = 2; return blink(t > 30 ? K_A : 0);
  case UI_TALK: G.o_text = 2; G.o_speed = 2; G.o_flash = 1; return blink(K_A);
  case UI_ASK: if (arnd() % 5 == 0) return blink(K_DOWN); return blink(K_A);
  case UI_BATTLE: return blink(K_A);
  case UI_LOST: LOG("  lost a stoush on step %d (map %s, lv %d)\n", G.step, maps[G.map].name, G.opal[0].lv); ap_report[8]++; return blink(ap_report[8] % 3 == 2 && arnd() % 3 ? K_DOWN : K_A);
  case UI_MENU: return blink(K_B);
  case UI_NAME: return blink(K_START);
  case UI_PICK: return blink(arnd() % 4 == 0 ? K_RIGHT : K_A);
  }
  if (!script_on && !p->t && pi < plen && (p->cx != px || p->cy != py || G.map != pm)) { if (G.map == pm && !p->qn) pi++; px = p->cx; py = p->cy; pm = G.map; }
  return walk();
}
#endif
