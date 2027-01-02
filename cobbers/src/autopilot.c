// Self-playing test build: follows the guide arrow from "New game" to the credits, talking, fighting and re-kitting like a
// sensible player.
#ifdef AUTOPILOT
#include "world.h"
#include "gfx.h"
#include "menu.h"
#include "battle.h"
#if DESKTOP
#include <stdio.h>
#include <stdlib.h>
#define LOG(...) printf(__VA_ARGS__)
#else
#define LOG(...) ((void)0)
#endif
// results are left at a fixed spot so an emulator harness can read them: magic, step, frames, stuck flag, map, wins, done,
// money
EWRAM volatile u32 ap_report[16];
static u32 t, last_move, idle_press;
#if DESKTOP
static int ap_rings; // AP_RINGS=1: measure the Show Circuit on the way
#endif
static int ap_show; // AP_SHOW=n: stay in front of the steward of show n-1 until every ribbon there has been won
static int last_step = -1, path[256], plen, pi, lmap = -1, wander;
static u8 lx, ly;
static u32 step_t, seed = 77;

static u32 arnd(void) {
  seed ^= seed << 13;
  seed ^= seed >> 17;
  seed ^= seed << 5;
  return seed >> 4;
}

// curious mode: a player who talks to everybody, opens every door and takes every fight before following the quest
static EWRAM u8 seen[256][16];
static u8 been_map[256], chatted;
static int cur_e = -1, cur_m = -1, cur_n, nseen;
#ifndef CURIOUS
#define CURIOUS 0
#endif
int ap_read, ap_orders, ap_human, ap_speed = 2, ap_hands;
static int ap_bright;
static u32 patience = 1; // how long it goes on before it calls itself stuck: longer after GAME_SAVE, when it has to look at everything again
static int idle; // ap_human: reads, thinks and strolls at a person's pace, to estimate how long the game is
static u32 ui_time[9];
static u8 ap_jobs; // follow every odd job that says where to go
static int ap_late; // ... but only from this step on: takes every job, and leaves them all till later
static int curious = CURIOUS, ladder; // ladder: stay on after the last step and climb the Legends' Ladder too

void autopilot_begin(void) {
#if DESKTOP
  const char *s = getenv("AP_SEED");
  if (s) seed = (u32)atoi(s) * 7919u + 1;
  s = getenv("AP_CURIOUS");
  if (s) curious = atoi(s);
  ap_jobs = (u8)curious;
  s = getenv("AP_JOBS");
  if (s) ap_jobs = (u8)atoi(s);
  s = getenv("AP_LATE");
  if (s) ap_late = (atoi(s) + N_STEPS) % N_STEPS; // -1 is the last step there is
  s = getenv("AP_HUMAN");
  if (s) ap_human = atoi(s);
  ap_speed = getenv("AP_SPEED") ? atoi(getenv("AP_SPEED")) : ap_human ? -1 : 2; // battle speed 0-2, or leave it alone
  ap_bright = getenv("AP_BRIGHT") != 0;                        // leave "Reduce flashing" off
  if (getenv("AP_HANDS")) ap_hands = atoi(getenv("AP_HANDS")); // fights with the buttons, not auto-battle: 1 only A, 2 anything, 3 only A, and only every third fight
  ap_rings = getenv("AP_RINGS") != 0;
  if (getenv("GAME_SAVE")) patience = 5;
  if (getenv("AP_SHOW")) ap_show = atoi(getenv("AP_SHOW"));
  s = getenv("AP_LADDER");
  if (s) ladder = atoi(s);
#else
  ap_hands = 3; // (so that the speed test sees the lists)
#endif
  ap_report[0] = 0x434F4221;
}

static void think(void) {
  ap_report[11]++;
  nav_flood();
} // counted, so that the lag test can leave the test player's own work out

static void forget(void) {
  ap_report[11]++;
  guide_reset();
}

static int part_score(int p, int slot) {
  const Part *q = &parts[p];
  int tn = 100 + 6 * G.tune[p];
  if (slot == 3) return q->hp + q->pow + q->acc + q->wind;
  int k = actions[q->act].kind, v = q->pow * 30 / (4 + q->wind + q->rec);
  if (k >= AK_MEND) v = slot ? 30 : 46;
  return v + q->hp * tn / 130;
}

static void kit_up(void) { // a player who fits good parts and spends scrap
  for (int buys = 0; buys < 3; buys++) {
    int bg = 25, bp = -1;
    for (int k = 0; k < n_shops; k++) {
      if (shops[k].chapter > steps[G.step].chapter || shops[k].chapter + 2 < steps[G.step].chapter) continue;
      for (int j = 0; j < shops[k].n; j++) {
        int p = shops[k].item[j], worst = 9999, t = p & 3;
        if (parts[p].price > G.money || G.own[p]) continue;
        for (int i = 0; i < 3; i++)
          if (G.team[i].opal != 255) worst = MIN(worst, part_score(G.team[i].part[t], t));
        int g = part_score(p, t) - worst;
        if (g > bg) {
          bg = g;
          bp = p;
        }
      }
    }
    if (bp < 0) break;
    G.money -= parts[bp].price;
    G.own[bp]++;
  } // ... and shops now and then
  for (int i = 0; i < 3; i++) {
    if (G.team[i].opal == 255) continue;
    for (int s = 0; s < 4; s++) {
      int cur = G.team[i].part[s], best = cur, bs = part_score(cur, s);
      for (int p = s; p < N_PARTS; p += 4) {
        if (!G.own[p]) continue;
        int used = 0;
        for (int k = 0; k < 3; k++)
          if (G.team[k].opal != 255 && G.team[k].part[s] == p) used++;
        if (G.own[p] <= used) continue;
        int v = part_score(p, s);
        if (v > bs) {
          bs = v;
          best = p;
        }
      }
      G.team[i].part[s] = (u8)best;
    }
  }
  for (int pass = 0; pass < 12; pass++) {
    int low = 99, lp = -1;
    for (int i = 0; i < 3; i++)
      if (G.team[i].opal != 255)
        for (int s = 0; s < 4; s++) {
          int p = G.team[i].part[s];
          if (G.tune[p] < low) {
            low = G.tune[p];
            lp = p;
          }
        }
    if (lp < 0) break;
    int c = (G.tune[lp] + 1) * (2 + parts[lp].tier);
    if (low >= 9 || G.scrap < c) break;
    G.scrap = (u16)(G.scrap - c);
    G.tune[lp]++;
  }
}

static int plan(int tx, int ty) { // fills path with directions, returns 1 when a route exists; ends next to solid targets
  think();
  int best = -1, g = ty * 64 + tx;
  static const s8 dx[4] = {0, 0, 1, -1}, dy[4] = {1, -1, 0, 0};
  if (navmap[g] && navmap[g] != 16)
    best = g;
  else
    for (int r = 1; r <= 2 && best < 0; r++)
      for (int d = 0; d < 4 && best < 0; d++) {
        int x = tx + dx[d] * r, y = ty + dy[d] * r;
        if (x < 0 || y < 0 || x > 63 || y > 63) continue;
        if (navmap[y * 64 + x] && navmap[y * 64 + x] != 16) best = y * 64 + x;
      }
  if (best < 0 && navmap[g] == 16) { /* slid across: head for any stop beyond it */
    for (int i = 0; i < 4096 && best < 0; i++)
      if (navmap[i] && navmap[i] != 16) {
        int f = nav_from[i];
        if (((i & 63) == tx && (f & 63) == tx) || (i >> 6 == ty && f >> 6 == ty)) best = i;
      }
  }
  if (best < 0) return 0;
  int n = 0, c = best;
  while (navmap[c] != 32 && n < 255) {
    path[n++] = (navmap[c] & 15) - 1;
    c = nav_from[c];
  }
  for (int i = 0; i < n / 2; i++) {
    int q = path[i];
    path[i] = path[n - 1 - i];
    path[n - 1 - i] = q;
  }
  plen = n;
  pi = 0;
  return 1;
}

static u8 tried[128];
static int exi = -1, exn, exm = -1;

static const u8 *know(void) {
  static const u8 o[][8] = AP_ORDERS;
  for (u32 k = 0; k < sizeof o / 8; k++)
    if (o[k][0] == G.map && o[k][1]) return o[k];
  return 0;
}

static int reach_cell(const Ent *e, int *cx, int *cy);

static int explore(int *tx, int *ty,
                   int *kd) { // no way forward: try levers, signs and people on this map, then leave by some exit
  const Map *m = M;
  if (exm != G.map) {
    exm = G.map;
    exi = -1;
    for (int i = 0; i < 128; i++) tried[i] = 0;
  }
  static int at, am = -1;
  if (am != G.map) {
    am = G.map;
    at = 0;
    chatted = 0;
  }
  const u8 *ok = know();
  if (ok) {
    if (chatted) {
      chatted = 0;
      at += 1 + (arnd() % 7 == 0); /* a fight on the way counts as a go: slip a place now and then, or toggles never line up */
      plen = pi = 0;
    }
    think();
    for (int i = 0, cx, cy; i < 20; i++) {
      exi = ok[2 + at % ok[1]];
      if (reach_cell(m->ents + exi, &cx, &cy)) break;
      at += 1 + (int)(arnd() % 3); /* behind a shut gate: try another lever */
    }
    *tx = m->ents[exi].x;
    *ty = m->ents[exi].y;
    *kd = 1;
    exn = 0;
    return 1;
  } // somebody told us the answer
  if (exi >= 0 && (exn > 400 || !cond_ok(m->ents[exi].cond))) {
    tried[exi]++;
    exi = -1;
  }
  if (exi < 0) {
    think();
    int best = 999, n = 0;
    for (int i = 0; i < m->ne; i++) {
      const Ent *e = m->ents + i;
      int w = e->type == E_WARP || e->type == E_TRIG;
      if (!(w || e->type == E_SIGN || e->type == E_NPC || e->type == E_ITEM) || !cond_ok(e->cond) ||
          (!w && e->type != E_ITEM && e->script == 0xFFFFFF))
        continue;
      int x = e->x, y = e->y;
      Actor *a = e->type == E_NPC ? actor_of(i) : 0;
      if (e->type == E_NPC && !a) continue;
      if (a) {
        x = a->cx;
        y = a->cy;
      }
      int ok = navmap[y * 64 + x] != 0;
      for (int d = 0; d < 4 && !ok; d++) {
        static const s8 dx[4] = {0, 0, 1, -1}, dy[4] = {1, -1, 0, 0};
        int nx = x + dx[d], ny = y + dy[d];
        if (nx >= 0 && ny >= 0 && nx < 64 && ny < 64) ok = navmap[ny * 64 + nx] != 0;
      }
      if (!ok) continue;
      int c = tried[i] * 4 + (e->type == E_SIGN                                 ? 0
                              : e->type == E_ITEM                               ? 0
                              : e->type == E_TRIG && e->cond && (M->flags & 32) ? 2
                              : w                                               ? 3
                                  : 1); /* in a maze the right way is the one that's still unsolved */
      if (c < best) {
        best = c;
        n = 0;
      }
      if (c == best && arnd() % (u32)++n == 0) exi = i;
    }
    exn = 0;
    plen = pi = 0;
    if (exi < 0) return 0;
  }
  const Ent *e = m->ents + exi;
  *tx = e->x;
  *ty = e->y;
  *kd = e->type == E_WARP || e->type == E_TRIG ? 2 : 1;
  if (e->type == E_NPC) {
    Actor *a = actor_of(exi);
    if (a) {
      *tx = a->cx;
      *ty = a->cy;
    }
  }
  exn++;
  return 1;
}

static int reach_cell(const Ent *e, int *cx, int *cy) {
  for (int y = e->y; y < e->y + e->h; y++)
    for (int x = e->x; x < e->x + e->w; x++)
      for (int d = -1; d < 4; d++) {
        static const s8 dx[5] = {0, 0, 0, 1, -1}, dy[5] = {0, 1, -1, 0, 0};
        int nx = x + dx[d + 1], ny = y + dy[d + 1];
        if (nx >= 0 && ny >= 0 && nx < 64 && ny < 64 && navmap[ny * 64 + nx] && navmap[ny * 64 + nx] != 16) {
          *cx = x;
          *cy = y;
          return 1;
        }
      }
  return 0;
}

static int on_way_out(const Ent *e) { // something to read that's on an open exit: can't be read without leaving
  for (int i = 0; i < M->ne; i++) {
    const Ent *o = M->ents + i;
    if (o->type == E_WARP && o->x == e->x && o->y == e->y && cond_ok(o->cond)) return e->type == E_SIGN;
  }
  return 0;
}

static int pry(int *tx, int *ty, int *kd) { // nearest thing on this map nobody has poked yet
  const Map *m = M;
  been_map[G.map] = 1;
  if (cur_m != G.map) {
    if (cur_e >= 0 && chatted) seen[cur_m][cur_e >> 3] |= (u8)(1 << (cur_e & 7)), nseen++; // that one moved us here
    cur_m = G.map;
    cur_e = -1;
  }
  if (cur_e >= 0 && (chatted || ++cur_n > 1100 || !cond_ok(m->ents[cur_e].cond) ||
                     (m->ents[cur_e].type != E_BLOCK && m->ents[cur_e].type != E_SIGN && m->ents[cur_e].type != E_WARP &&
                      !actor_of(cur_e)))) {
    if (!chatted && cur_n > 1100)
      LOG("  t=%u could not reach thing %d at %d,%d on %s from %d,%d\n", (unsigned)frames, cur_e, m->ents[cur_e].x,
          m->ents[cur_e].y, m->name, act[0].cx, act[0].cy);
    seen[G.map][cur_e >> 3] |= (u8)(1 << (cur_e & 7));
    nseen++;
    cur_e = -1;
  }
  int was = chatted;
  chatted = 0;
  if (cur_e < 0) {
    think();
    int best = 999;
    for (int i = 0; i < m->ne; i++) {
      const Ent *e = m->ents + i;
      if (seen[G.map][i >> 3] >> (i & 7) & 1 || !cond_ok(e->cond)) continue;
      int w = e->type == E_WARP;
      if (w ? been_map[e->a]
            : e->type == E_TRIG || e->type == E_LINK || on_way_out(e) || (e->type != E_ITEM && e->type != E_STRAY && e->script == 0xFFFFFF))
        continue;
      int x, y;
      if (!reach_cell(e, &x, &y)) continue;
      if ((e->type == E_NPC || e->type == E_ITEM || e->type == E_STRAY) && !actor_of(i)) continue;
      int c = ABS(x - act[0].cx) + ABS(y - act[0].cy) + (w ? 300 : 0);
      if (c < best) {
        best = c;
        cur_e = i;
      }
    }
    cur_n = 0;
    plen = pi = 0;
    if (cur_e < 0) {
      chatted = (u8)was;
      return 0;
    }
  }
  const Ent *e = m->ents + cur_e;
  *tx = e->x;
  *ty = e->y;
  *kd = e->type == E_WARP ? 2 : 1;
  Actor *a = e->type == E_NPC || e->type == E_ITEM || e->type == E_STRAY ? actor_of(cur_e) : 0;
  if (a) {
    *tx = a->cx;
    *ty = a->cy;
  } else if (!pi && !plen) {
    think();
    reach_cell(e, tx, ty);
  } else
    reach_cell(e, tx, ty);
  return 1;
}

static u16 dir_key(int d) {
  static const u16 k[4] = {K_DOWN, K_UP, K_RIGHT, K_LEFT};
  return k[d];
}

static u16 blink(u16 k) { return t & 1 ? k : 0; } // press on alternate frames

// Human pace: 18 letters a second (about 200 words a minute) plus a third of a second a page, 2.5 s a question, a button
// every 1.7 s in battle, 10 s in the workshop after each fight, 2 s to look around each new place, and a fifth of the
// walking time lost to dawdling.
static u16 person(u16 k) {
  static u32 since;
  static int need, mode;
  if (mode != ap_ui) {
    mode = ap_ui;
    since = t;
    need = ap_ui == UI_TALK ? 0 : ap_ui == UI_ASK ? 150 : ap_ui == UI_LOST ? 200 : ap_ui == UI_BATTLE ? 100 : 60;
  }
  if (ap_ui == UI_TALK && ap_read) {
    since = t;
    need = ap_read * 60 / 18 - ap_read / 2 + 20;
    ap_read = 0;
  }
  if (ap_ui == UI_TALK && !need) return t - since > 150 ? (since = t, k) : 0;
  if ((int)(t - since) < need || !k) return 0;
  since = t;
  if (ap_ui == UI_TALK) need = 0;
  return k;
}

// odd jobs that say where to go: the explorer does every one it hears about
static u8 job_bad[128];
static int job_on;
static int job_wins;
static u32 job_t;

static void jobs_next(u32 *alive) {
  if (G.track != job_on) {
    if (G.track) {
      LOG("t=%u job: %s (%s)\n", (unsigned)frames, jobs[G.track - 1].name, jobs[G.track - 1].text);
      *alive = t;
    } else
      LOG("t=%u job done\n", (unsigned)frames);
    job_on = G.track;
    job_wins = G.wins;
    job_t = t;
    plen = pi = 0;
  }
  if (!guide_job) job_t = t, job_wins = G.wins; // no way there yet: that time doesn't count
  if (G.track && job_place(G.track - 1) < 0) G.track = 0; // they've gone off somewhere: do another one
  if (G.track && (t - job_t > (ap_human ? 500000u : 60000u) * patience || G.wins > job_wins + 12 * (int)patience)) {
    LOG("JOB STUCK: %s (%s) at %s %d,%d on step %d\n", jobs[G.track - 1].name, jobs[G.track - 1].text, M->name, act[0].cx, act[0].cy, G.step);
    job_bad[G.track - 1] = 1;
    for (int i = 0; i < NACT; i++) if (act[i].on) LOG("   act %d ent %d at %d,%d t%d q%d/%d coming %d leave %d hid %d solid %d\n", i, act[i].ent, act[i].cx, act[i].cy, act[i].t, act[i].qi, act[i].qn, act[i].coming, act[i].leave, act[i].hid, act[i].solid);
    G.track = 0;
    job_on = 0;
    *alive = t;
  }
  for (int i = 0; i < n_jobs && !G.track; i++)
    if (jobs[i].sub != 255 && job_open(i) && job_place(i) >= 0 && !job_bad[i] && !jobs[i].slow) G.track = (u8)(i + 1);
}

int ap_coach(int stop) { // is this the coach stop the arrow is leading to?
  const Ent *e = guide_ent();
  const u8 *q = travel_pts + stop * 4;
  return e && e->type == E_LINK && e->a == q[0] && e->b == q[1] && e->c == q[2];
}

#if DESKTOP
// AP_RINGS=1: at the start of each chapter, how hard would every town show be right now?
static void try_rings(void) {
  for (int k = 0; k < 3; k++) {
    int w[3] = {0}, lo = 101, hi = -1, at_lo = 0, all = 0;
    for (int r = 0; r < n_rings; r++) {
      int won = 0;
      for (int i = 0; i < 12; i++) {
        ring_enter(r);
        ring_rank(k);
        for (int rd = 0; rd < 3; rd++) {
          int ok = battle_sim(-1, ring_team(), (u32)(i * 7919 + r * 131 + rd * 17 + k + 1), 0);
          w[rd] += ok;
          won += ok;
        }
      }
      all += won;
      if (won * 100 / 36 < lo) lo = won * 100 / 36, at_lo = r;
      hi = MAX(hi, won * 100 / 36);
    }
    int n = n_rings * 12;
    printf("RINGS chapter %d lv %d rank %d: %d%% (rounds %d %d %d) from %d%% (%s) to %d%%\n", steps[G.step].chapter,
           G.nopal ? G.opal[G.away && G.nopal > 1].lv : 0, k, all * 100 / n / 3, w[0] * 100 / n, w[1] * 100 / n, w[2] * 100 / n, lo,
           rings[at_lo].name, hi);
  }
}
#endif

static u16 walk(void) {
  Actor *p = act;
  if (ap_human && idle) {
    idle--;
    last_move = t;
    return 0;
  }
  if (script_on || p->t || p->qn || fade_level) return 0;
#if DESKTOP
  if (ap_show) {
    extern void ap_stop(int);
    if (FLAG(KEYFLAG + KEY_QUILT)) {
      LOG("DONE %s: %d ribbons in all, %d wins, %u losses, %.2f h\n", rings[ap_show - 1].name, ring_total(), G.wins,
          (unsigned)ap_report[8], frames / 215019.0 + ap_orders / 720.0);
      ap_stop(0);
    }
    static int fights = -1;
    if (fights != G.wins) kit_up(), fights = G.wins;
    return p->dir != D_UP ? dir_key(D_UP) : blink(K_A);
  }
#endif
  if (p->cx != lx || p->cy != ly || G.map != lmap) {
    lx = p->cx;
    ly = p->cy;
    last_move = t;
    static int steps_;
    if (++steps_ % 4 == 0) idle += 8;
    if (G.map != lmap) {
      lmap = G.map;
      plen = 0;
      kit_up();
      static int fights;
      idle += fights != G.wins ? 720 : 120;
      fights = G.wins;
    }
  }
  if (G.step != last_step) {
#if DESKTOP
    if (ap_rings && (last_step < 0 || steps[G.step].chapter != steps[last_step].chapter)) try_rings();
#endif
    LOG("t=%u step %d %s | map %s lv %d wins %d money %u scrap %d\n", (unsigned)frames, G.step, steps[G.step].text,
        maps[G.map].name, G.nopal ? G.opal[G.away && G.nopal > 1].lv : 0, G.wins, (unsigned)G.money, G.scrap);
    last_step = G.step;
    step_t = t;
    plen = 0;
    forget();
    ap_report[1] = G.step;
    ap_report[2] = frames;
    ap_report[4] = G.map;
    ap_report[5] = G.wins;
    ap_report[7] = G.money;
  }
  if (t - step_t > (ap_human ? 2000000u : 110000u) * patience) {
    LOG("STUCK on step %d (%s) map %s at %d,%d\n", G.step, steps[G.step].text, maps[G.map].name, p->cx, p->cy);
    ap_report[3] = 1;
#if DESKTOP
    extern void ap_stop(int);
    ap_stop(2);
#endif
  }
  if (ap_jobs && G.step >= ap_late) jobs_next(&step_t);
  if (wander) {
    wander--;
    return dir_key((int)(arnd() >> 3) & 3);
  }
  int tx, ty, kd, top = ladder && steps[G.step].map == 255 && !FLAG(KEYFLAG + KEY_SASH);
  if (top) G.step--;
  int led = top && guide(&tx, &ty, &kd);
  if (top) G.step++;
  if (!led && !(curious && pry(&tx, &ty, &kd)) && (!guide(&tx, &ty, &kd) || (guide_via && know()))) {
    if (steps[G.step].map == 255) {
      ap_report[6] = 1;
      LOG("DONE t=%u wins %d lv %d, %d things looked at\n", (unsigned)frames, G.wins, G.opal[0].lv, nseen);
      if (ap_human)
        LOG("HUMAN %.1f h (%d orders at 5 s each make %.1f of it): walking and watching %.1f, reading %.1f, choosing %.1f, battles "
            "%.1f, menus %.1f; %d wins, %u losses\n",
            frames / 215019.0 + ap_orders / 720.0, ap_orders, ap_orders / 720.0, ui_time[UI_WORLD] / 215019.0, ui_time[UI_TALK] / 215019.0,
            (ui_time[UI_ASK] + ui_time[UI_LOST]) / 215019.0, ui_time[UI_BATTLE] / 215019.0,
            (ui_time[UI_MENU] + ui_time[UI_NAME] + ui_time[UI_PICK]) / 215019.0, G.wins, (unsigned)ap_report[8]);
#if DESKTOP
      extern void ap_stop(int);
      ap_stop(0);
#endif
      return 0;
    }
    forget();
    if ((!guide(&tx, &ty, &kd) || (guide_via && know())) && !explore(&tx, &ty, &kd)) {
      wander = 8;
      return 0;
    }
  }
#if DESKTOP
  static int trace = -1; // AP_TRACE=n: where it is and where it's off to, every n frames
  if (trace < 0) trace = getenv("AP_TRACE") ? atoi(getenv("AP_TRACE")) : 0;
  if (trace && t % (u32)trace == 0)
    printf("AT t=%u %s %d,%d to %d,%d (%d) job %d via %d path %d/%d wander %d exit %d thing %d\n", (unsigned)t, M->name, p->cx, p->cy, tx, ty, kd, G.track,
           guide_via, pi, plen, wander, exi, cur_e);
#endif
  if (pi >= plen) {
    int d = -1;
    if (ABS(tx - p->cx) + ABS(ty - p->cy) <= 2 && kd != 2) {
      d = tx > p->cx ? D_RIGHT : tx < p->cx ? D_LEFT : ty > p->cy ? D_DOWN : ty < p->cy ? D_UP : p->dir;
      if (p->dir != d) return dir_key(d);
      idle_press++;
      if (exi >= 0) exn += 30;
      if (idle_press % 40 == 39) {
        wander = 6;
        return 0;
      }
      if (t & 1) return K_A;
    }
    if (!plan(tx, ty)) {
      wander = 10;
      return 0;
    }
    if (!plen) return d >= 0 ? 0 : (wander = 3, 0);
  }
  if (t - last_move > 90) {
    last_move = t;
    plen = 0;
    forget();
    wander = 5;
    return 0;
  }
  return (u16)(dir_key(path[pi]) | K_B);
}

u16 autopilot(void) {
  static u8 px, py;
  static int pm, last_ui, downs;
  t++;
  ui_time[ap_ui]++;
  ap_report[9] = frames;
  ap_report[10] = ap_ui | (u32)script_on << 8 | (u32)fade_level << 16;
  Actor *p = act;
  if (ap_ui == UI_TALK || ap_ui == UI_BATTLE || ap_ui == UI_MENU) chatted = 1;
  if (ap_hands == 2 && G.nopal && G.opal[0].nick[7] != 'W') str_cpy(G.opal[0].nick, "WWWWWWWW"), str_cpy(G.name, "MMMMMMMM"); // does it all still fit?
  switch (ap_ui) {
  case UI_TITLE: G.o_text = ap_human ? 1 : 2; return blink(t > 30 ? K_A : 0);
  case UI_TALK:
    G.o_flash = !ap_bright;
    if (ap_speed >= 0) G.o_speed = (u8)ap_speed;
    if (ap_human && ap_speed < 0) G.o_speed = G.wins > 2; // they get told about it then
    if (ap_human) return person(K_A);
    G.o_text = 2;
    return blink(K_A);
  case UI_ASK:
    if (ap_human && !person(K_A)) return 0;
    if (last_ui != UI_ASK) {
      last_ui = UI_ASK;
      downs = arnd() % 3 ? 0 : 1 + (int)(arnd() % 2);
      if (ap_show) downs = MIN(G.rib[ap_show - 1], 2); // the hardest one on offer
    }
    if (!ap_human && !(t & 1)) return 0;
    if (downs) {
      downs--;
      return K_DOWN;
    }
    last_ui = 0;
    return K_A; // mostly the first answer, now and then another
  case UI_BATTLE:
    if (ap_hands == 2 && t & 1) {
      static const u16 k[10] = {K_UP, K_DOWN, K_LEFT, K_RIGHT, K_L, K_R, K_B, K_SEL, K_DOWN, K_START};
      u32 i = arnd() % 24;
      return i < 10 ? k[i] : K_A;
    }
    return ap_human ? person(K_A) : blink(K_A);
  case UI_LOST:
    if (ap_human && !person(K_A)) return 0;
    if (last_ui != UI_LOST) {
      last_ui = UI_LOST;
      ap_report[8]++;
      downs = arnd() % 5 ? 0 : 1 + (int)(arnd() % 3);
    }
    if (!ap_human && !(t & 1)) return 0;
    if (downs) {
      downs--;
      return K_DOWN;
    }
    last_ui = 0;
    return K_A;
  case UI_MENU: return ap_human ? person(K_B) : blink(K_B);
  case UI_NAME: return blink(K_START);
  case UI_PICK: return blink(arnd() % 4 == 0 ? K_RIGHT : K_A);
  }
  if (!script_on && !p->t && pi < plen && (p->cx != px || p->cy != py || G.map != pm)) {
    const Map *m = M;
    if (G.map == pm && px < m->w && py < m->h && ((const u8 *)ASSET(m->attr))[py * m->w + px] >= 3)
      plen = pi = 0; /* been for a ride: look where we ended up */
    else if (G.map == pm && !p->qn)
      pi++;
    px = p->cx;
    py = p->cy;
    pm = G.map;
  }
  return walk();
}
#endif
