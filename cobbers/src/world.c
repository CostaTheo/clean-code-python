#include "world.h"
#include "gfx.h"
#include "audio.h"
#include "menu.h"
#include "battle.h"
Actor act[NACT];
int cam_x, cam_y;
u8 script_on, follow_on = 1;
const Map *M;
static int mapid;
static EWRAM u16 shG[1024], shO[1024];
static int ltx, lty;
static u8 palspr[13];
static int npal;
static int pan_x, pan_y, shake_t;
static u8 anim_t, steps_since;
static u16 wx, wy;
static u32 pending;
static u8 banner;
static u8 idle;
static u32 gone[4];
static u8 wthr, light;
u8 quit_game;
static const s8 DX[4] = {0, 0, 1, -1}, DY[4] = {1, -1, 0, 0};

void world_shake(int n) { shake_t = n; }

int cond_ok(int c) {
  const Cond *k = &conds[c];
  return !c || (G.step >= k->lo && G.step <= k->hi && (!k->on || FLAG(k->on)) && (!k->off || !FLAG(k->off)));
}

const Map *map_now(int map) {
  int use = map;
  for (int i = 0; i < n_map_alts; i++)
    if (map_alts[i].map == map && G.step >= map_alts[i].step) use = map_alts[i].use;
  return maps + use;
}

static u8 attr(int x, int y) { return x < 0 || y < 0 || x >= M->w || y >= M->h ? 1 : ASSET(M->attr)[y * M->w + x]; }

static int pal_for(int spr) {
  int p = sprites[spr].pal;
  for (int i = 0; i < npal; i++)
    if (palspr[i] == spr) return i;
  if (npal >= 13) {
    for (int i = 2; i < 13; i++) {
      int used = 0;
      for (int k = 0; k < NACT; k++) used |= act[k].on && (act[k].spr == palspr[i]);
      if (!used) {
        palspr[i] = (u8)spr;
        pal_load(256 + i * 16, sprite_pals[p], 16);
        return i;
      }
    }
    return 12;
  }
  palspr[npal] = (u8)spr;
  pal_load(256 + npal * 16, sprite_pals[p], 16);
  return npal++;
}

static void place(Actor *a, int x, int y, int d, int spr) {
  int e = a->ent;
  mem_set(a, 0, sizeof *a);
  a->ent = (u8)e;
  a->cx = a->from_x = (s8)x;
  a->cy = a->from_y = (s8)y;
  a->x = (s16)(x * 16);
  a->y = (s16)(y * 16);
  a->dir = (u8)d;
  a->spr = (u8)spr;
  a->on = 1;
  a->pal = (u8)pal_for(spr);
  a->big = sprites[spr].w == 32;
}

Actor *actor_of(int ent) {
  if (ent == 255) return act;
  if (ent == 254) return act + 1;
  for (int i = 2; i < NACT; i++)
    if (act[i].on && act[i].ent == ent && !act[i].leave) return act + i;
  return 0;
}

Actor *actor_as(int ent) { // for scripts: one letter on a map can have several lines, for different chapters. Any of them will do
  Actor *a = actor_of(ent);
  const Ent *e = M->ents + ent;
  for (int i = 2; i < NACT && !a; i++)
    if (act[i].on && !act[i].leave) {
      const Ent *o = M->ents + act[i].ent;
      if (o->x == e->x && o->y == e->y && o->type == e->type && o->spr == e->spr) a = act + i;
    }
  return a;
}

int partner_sprite(void) {
  int p = G.team[0].part[0];
  return models[p == NOPART ? G.starter : p / 4].walk;
}

void player_sprite(void) {
  act[0].spr = (u8)(G.look ? SPR_TULLY_B : SPR_TULLY_A);
  act[0].pal = (u8)pal_for(act[0].spr);
}

static Actor *spawn(int i) {
  const Ent *e = M->ents + i;
  for (int k = 2; k < NACT; k++)
    if (!act[k].on) {
      Actor *a = act + k;
      a->ent = (u8)i;
      place(a, e->x, e->y, e->dir, e->spr);
      a->move = e->type == E_STRAY ? 9 : e->move;
      a->solid = 1;
      a->timer = (u8)rnd_range(10, 90);
      return a;
    }
  return 0;
}

static EWRAM u16 nq_[4096]; // cells to look at next, for every search on a map
#define CELL(x, y) ((y) * 64 + (x))

// ---- people come and go on foot ----
// A scene only says who turns up and who goes. The way is worked out here: from the nearest way in, or from just out of sight,
// along free squares. So nobody walks through a table, and nobody appears out of thin air.
enum { Q_RUN = 4, Q_TURN = 8, Q_BACK = 12, Q_BRISK = 16, Q_HOLD = 32 }; // what a step in a queue can be, besides its direction
enum { T_ORIGIN = 9, T_WALL = 15, T_TAKEN = 32, T_WAY = 64 };
static EWRAM u8 trail[4096]; // for every square 1 + the direction that leads back to where the search began, and the bits above
static u8 way[52], instant, elbow; // elbow: how near a door can be and still not count, because whoever it is would have no room

static int person(const Actor *a) { return M->ents[a->ent].type == E_NPC && sprites[a->spr].h != 16; }

static void bound_for(const Actor *a, int *x, int *y) { // where they'll be when they've done walking
  *x = a->cx;
  *y = a->cy;
  for (int i = a->qi; i < a->qn; i++)
    if ((a->q[i] & 12) != Q_TURN && !(a->q[i] & Q_HOLD)) {
      *x += DX[a->q[i] & 3];
      *y += DY[a->q[i] & 3];
    }
}

static int seen_at(int x, int y) { // would somebody on this square be on the screen?
  int sx = x * 16 - cam_x, sy = y * 16 - cam_y;
  return sx > -20 && sx < 244 && sy > -16 && sy < 177;
}

// Spreads out from (tx, ty) until it reaches (sx, sy); or the nearest way in, if sx is -1; or the nearest free square, if it's -2.
// any: doors that are shut for the player will do, too; through: between people, if there's no way round them
FAST static int search(int tx, int ty, int sx, int sy, const Actor *me, int any, int through) {
  int w = M->w, h = M->h, a = 0, b = 0;
  const u8 *at = ASSET(M->attr);
  for (int y = 0; y < h; y++)
    for (int x = 0; x < w; x++) {
      int t = at[y * w + x];
      trail[CELL(x, y)] = t == 1 || t == 2 ? T_WALL : 0;
    }
  for (int i = 0; i < NACT; i++) {
    int x, y;
    if (act + i == me || !act[i].on || act[i].leave || (act[i].hid && !act[i].coming)) continue;
    bound_for(act + i, &x, &y);
    if (x >= 0 && y >= 0 && x < w && y < h) trail[CELL(x, y)] |= i < 2 || person(act + i) ? T_TAKEN : T_WALL;
  }
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    int k = e->type == E_WARP || e->type == E_LINK ? T_WAY : e->type == E_BLOCK ? T_WALL : 0;
    if (!k || (k == T_WALL ? any || !cond_ok(e->cond) : !any && !cond_ok(e->cond))) continue;
    for (int y = e->y; y < e->y + e->h; y++)
      for (int x = e->x; x < e->x + e->w; x++) trail[CELL(x, y)] |= (u8)k;
  }
  if (sx >= 0) trail[CELL(sx, sy)] = 0;
  trail[CELL(tx, ty)] = (u8)((trail[CELL(tx, ty)] & ~15) | T_ORIGIN);
  nq_[b++] = (u16)CELL(tx, ty);
  while (a < b) {
    int c = nq_[a++], x = c & 63, y = c >> 6;
    if (sx >= 0 ? x == sx && y == sy : sx == -1 ? trail[c] & T_WAY && ABS(x - tx) + ABS(y - ty) > elbow : !(trail[c] & (T_WAY | T_TAKEN))) return c;
    for (int d = 0; d < 4; d++) {
      int nx = x + DX[d], ny = y + DY[d], k = CELL(nx, ny);
      if (nx < 0 || ny < 0 || nx >= w || ny >= h || trail[k] & 15 || (!through && trail[k] & T_TAKEN)) continue;
      trail[k] |= (u8)(1 + (d ^ 1));
      nq_[b++] = (u16)k;
    }
  }
  return -1;
}

static int find(int tx, int ty, int sx, int sy, const Actor *me) {
  int c = search(tx, ty, sx, sy, me, 0, 0);
  if (c < 0) c = search(tx, ty, sx, sy, me, 1, 0);
  return c >= 0 ? c : search(tx, ty, sx, sy, me, 1, 1);
}

static int lay_way(int c, int trim, int *sx, int *sy) { // the steps from c to where the search began, or the part that can be seen
  int x = c & 63, y = c >> 6, n = 0, from = 0, k = 0;
  for (;; n++) {
    int t = trail[CELL(x, y)] & 15;
    if (trim && !seen_at(x, y)) from = n;
    if (t == T_ORIGIN) break;
    x += DX[t - 1];
    y += DY[t - 1];
  }
  from = MAX(from, n - 38); // what a queue holds
  x = c & 63;
  y = c >> 6;
  *sx = x;
  *sy = y;
  if (trim && !from && n && seen_at(x, y)) // an exit at the edge of the map: from the far side of the edge
    for (int i = 0; i < 8 && !k; i++) {
      int d = i & 3, far = 1 + (i >> 2), ex = x + DX[d] * far, ey = y + DY[d] * far;
      if ((ex >= 0 && ey >= 0 && ex < M->w && ey < M->h) || seen_at(ex, ey)) continue;
      *sx = ex;
      *sy = ey;
      while (k < far) way[k++] = (u8)(d ^ 1);
    }
  for (int i = 0; i < n; i++) {
    int d = (trail[CELL(x, y)] & 15) - 1;
    if (i == from && from) *sx = x, *sy = y;
    if (i >= from) way[k++] = (u8)d;
    x += DX[d];
    y += DY[d];
  }
  if (from == n) *sx = x, *sy = y;
  return k;
}

static int clear_way(int n, int x, int y) { // how many of those steps there are before somebody's in the way, starting from (x, y)
  for (int i = 0; i < n; i++) {
    x += DX[way[i]];
    y += DY[way[i]];
    if (x >= 0 && y >= 0 && x < M->w && y < M->h && trail[CELL(x, y)] & T_TAKEN) return i;
  }
  return n;
}

static void stand(Actor *a, int x, int y) {
  a->cx = a->from_x = (s8)x;
  a->cy = a->from_y = (s8)y;
  a->x = (s16)(x * 16);
  a->y = (s16)(y * 16);
  a->t = 0;
}

static int pace(int n) { return n <= 5 ? 0 : n <= 10 ? Q_BRISK : Q_RUN; }

static void come(Actor *a, int sx, int sy, int trim, int short_of) { // walks to its place from (sx, sy), or from wherever one comes in
  elbow = (u8)short_of;
  int x, y, tx = a->cx, ty = a->cy, c = find(tx, ty, sx, sy, a), last = a->dir;
  elbow = 0;
  if (c < 0) return;
  int n = lay_way(c, trim, &x, &y), wait = 0;
  if (!n) return;
  for (int i = 0; i < NACT; i++) wait += act + i != a && act[i].on && act[i].coming && act[i].cx == x && act[i].cy == y;
  if (short_of) last = way[n - 1], n = clear_way(n - 1, x, y); // somebody is standing there: stop in front of them
  stand(a, x, y);
  a->qi = a->qn = 0;
  a->coming = 1;
  a->timer = 0;
  a->hid = wait > 0;
  while (wait--) walk_queue(a, Q_HOLD);
  for (int i = 0; i < n; i++) walk_queue(a, (u8)(way[i] | pace(n)));
  walk_queue(a, (u8)(last | Q_TURN));
}

static void leave(Actor *a, int sx, int sy, int trim) { // ... and the other way round
  int x, y, tx, ty;
  bound_for(a, &tx, &ty);
  int c = tx < 0 || ty < 0 || tx >= M->w || ty >= M->h ? -1 : find(tx, ty, sx, sy, a), n = c < 0 ? 0 : lay_way(c, trim, &x, &y), wait = 0;
  if (!n && !(a->qi < a->qn)) {
    a->on = 0;
    return;
  }
  for (int again = 1; again;) { // never two at the door at once
    again = 0;
    for (int i = 2; i < NACT; i++) again |= act + i != a && act[i].on && act[i].leave && act[i].qn - act[i].qi == n + wait;
    wait += again;
  }
  a->leave = 1;
  a->solid = a->timer = 0;
  while (wait-- > 0) walk_queue(a, Q_HOLD);
  for (int i = n; i--;) walk_queue(a, (u8)((way[i] ^ 1) | pace(n)));
}

static Actor *twin(const Actor *a) { // the same person, already on the same square: one scene's extra, and the one who'll stay
  for (int i = 2; i < NACT; i++) {
    int x, y;
    if (act + i == a || !act[i].on || act[i].leave || act[i].spr != a->spr) continue;
    bound_for(act + i, &x, &y);
    if (x == a->cx && y == a->cy) return act + i;
  }
  return 0;
}

static int lit(void) {
  extern int pic_active(void);
  return !instant && !fade_level && !pic_active();
}

#if defined(AUTOPILOT) && DESKTOP
// The self-player's eye for staging: says so when a scene walks somebody into a wall, a table or another person, or lets them
// appear or vanish in plain sight. tests/play.py turns the numbers into names.
#include <stdio.h>
#include <stdlib.h>
u32 stage_at; // where in the scripts we are
void stage_say(int who) { // who can be seen while somebody talks? (only with AP_STAGE=1)
  extern int pic_active(void);
  if (!getenv("AP_STAGE") || fade_level || pic_active()) return;
  printf("SAID %u %d %d", (unsigned)stage_at, mapid, who);
  for (int i = 2; i < NACT; i++)
    if (act[i].on && !act[i].hid && !act[i].leave) printf(" %d%c", act[i].ent, seen_at(act[i].cx, act[i].cy) ? '+' : '-');
  printf("\n");
}
static void stage(const Actor *a, int x, int y, const char *how) {
  const char *w = 0;
  if (!script_on) return;
  if (x < 0 || y < 0 || x >= M->w || y >= M->h)
    w = "off the map";
  else if (attr(x, y) == 1)
    w = "something solid";
  else if (attr(x, y) == 2)
    w = "a counter";
  else
    for (int i = 0; i < NACT; i++) {
      const Actor *b = act + i;
      if (b != a && b->on && !b->hid && !b->leave && b->qi == b->qn && b->cx == x && b->cy == y && !(a == act && i == 1) && !(a == act + 1 && i == 0))
        w = i == 0 ? "the player" : i == 1 ? "the partner" : "somebody";
    }
  if (w)
    printf("STAGE %u %d %d %d %d %s %s\n   you at %d,%d, your partner at %d,%d, frame %u\n", (unsigned)stage_at, mapid, a->ent, x, y, how, w, act[0].cx,
           act[0].cy, act[1].cx, act[1].cy, (unsigned)frames);
}
static void stage_pop(const Actor *a, const char *how) {
  if (script_on && lit() && seen_at(a->cx, a->cy))
    printf("STAGE %u %d %d %d %d %s in plain sight\n", (unsigned)stage_at, mapid, a->ent, a->cx, a->cy, how);
}
#else
#define stage(a, x, y, how) ((void)0)
#define stage_pop(a, how) ((void)0)
#endif

static void nudge(Actor *a) { // somebody's standing there: the nearest free square will do
  int c = search(a->cx, a->cy, -2, 0, a, 0, 1);
  if (c >= 0) stand(a, c & 63, c >> 6);
}

static void turn_up(Actor *a, int sx, int sy, int trim, int short_of) { // somebody is there now: find them a way to their place
  Actor *b = twin(a);
  int seen = lit() && person(a);
  if (b) {
    a->dir = b->dir;
    return;
  }
  if (!short_of || !seen) nudge(a);
  if (!seen) return;
  come(a, sx, sy, trim, short_of);
  if (!a->coming && sx >= 0) come(a, -1, 0, 1, short_of);
  if (a->coming) return;
  nudge(a);
  if (!trim || seen_at(a->cx, a->cy)) stage_pop(a, "appears");
}

static void go_away(Actor *a) {
  if (!lit() || !person(a) || twin(a) || !seen_at(a->cx, a->cy)) {
    a->on = 0;
    return;
  }
  leave(a, -1, 0, 1);
  if (!a->on) stage_pop(a, "vanishes");
}

void world_refresh(void) { // re-evaluate which entities exist
  Actor *going[NACT];
  int ng = 0;
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type != E_NPC && e->type != E_STRAY && e->type != E_ITEM) continue;
    Actor *a = actor_of(i);
    int ok = cond_ok(e->cond) && !(gone[i >> 5] >> (i & 31) & 1) && !(e->type == E_ITEM && FLAG(e->a));
    if (!ok && a && !(a->forced && script_on)) {
      going[ng++] = a;
      a->leave = 1; // their square is free for the next one
    }
  }
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type != E_NPC && e->type != E_STRAY && e->type != E_ITEM) continue;
    if (!cond_ok(e->cond) || gone[i >> 5] >> (i & 31) & 1 || (e->type == E_ITEM && FLAG(e->a)) || actor_of(i)) continue;
    Actor *b = 0;
    for (int k = 0; k < ng && !b; k++)
      if (going[k] && going[k]->spr == e->spr && person(going[k])) b = going[k], going[k] = 0;
    Actor *a = spawn(i);
    if (!a) continue;
    if (b) { // not a stranger, but somebody who was here a moment ago, and has now got another place
      int x = b->cx, y = b->cy;
      b->on = 0;
      if (x == a->cx && y == a->cy)
        a->dir = b->dir;
      else if (lit() && seen_at(x, y))
        come(a, x, y, 0, 0);
    } else if (!instant && script_on && person(a))
      turn_up(a, -1, 0, 1, 0);
  }
  for (int k = 0; k < ng; k++)
    if (going[k]) go_away(going[k]);
}

static int place_of(int px, int py, int *x, int *y) { // a person, or a square. 1 if one has to stop in front of it
  *x = px;
  *y = py;
  if (px != AT_PERSON) return attr(px, py) == 1 || attr(px, py) == 2;
  Actor *b = actor_as(py);
  if (b) {
    bound_for(b, x, y);
    return 1;
  }
  *x = M->ents[py].x; // not here at the moment
  *y = M->ents[py].y;
  return 0;
}

void actor_hide(int e, int px, int py) {
  Actor *a = actor_as(e);
  if (e >= 254) {
    if (a) a->hid = 1;
    return;
  }
  gone[e >> 5 & 3] |= 1u << (e & 31);
  if (!a) return;
  if (px == AT_ONCE || !lit())
    a->on = 0;
  else if (px == AT_ANY)
    go_away(a);
  else {
    int x, y;
    place_of(px, py, &x, &y);
    leave(a, x, y, px != AT_PERSON);
  }
}

void actor_show(int e, int px, int py, int tx, int ty) { // from a place, to a place
  Actor *a = actor_as(e);
  if (e >= 254) {
    if (a) a->hid = 0;
    return;
  }
  gone[e >> 5 & 3] &= ~(1u << (e & 31));
  if (!a) {
    a = spawn(e);
    if (a && person(a)) {
      int x = a->cx, y = a->cy, by = 0, sx = -1, sy = 0;
      if (tx != AT_ANY) {
        if (!seen_at(x, y)) sx = x, sy = y; // from their own place, if that's out of sight
        by = place_of(tx, ty, &x, &y);
        stand(a, x, y);
      }
      x = sx;
      y = sy;
      if (px < AT_ONCE) place_of(px, py, &x, &y);
      if (px == AT_ONCE) {
        nudge(a);
        stage(a, a->cx, a->cy, "appears on");
      } else
        turn_up(a, x, y, px != AT_PERSON, by);
    }
  } else if (tx != AT_ANY)
    actor_go(e, tx, ty);
  if (a) a->forced = 1;
}

void actor_go(int e, int px, int py) { // walks over to somebody, or to a square
  Actor *a = actor_as(e);
  int x, y, sx, sy, by = place_of(px, py, &x, &y);
  if (!a) return;
  bound_for(a, &sx, &sy);
  int far = !seen_at(sx, sy) && !a->t && a->qi == a->qn && a != act; // from out of sight: only the last part
  int c = find(x, y, sx, sy, a), n = c < 0 ? 0 : lay_way(c, far, &x, &y), d = n ? way[n - 1] : 0;
  if (far) stand(a, x, y);
  if (!n) {
    if (far) nudge(a);
    return;
  }
  n = clear_way(n - by, x, y);
  for (int i = 0; i < n; i++) walk_queue(a, (u8)(way[i] | pace(n)));
  if (by) walk_queue(a, (u8)(d | Q_TURN));
}

int world_moving(int which) { // 1: is anybody on the way to their place? 2: is anybody on the way out?
  for (int i = 2; i < NACT; i++)
    if (act[i].on && ((which & 1 && act[i].coming) || (which & 2 && act[i].leave))) return 1;
  return 0;
}

void world_snap(void) { // while nobody can see it, everybody gets to where they were going
  for (int i = 0; i < NACT; i++) {
    Actor *a = act + i;
    if (!a->on || (!a->t && a->qi >= a->qn)) continue;
    int x, y;
    bound_for(a, &x, &y);
    stand(a, x, y);
    for (; a->qi < a->qn; a->qi++)
      if (!(a->q[a->qi] & Q_HOLD) && (a->q[a->qi] & 12) != Q_BACK) a->dir = a->q[a->qi] & 3;
    a->qi = a->qn = 0;
    if (a->coming) a->hid = a->coming = 0;
    if (a->leave) a->on = 0;
  }
}

void world_weather(int w);

static void setup_video(void) {
  dma_copy(HW_VRAM, ASSET(M->tiles), M->ntiles * 32u);
  pal_load(0, (const u16 *)ASSET(M->pal), M->npal * 16);
  BGCNT(1) = 3 | 0 << 2 | 29 << 8;
  BGCNT(2) = 1 | 0 << 2 | 30 << 8;
  ltx = lty = -999;
  tint = light;
  world_weather(wthr);
}

void world_light(int l) {
  light = (u8)l;
  tint = light;
  pal_dirty();
}

void world_weather(int w) {
  if (w >= 16) {
    world_light(w - 16);
    return;
  }
  wthr = (u8)w;
  BLDCNT = 0;
  DISPCNT = 0x1040 | 0x700;
  if (w) {
    const u8 *p = ASSET(weather_off[w]);
    dma_copy(HW_VRAM + 0xCC00, p, 64 * 32);
    u16 *m = MAPBLOCK(31);
    for (int i = 0; i < 1024; i++) {
      int x = i & 31, y = i >> 5;
      if (w == 8) {
        int c = x < 16 ? 15 - x : x - 16, r = y < 16 ? 15 - y : y - 16;
        m[i] = (u16)((96 + (c < 8 && r < 8 ? r * 8 + c : 63)) | (x < 16 ? 0x400 : 0) | (y < 16 ? 0x800 : 0) | 14 << 12);
      } else
        m[i] = (u16)((96 + (y & 7) * 8 + (x & 7)) | 14 << 12);
    }
    pal_load(224, (const u16 *)(p + 2048), 16);
    BGCNT(3) = (w == 8 ? 0 : 1) | 3 << 2 | 31 << 8;
    BLDCNT = 0x0008 | 0x3600 | 0x40;
    BLDALPHA = weather_mix[w];
    DISPCNT = 0x1040 | 0xF00;
  }
}

void world_reload(void) { // after battles and menus
  int pn = npal;
  u8 keep[13];
  mem_cpy(keep, palspr, 13);
  DISPCNT = SCREEN_OFF;
  gfx_init();
  npal = 0;
  for (int i = 0; i < pn; i++) pal_for(keep[i]);
  pal_load(256 + 13 * 16, (const u16 *)ASSET(A_EMOTEPAL), 16);
  dma_copy(HW_VRAM + 0x10000 + 32 * 512, ASSET(A_EMOTES), 64 * 32);
  setup_video();
  player_sprite();
  if (act[1].on) {
    act[1].spr = (u8)partner_sprite();
    act[1].pal = (u8)pal_for(act[1].spr);
  }
  objs_begin();
  music_play(M->music);
}

static u8 in_x, in_y, in_dir; // where and facing which way the player arrived on this map

void world_load(int map, int x, int y, int dir) {
  in_x = (u8)x;
  in_y = (u8)y;
  in_dir = (u8)dir;
  mapid = map;
  M = map_now(map);
  G.map = (u8)map;
  npal = 0;
  mem_set(act, 0, sizeof act);
  act[0].ent = 255;
  act[1].ent = 254;
  place(act, x, y, dir, G.look ? SPR_TULLY_B : SPR_TULLY_A);
  if (follow_on && G.nopal && !(M->flags & 2)) {
    place(act + 1, x, y, dir, partner_sprite());
  }
  mem_set(gone, 0, sizeof gone);
  wthr = M->weather;
  if (G.step >= STEP_RAIN && (M->flags & 4) && (wthr == 2 || wthr == 7 || (!wthr && ((G.time >> 14) + (u32)map) % 3 == 0)))
    wthr = 1;
  light = M->flags & 8 ? 1 : M->flags & 16 ? steps[G.step].light : 0;
  pan_x = pan_y = 0;
  shake_t = 0;
  instant = 1;
  world_refresh();
  instant = 0;
  world_reload();
  if (M->flags & 1) {
    G.home_map = (u8)map;
    G.home_x = (u8)x;
    G.home_y = (u8)y;
  }
  banner = 90;
  if (enter_scripts[map] != 0xFFFFFF) pending = enter_scripts[map] | 1u << 31;
  G.x = (u8)x;
  G.y = (u8)y;
  G.dir = (u8)dir;
  guide_reset();
}

int solid_at(int x, int y) {
  u8 a = attr(x, y);
  if (a == 1 || a == 2) return 1;
  for (int i = 2; i < NACT; i++)
    if (act[i].on && act[i].solid && !act[i].hid &&
        ((act[i].cx == x && act[i].cy == y) || (act[i].t && act[i].from_x == x && act[i].from_y == y)))
      return 1;
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type == E_BLOCK && x >= e->x && x < e->x + e->w && y >= e->y && y < e->y + e->h && cond_ok(e->cond)) return 1;
  }
  return 0;
}

static void step_to(Actor *a, int d, int dur, int turn) {
  a->from_x = a->cx;
  a->from_y = a->cy;
  a->cx = (s8)(a->cx + DX[d]);
  a->cy = (s8)(a->cy + DY[d]);
  if (turn) a->dir = (u8)d;
  a->dur = (u8)dur;
  a->t = 1;
  a->step ^= 1;
}

void walk_queue(Actor *a, u8 mv) {
  if (!a) return;
  if (a->qn == sizeof a->q && a->qi) { // make room
    for (int i = a->qi; i < a->qn; i++) a->q[i - a->qi] = a->q[i];
    a->qn = (u8)(a->qn - a->qi);
    a->qi = 0;
  }
  if (a->qn < sizeof a->q) a->q[a->qn++] = mv;
}

int walking(void) {
  for (int i = 0; i < NACT; i++)
    if (act[i].on && (act[i].t || act[i].qi < act[i].qn)) return 1;
  return 0;
}

static void actor_tick(Actor *a) {
  if (a->emot) a->emot--;
  if (a->t) {
    int k = a->t;
    a->x = (s16)(a->from_x * 16 + (a->cx - a->from_x) * 16 * k / a->dur);
    a->y = (s16)(a->from_y * 16 + (a->cy - a->from_y) * 16 * k / a->dur);
    if (++a->t > a->dur) {
      a->t = 0;
      a->x = (s16)(a->cx * 16);
      a->y = (s16)(a->cy * 16);
    }
  }
  if (a->hold) {
    a->hold--;
    return;
  }
  if (!a->t && a->qi < a->qn) {
    u8 m = a->q[a->qi];
    int d = m & 3, k = m >> 2 & 3; // k: 0 walk 1 run 2 face 3 hop back
    if (!script_on && k != 2 && !(m & Q_HOLD) && a->cx + DX[d] == act[0].cx && a->cy + DY[d] == act[0].cy && ++a->timer < 60) return; // after you
    a->qi++;
    if (m & Q_HOLD)
      a->hold = 11;
    else if (k == 2)
      a->dir = (u8)d;
    else {
      int dur = m & Q_BRISK ? 9 : k == 1 ? 6 : 12;
      Actor *f = act + 1;
      if (a == act && f->on && !f->hid && !f->t && f->qi >= f->qn && ABS(f->cx - a->cx) + ABS(f->cy - a->cy) == 1)
        step_to(f, a->cx > f->cx ? D_RIGHT : a->cx < f->cx ? D_LEFT : a->cy > f->cy ? D_DOWN : D_UP, dur, 1);
      if (!a->coming && !a->leave) stage(a, a->cx + DX[d], a->cy + DY[d], "walks into");
      if (a->coming) a->hid = 0;
      step_to(a, d, dur, k != 3);
    }
  }
  if (!a->t && a->qn && a->qi == a->qn) {
    a->qi = a->qn = a->coming = 0;
    if (a->leave) a->on = 0;
  }
}

static int near_player(Actor *a) { return ABS(a->cx - act[0].cx) + ABS(a->cy - act[0].cy); }

static u8 stray_hit;

static void npc_ai(Actor *a) {
  if (a->t || a->qn || script_on) return;
  if (a->timer) {
    a->timer--;
    return;
  }
  if (a->move == 9) {
    int d = near_player(a);
    if (d == 1 && !act[0].t) {
      stray_hit = a->ent + 1;
      a->timer = 200;
      return;
    }
    if (d <= 4 && a->emote != 7) {
      a->emote = 7;
      a->emot = 40;
      a->timer = 26;
      return;
    } // spotted you
    int dir = rnd_range(0, 3);
    if (d <= 5) {
      int ex = act[0].cx - a->cx, ey = act[0].cy - a->cy;
      dir = ABS(ex) > ABS(ey) ? (ex > 0 ? D_RIGHT : D_LEFT) : (ey > 0 ? D_DOWN : D_UP);
    } else
      a->emote = 0;
    int nx = a->cx + DX[dir], ny = a->cy + DY[dir];
    const Ent *e = M->ents + a->ent;
    a->dir = (u8)dir;
    if (!solid_at(nx, ny) && ABS(nx - e->x) <= 5 && ABS(ny - e->y) <= 5 && !(nx == act[0].cx && ny == act[0].cy) &&
        attr(nx, ny) < 3) {
      step_to(a, dir, d <= 5 ? 14 : 20, 1);
      a->timer = d <= 5 ? 3 : (u8)rnd_range(20, 70);
    } else
      a->timer = 16;
  } else if (a->move == 1) {
    a->dir = (u8)rnd_range(0, 3);
    a->timer = (u8)rnd_range(50, 200);
  } else if (a->move == 2) {
    int dir = rnd_range(0, 3), nx = a->cx + DX[dir], ny = a->cy + DY[dir];
    const Ent *e = M->ents + a->ent;
    a->dir = (u8)dir;
    a->timer = (u8)rnd_range(40, 160);
    if (!solid_at(nx, ny) && ABS(nx - e->x) <= 2 && ABS(ny - e->y) <= 2 && !(nx == act[0].cx && ny == act[0].cy) &&
        attr(nx, ny) == 0)
      step_to(a, dir, 16, 1);
  }
}

static void draw_bg(void) {
  int tx = cam_x >> 3, ty = cam_y >> 3;
  scroll[2] = scroll[4] = (u16)cam_x;
  scroll[3] = scroll[5] = (u16)(cam_y + (shake_t ? (shake_t & 2 ? 2 : -2) : 0));
  if (tx == ltx && ty == lty) return;
  ltx = tx;
  lty = ty;
  const u16 *g = (const u16 *)ASSET(M->ground), *o = (const u16 *)ASSET(M->over);
  int W = M->w * 2, H = M->h * 2;
  for (int y = ty; y < ty + 22; y++) {
    u16 *dg = shG + (y & 31) * 32, *dd = shO + (y & 31) * 32;
    for (int x = tx; x < tx + 32; x++) {
      int in = x >= 0 && y >= 0 && x < W && y < H;
      dg[x & 31] = in ? g[y * W + x] : 0;
      dd[x & 31] = in ? o[y * W + x] : 0;
    }
  }
  queue_copy(MAPBLOCK(29), shG, 2048);
  queue_copy(MAPBLOCK(30), shO, 2048);
}

static void drift(void) { // weather blows past; the lamp stays with whoever's carrying it
  if (wthr == 8) {
    scroll[6] = (u16)(120 - act[0].x + cam_x);
    scroll[7] = (u16)(124 - act[0].y + cam_y);
  } else if (wthr) {
    wx = (u16)(wx + weather_dx[wthr]);
    wy = (u16)(wy + weather_dy[wthr]);
    scroll[6] = (u16)(cam_x + (s16)wx / 4);
    scroll[7] = (u16)(cam_y + (s16)wy / 4);
  }
}

static void draw_actors(void) {
  objs_begin();
  u8 ord[NACT];
  int n = 0;
  for (int i = 0; i < NACT; i++) {
    Actor *a = act + i;
    if (!a->on || a->hid) continue;
    if (i == 1 && a->cx == act[0].cx && a->cy == act[0].cy && !a->t) continue;
    int sx = a->x - cam_x, sy = a->y - cam_y;
    if (sx < -32 || sx > 256 || sy < -32 || sy > 192) continue;
    int k = n++;
    while (k && act[ord[k - 1]].y < a->y) {
      ord[k] = ord[k - 1];
      k--;
    }
    ord[k] = (u8)i;
  }
  if (!script_on && G.o_guide) {
    int tx, ty, kd;
    if (guide(&tx, &ty, &kd)) {
      int bob = (int)(frames >> 3 & 3);
      bob = bob == 3 ? 1 : bob;
      int sx = tx * 16 - cam_x + 4, sy = ty * 16 - cam_y - (kd == 1 ? 24 : 8) - bob;
      sx = CLAMP(sx, 4, 228);
      sy = CLAMP(sy, 4, 148);
      obj_add(sx, sy, 0, 0, 512 + 32, 13, 0, 0, 0);
    }
  }
  for (int i = 0; i < n; i++) {
    Actor *a = act + ord[i];
    if (a->emot)
      obj_add(a->x - cam_x, a->y - cam_y - 24 - (a->emot > 32 ? 40 - a->emot : 4), 0, 1, 512 + (a->emote & 7) * 4, 13, 1, 0, 0);
  }
  for (int i = 0; i < n; i++) {
    Actor *a = act + ord[i];
    const Sprite *s = sprites + a->spr;
    int f = a->t ? (a->t * 2 > a->dur ? 0 : 1 + a->step) : 0, d = a->dir == D_LEFT ? 2 : a->dir;
    if (s->h == 16) {
      d = 0;
      f = (int)(frames >> 4 & 1);
    }
    int sz = s->w * s->h / 2, slot = ord[i] * 16;
    const u8 *src = ASSET(s->off) + (d * 3 + f) * sz;
    queue_copy(HW_VRAM + 0x10000 + slot * 32, src, (u32)sz);
    int x = a->x - cam_x, y = a->y - cam_y;
    int hop = a->hop;
    if (a->big)
      obj_add(x - 8, y - 17 - hop, 0, 2, slot, a->pal, 2, a->dir == D_LEFT, 0);
    else if (s->h == 16)
      obj_add(x, y - 2, 0, 1, slot, a->pal, 2, 0, 0);
    else
      obj_add(x, y - 17 - hop, 2, 2, slot, a->pal, 2, a->dir == D_LEFT, 0);
  }
}

static void hud(void) { // map name banner
  if (!banner) return;
  banner--;
  int w = cv_width(M->name) + 20;
  if (banner == 89) {
    cv_window(4, 4, w, 20);
    cv_center(4, w, 9, C_TEXT, M->name);
  }
  if (!banner) cv_fill(0, 0, 240, 28, 0);
}

void world_banner_off(void) {
  if (banner) {
    banner = 0;
    cv_fill(0, 0, 240, 28, 0);
  }
}

void world_frame(void) {
  for (int i = 0; i < NACT; i++)
    if (act[i].on) {
      if (i > 1) npc_ai(act + i);
      actor_tick(act + i);
    }
  if (shake_t) shake_t--;
  int cx = act[0].x - 112 + pan_x, cy = act[0].y - 76 + pan_y, mx = M->w * 16 - 240, my = M->h * 16 - 160;
  if (!pan_x && !pan_y) {
    cx = CLAMP(cx, 0, MAX(mx, 0));
    cy = CLAMP(cy, 0, MAX(my, 0));
  }
  if (mx < 0) cx = mx / 2;
  if (my < 0) cy = my / 2;
  cam_x = cx;
  cam_y = cy;
  if (++anim_t >= (M->flags & 64 ? 3 : 14)) { // 64: the map is a train or a boat under way
    anim_t = 0;
    const u8 *a = ASSET(M->anim);
    int n = *a++;
    static u8 ph;
    ph++;
    for (int i = 0; i < n; i++, a += 2) pal_src[a[0]] = anim_cols[(a[1] & 12) | ((a[1] + ph) & 3)];
    if (n) pal_dirty();
  }
  drift();
  draw_bg();
  draw_actors();
  hud();
  vsync();
  G.time++;
}

void world_pan(int dx, int dy, int fr) {
  int a = pan_x, b = pan_y;
  if (!dx && !dy) {
    dx = -a;
    dy = -b;
  }
  for (int i = 1; i <= fr; i++) {
    pan_x = a + dx * i / fr;
    pan_y = b + dy * i / fr;
    world_frame();
  }
}

static void go_warp(const Ent *e) {
  if (e->e == 1)
    sfx(SFX_DOOR);
  else
    sfx(SFX_STEPOUT);
  fade_out();
  world_load(e->a, e->b, e->c, e->d);
  world_frame();
  fade_in();
}

static int give_item(const Ent *e, int idx) { // ground pickups: flag a, kind b, id c
  SETFLAG(e->a);
  Actor *a = actor_of(idx);
  if (a) a->on = 0;
  give(e->b, e->c | e->d << 8, 1);
  return 1;
}

static int inside(const Ent *e, int x, int y) { return x >= e->x && x < e->x + e->w && y >= e->y && y < e->y + e->h; }

static int step_events(int fx, int fy) { // came from cell fx, fy; returns 1 if something happened
  Actor *p = act;
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type != E_WARP && e->type != E_TRIG) continue;
    if (p->cx < e->x || p->cx >= e->x + e->w || p->cy < e->y || p->cy >= e->y + e->h || !cond_ok(e->cond)) continue;
    if (e->type == E_WARP && inside(e, in_x, in_y) && inside(e, fx, fy) && p->dir != (in_dir ^ 1))
      continue; // still on the doormat we arrived on: only turning back leaves again
    if (e->type == E_WARP) {
      go_warp(e);
      return 1;
    }
    script_run(e->script);
    return 1;
  }
  return 0;
}

static void interact(void) {
  Actor *p = act;
  int x = p->cx + DX[p->dir], y = p->cy + DY[p->dir];
  if (attr(x, y) == 2) {
    int nx = x + DX[p->dir], ny = y + DY[p->dir];
    for (int i = 2; i < NACT; i++)
      if (act[i].on && act[i].cx == nx && act[i].cy == ny) {
        x = nx;
        y = ny;
        break;
      }
  }
  for (int i = 2; i < NACT; i++) {
    Actor *a = act + i;
    if (!a->on || a->hid || a->t || a->leave || a->cx != x || a->cy != y) continue;
    const Ent *e = M->ents + a->ent;
    if (e->type == E_STRAY) {
      stray_hit = a->ent + 1;
      return;
    }
    if (e->type == E_ITEM) {
      give_item(e, a->ent);
      return;
    }
    int od = a->dir, id = a->ent, mp = mapid;
    if (e->move != 4) a->dir = p->dir ^ 1;
    script_run(e->script);
    if (mp == mapid && a->on && a->ent == id && e->move == 0 && !a->qn && a->cx == e->x && a->cy == e->y) a->dir = (u8)od;
    return;
  }
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if ((e->type == E_SIGN || (e->type == E_BLOCK && e->script != 0xFFFFFF)) && x >= e->x && x < e->x + e->w && y >= e->y &&
        y < e->y + e->h && cond_ok(e->cond)) {
      script_run(e->script);
      return;
    }
  }
  if (act[1].on && act[1].cx == x && act[1].cy == y) {
    act[1].dir = p->dir ^ 1;
    script_run(SCR_PARTNER_CHAT);
    return;
  }
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type == E_SIGN && p->cx >= e->x && p->cx < e->x + e->w && p->cy >= e->y && p->cy < e->y + e->h && cond_ok(e->cond)) {
      script_run(e->script);
      return;
    }
  } // standing right on it
}

static void do_stray(void) {
  int id = stray_hit - 1;
  stray_hit = 0;
  Actor *a = actor_of(id);
  if (!a) return;
  const Ent *e = M->ents + id;
  a->dir = act[0].dir ^ 1;
  a->emote = 7;
  a->emot = 40;
  sfx(SFX_ALERT);
  for (int i = 0; i < 18; i++) world_frame();
  int r = battle_start(e->a, 1);
  if (r == 1) {
    actor_hide(id, AT_ONCE, 0);
  } else {
    a->timer = 250;
    a->emote = 0;
  }
}

void world_loop(void) { // never returns except for a soft reset
  for (;;) {
    Actor *p = act;
    AP(UI_WORLD);
    if (quit_game) {
      quit_game = 0;
      return;
    }
    world_frame();
    if (pending && !fade_level) {
      u32 s = pending & 0xFFFFFF;
      pending = 0;
      script_run(s);
      guide_reset();
      continue;
    }
    if (stray_hit) {
      do_stray();
      continue;
    }
    if (p->t || p->qn) continue;
    G.x = p->cx;
    G.y = p->cy;
    G.dir = p->dir;
    if (p->step != steps_since) {
      steps_since = p->step;
    }
    u8 at = attr(p->cx, p->cy);
    static u8 lx, ly, lm;
    if (lx != p->cx || ly != p->cy || lm != mapid) {
      int fx = lx, fy = ly;
      if (lm != mapid) {
        fx = p->cx;
        fy = p->cy;
      }
      lx = p->cx;
      ly = p->cy;
      lm = (u8)mapid;
      if (step_events(fx, fy)) {
        lx = act[0].cx;
        ly = act[0].cy;
        lm = (u8)mapid;
        continue;
      }
    }
    int d = -1, forced = 0;
    if (at >= 4 && at <= 7) {
      static const u8 cd[4] = {D_RIGHT, D_LEFT, D_UP, D_DOWN};
      d = cd[at - 4];
      forced = 1;
    } else if (at == 3) {
      d = p->dir;
      forced = 2;
      if (solid_at(p->cx + DX[d], p->cy + DY[d])) {
        d = -1;
        forced = 0;
      }
    }
    if (!forced) {
      if (pressed & K_START) {
        sfx(SFX_OPEN);
        world_banner_off();
        if (menu_main()) return;
        continue;
      }
      if (pressed & K_SEL) {
        menu_quest();
        continue;
      }
      if (pressed & K_A) {
        interact();
        continue;
      }
      if (pressed & K_R) {
        G.o_guide ^= 1;
        sfx(SFX_CURSOR);
        toast(G.o_guide ? "Guide arrow on" : "Guide arrow off");
        continue;
      }
      if (keys & K_DOWN)
        d = D_DOWN;
      else if (keys & K_UP)
        d = D_UP;
      else if (keys & K_LEFT)
        d = D_LEFT;
      else if (keys & K_RIGHT)
        d = D_RIGHT;
      if (d >= 0 && p->dir != d) {
        p->dir = (u8)d;
        if (idle > 6) {
          idle = 0;
          for (int i = 0; i < 3; i++) world_frame();
          continue;
        }
      }
    }
    if (d < 0) {
      if (idle < 255) idle++;
      continue;
    }
    idle = 0;
    int nx = p->cx + DX[d], ny = p->cy + DY[d];
    if (solid_at(nx, ny)) {
      if (forced) {
        world_frame();
        if (forced == 1) { /* pushed against a wall: allow leaving sideways */
          for (int k = 0; k < 4; k++)
            if (keys & (k == 0   ? K_DOWN
                        : k == 1 ? K_UP
                        : k == 2 ? K_RIGHT
                                 : K_LEFT) &&
                !solid_at(p->cx + DX[k], p->cy + DY[k])) {
              step_to(p, k, 8, 1);
              break;
            }
        }
      }
      continue;
    }
    int run = ((keys & K_B) != 0) ^ (G.o_run != 0);
    int dur = forced == 2 ? 6 : forced ? 8 : run ? 7 : 12;
    Actor *f = act + 1;
    if (f->on) {
      if (f->cx != p->cx || f->cy != p->cy) {
        int ex = p->cx - f->cx, ey = p->cy - f->cy;
        int fd = ABS(ex) > ABS(ey) ? (ex > 0 ? D_RIGHT : D_LEFT) : (ey > 0 ? D_DOWN : D_UP);
        if (ABS(ex) + ABS(ey) == 1)
          step_to(f, fd, dur, 1);
        else {
          f->cx = f->from_x = p->cx;
          f->cy = f->from_y = p->cy;
          f->x = p->x;
          f->y = p->y;
        }
      }
    }
    step_to(p, d, dur, forced != 1);
    actor_tick(p);
  }
}

// ---- route finder: flood fill on this map, then a search over the build-time graph of every exit ----
static EWRAM u8 blk[4096];
static EWRAM u16 wayq[1024];
static EWRAM u8 wayvia[1024];
EWRAM u8 navmap[4096];
EWRAM u16 nav_from[4096];
static u8 g_via, g_ok, g_map = 255, g_step, g_sub;
static s16 g_job = -1;

void guide_reset(void) { g_map = 255; }

// Where we stood the last time there was no way from there to the odd job being followed, a bit for each square. Without this the
// arrow sends you round in circles: in one room it gives up on the job and leads on with the story, and in the next it leads back.
static EWRAM u32 shut[128];
static u8 shut_map = 255, avoid;

void guide_news(void) { // something has changed: a door may have opened
  shut_map = 255;
  g_map = 255;
}

FAST int slide(int *x, int *y, int d, void (*pass)(int, int)) { // simulates ice and conveyor belts; returns final direction
  static const u8 cd[4] = {D_RIGHT, D_LEFT, D_UP, D_DOWN};
  for (int guard = 0; guard < 200; guard++) {
    int t = attr(*x, *y);
    if (t >= 4 && t <= 7)
      d = cd[t - 4];
    else if (t != 3)
      break;
    int nx = *x + DX[d], ny = *y + DY[d];
    if (nx < 0 || ny < 0 || nx >= M->w || ny >= M->h || (blk[CELL(nx, ny)] & 1)) break;
    if (pass) pass(*x, *y);
    *x = nx;
    *y = ny;
    if (blk[CELL(nx, ny)] & 2) break;
  }
  return d;
}

static void nav_pass(int x, int y) {
  if (!navmap[CELL(x, y)]) navmap[CELL(x, y)] = 16;
}

FAST void nav_flood(void) { // marks every cell the player can get to from here
  int w = M->w, h = M->h;
  const u8 *at = ASSET(M->attr);
  mem_set(navmap, 0, sizeof navmap);
  for (int y = 0; y < h; y++)
    for (int x = 0; x < w; x++) {
      int t = at[y * w + x];
      blk[CELL(x, y)] = (u8)(t == 1 || t == 2);
    }
  for (int i = 2; i < NACT; i++)
    if (act[i].on && !act[i].hid && !act[i].leave && act[i].move != 9 && act[i].move != 2 && act[i].cx >= 0 && act[i].cy >= 0 && act[i].cx < w && act[i].cy < h)
      blk[CELL(act[i].cx, act[i].cy)] = 1;
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type == E_BLOCK && cond_ok(e->cond))
      for (int y = e->y; y < e->y + e->h; y++)
        for (int x = e->x; x < e->x + e->w; x++) blk[CELL(x, y)] = 1;
  }
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type != E_WARP || !cond_ok(e->cond)) continue;
    if (inside(e, act[0].cx, act[0].cy)) continue;
    for (int y = e->y; y < e->y + e->h; y++)
      for (int x = e->x; x < e->x + e->w; x++) blk[CELL(x, y)] |= 2;
  } // you can reach an exit but not walk across it
  int a = 0, b = 0, s = CELL(act[0].cx, act[0].cy);
  navmap[s] = 32;
  nav_from[s] = (u16)s;
  nq_[b++] = (u16)s;
  while (a < b) {
    int c = nq_[a++], x = c & 63, y = c >> 6;
    if (blk[c] & 2) continue;
    for (int d = 0; d < 4; d++) {
      int nx = x + DX[d], ny = y + DY[d];
      if (nx < 0 || ny < 0 || nx >= w || ny >= h || (blk[CELL(nx, ny)] & 1)) continue;
      if (at[ny * w + nx] >= 3) slide(&nx, &ny, d, nav_pass);
      int k = CELL(nx, ny);
      if (navmap[k] && navmap[k] != 16) continue;
      navmap[k] = (u8)(1 + d);
      nav_from[k] = (u16)c;
      nq_[b++] = (u16)k;
    }
  }
}

static int ent_reached(const Ent *e) {
  for (int y = e->y; y < e->y + e->h; y++)
    for (int x = e->x; x < e->x + e->w; x++) {
      if (navmap[CELL(x, y)]) return 1;
      if (e->type == E_LINK)
        for (int d = 0; d < 4; d++) {
          int nx = x + DX[d], ny = y + DY[d];
          if (attr(nx, ny) == 2) { // somebody behind a counter
            nx += DX[d];
            ny += DY[d];
          }
          if (nx >= 0 && ny >= 0 && nx < 64 && ny < 64 && navmap[CELL(nx, ny)]) return 1;
        }
    }
  return 0;
}

static struct {
  u8 map, x, y, n;
  u16 src;
} goal;

static int goal_has(int way) {
  for (int i = 0; i < goal.n; i++)
    if (step_src[goal.src + i] == way) return 1;
  return 0;
}

static u8 g_tx, g_ty;

static void aim_at(const Ent *e) { // the reachable bit of an exit closest to its middle
  int mx = e->x + e->w / 2, my = e->y + e->h / 2, best = 999;
  g_tx = (u8)mx;
  g_ty = (u8)my;
  if (e->type != E_WARP) return;
  for (int y = e->y; y < e->y + e->h; y++)
    for (int x = e->x; x < e->x + e->w; x++) {
      int d = ABS(x - mx) + ABS(y - my);
      if (navmap[CELL(x, y)] && d < best) {
        best = d;
        g_tx = (u8)x;
        g_ty = (u8)y;
      }
    }
}

static void route(void) {
  g_ok = 0;
  mem_set(wayvia, 255, sizeof wayvia);
  int a = 0, b = 0, k = way_first[mapid];
  if (goal.map == mapid)
    for (int y = goal.y ? goal.y - 1 : 0; y <= goal.y + 1; y++)
      for (int x = goal.x ? goal.x - 1 : 0; x <= goal.x + 1; x++)
        if (navmap[CELL(x, y)]) {
          g_ok = 2;
          return;
        }
  if (goal.map == mapid)
    for (int d = 0; d < 4; d++) {
      int x = goal.x + DX[d], y = goal.y + DY[d], nx = x + DX[d], ny = y + DY[d];
      if (attr(x, y) == 2 && nx >= 0 && ny >= 0 && nx < 64 && ny < 64 && navmap[CELL(nx, ny)]) {
        g_ok = 2;
        return;
      }
    } // across a counter
  for (int i = 0; i < M->ne; i++) {
    const Ent *e = M->ents + i;
    if (e->type != E_WARP && e->type != E_LINK) continue;
    if (cond_ok(e->cond) && ent_reached(e)) {
      wayvia[k] = (u8)i;
      wayq[b++] = (u16)k;
    }
    k++;
  }
  while (a < b) {
    int c = wayq[a++];
    const Way *q = ways + c;
    if (q->map == mapid && navmap[CELL(q->x, q->y)]) continue; /* leads straight back to where we already are */
    if (avoid && q->map == shut_map && shut[CELL(q->x, q->y) >> 5] >> (CELL(q->x, q->y) & 31) & 1) continue;
    if (goal_has(c)) {
      g_ok = 1;
      g_via = wayvia[c];
      aim_at(M->ents + g_via);
      return;
    }
    for (int i = 0; i < q->n; i++) {
      int v = way_links[q->first + i];
      if (wayvia[v] == 255 && cond_ok(ways[v].cond)) {
        wayvia[v] = wayvia[c];
        wayq[b++] = (u16)v;
      }
    }
  }
}

u8 guide_via; // the arrow is only pointing at a hint, because the real goal can't be reached yet

const Ent *guide_ent(void) { return g_ok == 1 ? M->ents + g_via : 0; } // the way out the arrow points at

static int job_has(int i, int f) { // does job i start from flag f?
  for (int k = 0; k < 5; k++)
    if (f && jobs[i].from[k] == f) return 1;
  return 0;
}

static int job_asked(int i, int deep) { // everything that comes before it in the same story is done
  for (int k = 0; k < 5; k++)
    if (jobs[i].from[k] && !FLAG(jobs[i].from[k])) return 0;
  for (int k = 0; deep && k < n_jobs; k++)
    if (job_has(i, jobs[k].to) && !job_asked(k, deep - 1)) return 0;
  return 1;
}

int job_open(int i) { return !FLAG(jobs[i].to) && job_asked(i, 20); } // somebody's asked, and it isn't done

static int job_next(int i) { // what to follow when this one's done: whatever it leads to, or another from the same hand
  for (int pass = 0; pass < 2; pass++)
    for (int k = 0; k < n_jobs; k++)
      if (jobs[k].sub != 255 && (pass ? job_has(k, jobs[i].from[0]) : job_has(k, jobs[i].to)) && job_open(k)) return k + 1;
  return 0;
}

static int job_now(void) { // the odd job being followed, or -1 to follow the story
  if (G.track && (G.track > n_jobs || FLAG(jobs[G.track - 1].to))) G.track = (u8)(G.track > n_jobs ? 0 : job_next(G.track - 1));
  return G.track - 1;
}

static int there_now(const Sub *q) { // is the person or thing there today?
  const Map *m = maps + q->map;
  int any = 0;
  for (int i = 0; i < m->ne; i++) {
    const Ent *e = m->ents + i;
    if (e->type == E_WARP || e->type == E_LINK || e->type == E_BLOCK || q->x < e->x || q->x >= e->x + e->w || q->y < e->y || q->y >= e->y + e->h)
      continue;
    if (cond_ok(e->cond)) return 1;
    any = 1;
  }
  return !any; // just somewhere to go
}

int job_place(int i) { // people get about: the first of this job's places where it can be done today, or -1
  const Job *j = jobs + i;
  for (int k = 0; k < j->places && G.step >= j->step; k++)
    if (there_now(subs + j->sub + k)) return j->sub + k;
  return -1;
}

u8 guide_job; // the arrow is leading to an odd job, not along the story

static void aim(int map, int x, int y, int n, int src) {
  goal.map = (u8)map;
  goal.x = (u8)x;
  goal.y = (u8)y;
  goal.n = (u8)n;
  goal.src = (u16)src;
  route();
}

int job_ready(int i) { // can anything be done about it yet?
  if (jobs[i].sub == 255) return G.step >= jobs[i].step;
  int p = job_place(i);
  if (p < 0) return 0;
  const Sub *q = subs + p;
  nav_flood();
  avoid = G.track == i + 1;
  aim(q->map, q->x, q->y, q->nsrc, q->src);
  avoid = 0;
  int ok = g_ok != 0;
  guide_reset();
  return ok;
}

int guide(int *tx, int *ty, int *kind) { // kind 1 = the goal itself, 2 = an exit on the way, 3 = someone who takes you there
  const Step *s = steps + G.step;
  int job = job_now(), sub = 0, p;
  if (s->map == 255 && job < 0) return 0;
  while (sub < n_subs && !(subs[sub].step == G.step && !FLAG(subs[sub].flag))) sub++;
  if (g_map != mapid || g_step != G.step || g_sub != sub || g_job != job) {
    if (g_step != G.step || g_job != job) shut_map = 255;
    g_map = (u8)mapid;
    g_step = G.step;
    g_sub = (u8)sub;
    g_job = (s16)job;
    nav_flood();
    guide_via = guide_job = 0;
    g_ok = 0;
    if (job >= 0 && (p = job_place(job)) >= 0) {
      const Sub *q = subs + p;
      avoid = 1;
      aim(q->map, q->x, q->y, q->nsrc, q->src);
      avoid = 0;
      guide_job = g_ok != 0;
      if (!g_ok) { // no way there yet: carry on with the story
        shut_map = (u8)mapid;
        mem_set(shut, 0, sizeof shut);
        for (int c = 0; c < 4096; c++)
          if (navmap[c]) shut[c >> 5] |= 1u << (c & 31);
      } else if (shut_map == mapid)
        shut_map = 255;
    }
    if (!g_ok && s->map != 255) {
      const Sub *q = subs + sub;
      if (sub < n_subs)
        aim(q->map, q->x, q->y, q->nsrc, q->src);
      else
        aim(s->map, s->x, s->y, s->nsrc, s->src);
      if (!g_ok && s->map2 != 255 && !(M->flags & 32)) {
        guide_via = 1;
        aim(s->map2, s->x2, s->y2, s->nsrc2, s->src2);
      }
    }
  }
  if (!g_ok) return 0;
  if (g_ok == 2) {
    *tx = goal.x;
    *ty = goal.y;
    *kind = 1;
    for (int i = 0; i < M->ne; i++)
      if (M->ents[i].type == E_NPC && M->ents[i].x == goal.x && M->ents[i].y == goal.y && cond_ok(M->ents[i].cond)) {
        Actor *a = actor_of(i);
        if (a) {
          *tx = a->cx;
          *ty = a->cy;
        }
      }
    return 1;
  }
  const Ent *e = M->ents + g_via;
  *tx = g_tx;
  *ty = g_ty;
  *kind = e->type == E_LINK ? 3 : 2;
  return 1;
}

void actor_tick_ext(int i) {
  if (act[i].on) actor_tick(act + i);
}

void world_draw_ext(void) {
  if (shake_t) shake_t--;
  draw_bg();
  draw_actors();
  drift();
}
