// 3-a-side timeline battles. Rules are separate from presentation so balance can be simulated headless.
#include "battle.h"
#if defined(AUTOPILOT) && DESKTOP
#include <stdio.h>
#include <stdlib.h>
#endif
#include "gfx.h"
#include "audio.h"
#include "menu.h"
#include "world.h"

enum { PH_REC, PH_READY, PH_WIND, PH_OUT };

enum { HEAD, RARM, LARM, LEGS, FOCUS, FLASH0 };

typedef struct {
  u8 side, slot, part[4], kind, gem, phase, cmd, tgt, tpart, uses, lv, open, setb, star, used[4], lost;
  s16 hp[4], mhp[4];
  u8 skill[4], tune[4];
  s32 pos, inc;
  s16 flash, rust, stun, slow, mark, shield, boost, cover, trap;
  const char *name;
  s16 x, y, ox, oy;
  u8 pose, bright, dirty, hide, shake;
  u16 bob;
} Bot;

static Bot B[6];
static u8 sim, terr, over, can_flee, last_act, last_pow, spd_opt, handicap, autoplay, fled;
static int acts, clockt;
static u32 srnd;
static const Team *T;
static Team fitted;

static const Team *match_up(const Team *t) {
  int lv = 0, top = 0;
  if (t->you == -99) return t;
  for (int i = 0; i < 3; i++)
    if (G.team[i].opal != 255) lv = MAX(lv, G.opal[G.team[i].opal].lv);
  for (int i = 0; i < t->n; i++) top = MAX(top, t->f[i].lv);
  int up = MIN(lv + t->you, 60) - top;
  if (up <= 0) return t;
  mem_cpy(&fitted, t, sizeof fitted);
  for (int i = 0; i < t->n; i++) fitted.f[i].lv = (u8)(t->f[i].lv + up);
  fitted.money = (u16)(t->money + t->money * up / top);
  return &fitted;
}
static EWRAM u8 cbuf[64 * 64], tbuf[6][64 * 64];

static int R(int a, int b) {
  if (!sim) return rnd_range(a, b);
  srnd = srnd * 1103515245u + 12345u;
  return a + (int)((srnd >> 12) % (u32)(b - a + 1));
}

static int alive(const Bot *b) { return b->phase != PH_OUT; }

static int exposed(const Bot *b) { return b->hp[1] <= 0 || b->hp[2] <= 0 || b->hp[3] <= 0; }

static const Part *pt(const Bot *b, int s) { return &parts[b->part[s]]; }

static int fit(const Bot *b) { return 100 + terrain_fit[pt(b, LEGS)->act][terr] * 10; }

static int temper(const Bot *b) { return opal_kinds[b->kind].temper; }

static int speed_pct(const Bot *b) {
  int s = (62 + pt(b, LEGS)->pow) * fit(b) / 100;
  if (b->hp[LEGS] <= 0) s = s * 55 / 100;
  if (b->boost) s = s * 135 / 100;
  if (b->slow) s = s * 60 / 100;
  if (temper(b) == 3) s = s * 108 / 100;
  return MAX(s, 20);
}

static void set_phase(Bot *b, int ph, int cost) {
  b->phase = (u8)ph;
  b->pos = 0;
  b->inc = 16000 * speed_pct(b) / (100 * (26 + 15 * cost));
  if (b->inc < 1) b->inc = 1;
}

static int evade(const Bot *b) {
  if (b->hp[LEGS] <= 0 || b->stun) return 0;
  int e = pt(b, LEGS)->acc * fit(b) / 100;
  if (b->slow) e /= 2;
  if (b->phase == PH_REC) e = e * 2 / 3;
  return b->open ? 0 : e;
}

static int is_attack(int k) { return k >= AK_JAB && k <= AK_DRAIN; }

static int screen(const Bot *t) {
  int n = 0;
  if (t->slot) return 0;
  for (int i = 0; i < 6; i++)
    if (B[i].side == t->side && B[i].slot && alive(B + i)) n++;
  return n == 2 ? 18 : n ? 8 : 0;
}

#define HEADSHOT 20 // aiming for the head costs accuracy

static int hit_pct(const Bot *a, int s, const Bot *t) {
  const Part *p = pt(a, s);
  int k = actions[p->act].kind;
  if (k == AK_MISSILE || k == AK_BLAST) return 100;
  int h = p->acc + a->skill[actions[p->act].skill] / 3 - evade(t) - screen(t) + (t->mark ? 20 : 0) + (a->setb ? 5 : 0) +
          (temper(a) == 4 ? 8 : 0);
  if (a->side == 0 && handicap) h += 6;
  return CLAMP(h, 15, 99);
}

static const u8 foe_pct[4] = {76, 86, 94, 100}; // how hard opponents fight, by rank: mucking about .. champion
#if defined(AUTOPILOT) && DESKTOP
static int team_might(void) {
  static int m[256], init;
  if (!init) {
    init = 1;
    for (int i = 0; i < 256; i++) m[i] = -1;
    const char *f = getenv("AP_BALANCE");
    FILE *h = f ? fopen(f, "r") : 0;
    int i, v;
    while (h && fscanf(h, "%d %d", &i, &v) == 2) m[i & 255] = v;
    if (h) fclose(h);
  }
  int v = T >= teams && T < teams + N_TEAMS ? m[T - teams] : -1; // not for a team made up on the spot
  return v < 0 ? T->might : v;
} // lets the balance test try values without a rebuild
#else
static int team_might(void) { return T->might; }
#endif
static int might(void) { return (foe_pct[T->ai] - 10 * handicap) * team_might() / 100; }

static int base_dmg(const Bot *a, int s) {
  const Part *p = pt(a, s);
  int d = p->pow * (100 + 6 * a->tune[s]) / 100 * (100 + a->skill[actions[p->act].skill] * 3 / 2) / 100;
  if (a->setb) d = d * 110 / 100;
  if (temper(a) == 1 && exposed(a)) d = d * 118 / 100;
  if (a->side == 1) d = d * might() / 100;
  return d;
}

static void odds(const Bot *a, int s, const Bot *t, int w[4]) {
  (void)a;
  (void)s;
  static const u8 bw[4] = {2, 3, 3, 3};
  for (int i = 0; i < 4; i++) w[i] = t->hp[i] > 0 && (i || exposed(t)) ? bw[i] : 0;
}

static int pick_part(const Bot *a, int s, const Bot *t) {
  int w[4];
  odds(a, s, t, w);
  int sum = w[0] + w[1] + w[2] + w[3], r = R(0, MAX(sum - 1, 0));
  for (int i = 0; i < 4; i++) {
    if (r < w[i]) return i;
    r -= w[i];
  }
  return exposed(t) ? 0 : 3;
}

static int count_side(int side) {
  int n = 0;
  for (int i = 0; i < 6; i++)
    if (B[i].side == side && alive(B + i)) n++;
  return n;
}

// ---------------- presentation ----------------
FAST static void blit(u8 *d, const u8 *s, int w, int h, const u8 *lut) {
  for (int y = 0; y < h; y++, d += 64)
    for (int x = 0; x < w; x++, s++) {
      u32 c = *s;
      if (c) d[x] = lut ? lut[c] : (u8)c;
    }
}

FAST static void totiles(u32 *d, const u8 *s) {
  for (int ty = 0; ty < 8; ty++)
    for (int tx = 0; tx < 8; tx++) {
      const u32 *p = (const u32 *)(s + ty * 512 + tx * 8);
      for (int r = 0; r < 8; r++, p += 16) {
        *d++ = p[0];
        *d++ = p[1];
      }
    }
}

static u8 lutb[256], lutd[256], lut_ok;

static void luts(void) {
  if (lut_ok) return;
  lut_ok = 1;
  for (int c = 1; c < 256; c++) {
    int t = (c - 1) % 6, r = c - t;
    lutb[c] = (u8)(r + MIN(t + 2, 5));
    lutd[c] = (u8)(r + MAX(t - 2, 0));
  }
}

static void put(u8 *buf, const Img *im, const u8 *lut) {
  if (im->w) blit(buf + im->y * 64 + im->x, ASSET(im->off), im->w, im->h, lut);
}

void compose_robot(u8 *d, const u8 *p, const u8 *brk, int gem, int pose,
                   int bright) { // painter's order: far arm, legs, body, head, near arm
  luts();
  dma_fill(d, 0, 4096);
  const u8 *l = bright ? lutb : 0;
#define LT(i) (brk && brk[i] ? lutd : l)
  if (p[2] != NOPART) put(d, &models[p[2] / 4].arm[1][pose == 2], LT(2));
  if (p[3] != NOPART) put(d, &models[p[3] / 4].legs[pose != 0], LT(3));
  put(d, &torsos[gem], l);
  if (p[0] != NOPART) put(d, &models[p[0] / 4].head, LT(0));
  if (p[1] != NOPART) put(d, &models[p[1] / 4].arm[0][pose == 1], LT(1));
}

void robot_to_vram(const u8 *b, int tile) {
  static EWRAM u32 tmp[1024];
  totiles(tmp, b);
  dma_copy(HW_VRAM + 0x10000 + tile * 32, tmp, 4096);
}

static void refresh(int i) {
  Bot *b = B + i;
  u8 br[4];
  for (int k = 0; k < 4; k++) br[k] = b->hp[k] <= 0;
  compose_robot(cbuf, b->part, br, b->gem, b->pose, b->bright);
  totiles((u32 *)tbuf[i], cbuf);
  queue_copy(HW_VRAM + 0x10000 + i * 4096, tbuf[i], 4096);
  b->dirty = 0;
}

typedef struct {
  s16 x, y, vx, vy;
  u8 fx, t, flip, n;
} Spark;

static Spark sp[16];

static void fxput(int id, int x, int y, int flip) {
  const Fx *f = &fxs[id];
  obj_add(x - f->w / 2, y - f->h / 2, f->shape, f->size, 816 + f->tile, 15, 1, flip, 0);
}

// The faster the fight, the quieter the picture, or it would flash more than three times a second (tests/flicker.py
// measures it). 0: everything; 1: no white glow or smoke; 2: no bursts of light either. Long lunges are for 1x only.
static int calm(void) { return MIN(spd_opt + G.o_flash, 2); }

static void spark(int id, int x, int y, int vx, int vy, int life) {
  if (calm() && id >= FX_SMOKE && id < FX_SMOKE + 3) return;
  if (calm() == 2 && (id <= FX_SLASH || id == FX_SHIELD)) return; // blasts, smoke, hits and slashes come first in the sheet
  for (int i = 0; i < 16; i++)
    if (!sp[i].t) {
      sp[i] = (Spark){(s16)(x * 8), (s16)(y * 8), (s16)vx, (s16)vy, (u8)id, (u8)life, 0, 1};
      return;
    }
}

static int num_v = -1, num_x, num_y, num_t, num_w;
static u8 cursor_on;

static void draw(void) {
  objs_begin();
  for (int i = 0; i < 16; i++)
    if (sp[i].t) {
      Spark *s = sp + i;
      fxput(s->fx, s->x >> 3, s->y >> 3, s->flip);
      s->x += s->vx;
      s->y += s->vy;
      s->t--;
    }
  if (num_t > 0) {
    char b[8];
    str_num(b, ABS(num_v));
    int n = str_len(b), y = num_y - (num_t > 30 ? (44 - num_t) / 2 : 7);
    if (num_w) fxput(num_w, num_x, y - 10, 0);
    if (num_v != 9999)
      for (int k = 0; k < n; k++) fxput(FX_DIGIT + b[k] - '0' + (num_v < 0 ? 10 : 0), num_x - n * 4 + k * 8 + 4, y, 0);
    num_t--;
  }
  if (cursor_on) {
    Bot *t = B + cursor_on - 1;
    fxput(FX_CURSOR, t->x, t->y - 62 + (int)(frames >> 3 & 1), 0);
  }
  static const u8 order[6] = {2, 5, 0, 3, 1, 4}; // front rows first
  for (int k = 0; k < 6; k++) {
    int i = order[k];
    Bot *b = B + i;
    if (b->dirty) refresh(i);
    if (b->hide) continue;
    int x = b->x + b->ox, y = b->y + b->oy;
    if (b->shake) { // knocked back once, and steps up again
      int k = b->shake--;
      x += (k > 9 ? 13 - k : k / 2) * (b->side ? 1 : -1) >> (spd_opt == 2);
    }
    if (alive(b)) y += ((frames + (u32)i * 23) >> 4 & 3) == 3 ? 1 : 0;
    obj_add(x - 32, y - 60, 0, 3, i * 128, 0, 2, b->side, 1);
  }
  obj_blend = spd_opt == 2; // bright icons racing over the black bar flash too much, so they're fainter at 4x
  for (int i = 0; i < 6; i++) {
    Bot *b = B + i;
    if (!alive(b)) continue;
    int p = b->phase == PH_REC ? b->pos / 160 : b->phase == PH_READY ? 100 : 100 + b->pos / 160;
    obj_add(12 + p, b->side ? 1 : -1, 0, 1, 768 + i * 8, 0, 1, b->side, 1);
  }
  obj_blend = 0;
  clockt++;
}

static void bframe(void) {
  AP_BACK(UI_BATTLE, UI_LOST);
  draw();
  vsync();
}

static int an(int n) {
  int s = spd_opt == 2 ? 4 : spd_opt == 1 ? 2 : 1;
  n /= s;
  return n < 1 ? 1 : n;
}

static void shine(Bot *b, int on) {
  b->bright = (u8)(on && !calm());
  b->dirty = 1;
}

static void hold(int n) {
  n = an(n);
  while (n-- > 0) bframe();
}

static void pips(void) {
  for (int i = 0; i < 6; i++) {
    Bot *b = B + i;
    int x = b->x - 17, y = b->y + 3;
    if (!alive(b)) {
      cv_fill(x - 8, y - 2, 44, 7, 0);
      continue;
    }
    for (int k = 0; k < 4; k++) {
      int f = b->hp[k] <= 0 ? 0 : 1 + b->hp[k] * 6 / MAX(b->mhp[k], 1);
      cv_fill(x + k * 9, y, 8, 4, C_BLACK);
      if (f)
        cv_fill(x + k * 9 + 1, y + 1, MIN(f, 6), 2,
                b->hp[k] * 2 > b->mhp[k]   ? C_GREEN
                : b->hp[k] * 4 > b->mhp[k] ? C_GOLD
                                           : C_RED);
    }
    if (!b->slot) cv_text(x - 7, y - 2, C_GOLD, "\x0c");
  }
}

static void timeline(void) {
  cv_fill(0, 0, 240, 16, 0);
  cv_fill(20, 7, 200, 3, C_BLACK);
  cv_fill(21, 8, 99, 1, C_EDGE2);
  cv_fill(121, 8, 98, 1, C_ORANGE);
  cv_fill(119, 3, 3, 11, C_BLACK);
  cv_fill(120, 4, 1, 9, C_TEXT);
  cv_fill(218, 3, 3, 11, C_BLACK);
  cv_fill(219, 4, 1, 9, C_RED);
}

static u8 panel_up;

static void panel(void) {
  if (!panel_up) {
    panel_up = 1;
    cv_window(0, 112, 240, 48);
  } else
    cv_fill(3, 115, 234, 42, C_WIN);
}

static void msg(const char *s) {
  panel();
  cv_text(10, 120, C_TEXT, s);
}

static char mb[96];

static void msg3(const char *a, const char *b, const char *c) {
  char *p = str_cpy(mb, a);
  p = str_cpy(p, b);
  str_cpy(p, c);
  msg(mb);
}

static void number(const Bot *t, int v, int word) {
  num_v = v;
  num_x = t->x;
  num_y = t->y - 40;
  num_t = 44;
  num_w = word;
}

static void flash_move(Bot *b, int tx, int ty, int n) {
  int sx = b->ox, sy = b->oy;
  n = an(n);
  for (int i = 1; i <= n; i++) {
    b->ox = (s16)(sx + (tx - sx) * i / n);
    b->oy = (s16)(sy + (ty - sy) * i / n);
    bframe();
  }
}

static void boom(const Bot *t, int big) {
  sfx(big ? SFX_BOOM : SFX_BREAK);
  for (int f = 0; f < 4; f++) {
    spark(FX_BOOM + f, t->x + (f & 1 ? 6 : -4), t->y - 28 + (f & 2 ? 6 : -6), 0, 0, an(7));
    for (int i = 0; i < an(6); i++) bframe();
  }
  for (int i = 0; i < 4; i++) spark(FX_SMOKE + i % 3, t->x - 12 + i * 8, t->y - 22 - i * 3, (i - 2) * 2, -6, an(24));
}

static void anim_attack(Bot *b, Bot *t, int s, int fx) { // wind up + travel
  int dir = b->side ? -1 : 1, near = ABS(t->x - b->x) - 40, up = t->y - b->y;
  if (spd_opt) near = spd_opt == 2 ? 3 : 9, up = 0;
  b->pose = s == LARM ? 2 : 1;
  if (s == HEAD) b->pose = 0;
  b->dirty = 1;
  sfx(SFX_CHARGE);
  b->ox = (s16)(-dir * 4);
  hold(8);
  int mx = b->x + dir * 26, my = b->y - (s == HEAD ? 48 : 32);
  if (fx == 0 || fx == 1 || fx == 2) {
    flash_move(b, dir * near, up, 10);
    sfx(fx == 1 ? SFX_SLASH : fx == 2 ? SFX_SMASH : SFX_PUNCH);
    spark(fx == 1 ? FX_SLASH : FX_HIT, t->x - dir * 4, t->y - 30, 0, 0, an(10));
    if (b->side)
      for (int i = 0; i < 16; i++)
        if (sp[i].t && sp[i].fx == FX_SLASH) sp[i].flip = 1;
  } else if (fx >= 3 && fx <= 7) {
    int id = fx == 3   ? FX_BULLET
             : fx == 4 ? FX_SHELL
             : fx == 5 ? FX_ROCKET
             : fx == 6 ? FX_ORB
                       : FX_NET,
        n = fx == 3 ? 3 : 1, fr = an(fx == 4 || fx == 7 ? 16 : 12);
    flash_move(b, dir * 6, 0, 4);
    for (int k = 0; k < n; k++) {
      sfx(fx == 3 ? SFX_SHOT : fx == 4 ? SFX_CANNON : fx == 5 ? SFX_ROCKET : SFX_ZAP);
      b->ox = (s16)(dir * 2);
      for (int i = 0; i < 16; i++)
        if (!sp[i].t) {
          sp[i] = (Spark){(s16)(mx * 8),
                          (s16)(my * 8),
                          (s16)((t->x - mx) * 8 / fr),
                          (s16)((t->y - 30 - my) * 8 / fr),
                          (u8)id,
                          (u8)fr,
                          (u8)b->side,
                          1};
          break;
        }
      for (int i = 0; i < (k < n - 1 ? an(5) : fr); i++) bframe();
    }
  } else if (fx == 8) {
    sfx(SFX_BEAM);
    int n = an(18);
    for (int f = 0; f < n; f++) {
      draw();
      for (int k = 0; k < 12; k++)
        fxput(FX_BEAM, mx + (t->x - mx) * k / 11, my + (t->y - 30 - my) * k / 11 + ((f + k) & 2 ? 1 : 0), 0);
      vsync();
    }
  } else {
    sfx(SFX_ZAP);
    hold(10);
  }
}

static void anim_back(Bot *b) {
  flash_move(b, 0, 0, 8);
  b->pose = 0;
  b->dirty = 1;
}

static void glow(Bot *b, int fx, int snd) {
  sfx(snd);
  shine(b, 1);
  for (int i = 0; i < 4; i++) {
    spark(fx, b->x - 15 + i * 10, b->y - 12 - (i & 1) * 16, 0, -7, an(22));
    for (int k = 0; k < an(4); k++) bframe();
  }
  shine(b, 0);
  hold(8);
}

// ---------------- rules ----------------
static void ko(Bot *t) {
  t->phase = PH_OUT;
  t->lost = 1;
  if (!sim) {
    msg3(t->name, " is down!", "");
    boom(t, 1);
    t->hide = 1;
    pips();
    hold(14);
  }
  if (!t->slot)
    over = (u8)(t->side ? 1 : 2);
  else if (!count_side(t->side))
    over = (u8)(t->side ? 1 : 2);
}

#define TIRED 90 // after this many moves everyone starts to wobble, so no fight can drag on for ever

static int hurt(Bot *a, Bot *t, int p, int d, int pierce) { // returns damage dealt
  if (acts > TIRED) d = d * (100 + (acts - TIRED) * 5) / 100;
  int g = MIN(pt(t, LEGS)->wind, 40);
  if (t->hp[LEGS] <= 0) g = 0;
  if (!pierce) d = d * (100 - g) / 100;
  if (t->shield && !pierce) d /= 2;
  if (t->cover) d = d * 7 / 10;
  if (temper(t) == 2) d = d * 9 / 10;
  if (t->phase == PH_WIND && t->cmd == FOCUS) d = d * 6 / 10;
  d = MAX(d, 1);
  int over_ = d - t->hp[p];
  if (temper(t) == 7 && p == HEAD && over_ >= 0 && !t->star) {
    t->star = 1;
    t->hp[HEAD] = 1;
    return d;
  }
  t->hp[p] = (s16)MAX(0, t->hp[p] - d);
  t->flash = (s16)MIN(100, t->flash + 4 + d * 20 / MAX(t->mhp[p], 1));
  if (a) a->flash = (s16)MIN(100, a->flash + 7);
  if (!sim) {
    t->shake = 12;
    t->dirty = 1;
    pips();
  }
  if (!t->hp[p]) {
    if (!sim) {
      static const char *const pn[4] = {"head", "right arm", "left arm", "legs"};
      sfx(SFX_BREAK);
      for (int i = 0; i < 4; i++) spark(FX_SMOKE + i % 3, t->x - 9 + i * 6, t->y - 30, (i * 2 - 3) * 2, -5, an(20));
      char *q = str_cpy(mb, t->name);
      q = str_cpy(q, "'s ");
      q = str_cpy(q, pn[p]);
      str_cpy(q, " broke!");
      msg(mb);
      number(t, d, FX_BROKEN);
      hold(34);
    }
    if (p == HEAD) {
      ko(t);
      return d;
    }
    if (pierce && over_ > 0) {
      int q = pick_part(a, 0, t);
      if (t->hp[q] > 0) hurt(a, t, q, over_, 1);
    }
  }
  return d;
}

static void strike(Bot *a, Bot *t, int s, int pw, int acc, int pierce, int aim) {
  if (!alive(t) || over) return;
  int h = R(1, 100) <= acc;
  if (!h) {
    if (!sim) {
      sfx(SFX_MISS);
      number(t, 9999, FX_MISS);
      int d = t->side ? 10 : -10;
      t->ox = (s16)d;
      hold(16);
      t->ox = 0;
    }
    return;
  }
  int p = aim < 4 && t->hp[aim] > 0 && (aim || exposed(t)) ? aim : pick_part(a, s, t),
      crit = R(1, 100) <= 5 + a->skill[actions[pt(a, s)->act].skill] / 4 + (t->open ? 20 : 0) + (temper(a) == 6 ? 8 : 0);
  int d = pw * R(90, 110) / 100;
  if (crit) d = d * 3 / 2;
  if (!sim) {
    spark(FX_HIT + 1, t->x, t->y - 28, 0, 0, an(9));
    sfx(crit ? SFX_CRIT : SFX_HIT);
  }
  int dealt = hurt(a, t, p, d, pierce);
  if (!sim && alive(t) && t->hp[p] > 0) {
    number(t, dealt, crit ? FX_CRIT : 0);
    hold(20);
  }
}

static Bot *nearest(int side, Bot *prefer) {
  if (prefer && alive(prefer) && prefer->side == side) return prefer;
  Bot *best = 0;
  for (int i = 0; i < 6; i++)
    if (B[i].side == side && alive(B + i) && (!best || R(0, 1))) best = B + i;
  return best;
}

static int weakest_part(const Bot *b, int broken) {
  int best = -1, r = 999;
  for (int i = 0; i < 4; i++) {
    if (broken ? b->hp[i] > 0 : b->hp[i] <= 0) continue;
    int q = broken ? i : b->hp[i] * 100 / MAX(b->mhp[i], 1);
    if (q < r) {
      r = q;
      best = i;
    }
  }
  return best;
}

static void do_flash(Bot *b, int n) {
  const Flash *f = &flashes[opal_kinds[b->kind].flash[n]];
  b->flash = (s16)MAX(0, b->flash - f->cost);
  int lv = 100 + b->lv * 2;
  if (!sim) {
    msg3(b->name, ": ", f->name);
    sfx(SFX_FLASH);
    glow(b, FX_STAR, SFX_FLASH);
  }
  for (int i = 0; i < 6 && !over; i++) {
    Bot *t = B + i;
    if (!alive(t)) continue;
    int foe = t->side != b->side;
    if (foe && f->kind == FK_WAVE) {
      if (!sim) {
        spark(FX_BOOM + 1, t->x, t->y - 28, 0, 0, an(12));
        sfx(SFX_BOOM);
      }
      strike(b, t, 0, f->pow * lv / 100, 100, 0, 9);
    }
    if (foe && f->kind == FK_FREEZE) {
      t->stun = 150;
      t->slow = 400;
      if (!sim) {
        spark(FX_DOWN, t->x, t->y - 50, 0, 3, an(30));
        hold(6);
      }
    }
    if (!foe && f->kind == FK_TIDE) {
      for (int k = 0; k < 4; k++)
        if (t->hp[k] > 0) t->hp[k] = (s16)MIN(t->mhp[k], t->hp[k] + t->mhp[k] * f->pow / 100);
      if (!sim) {
        t->dirty = 1;
        glow(t, FX_PLUS, SFX_HEAL);
      }
    }
    if (!foe && f->kind == FK_MENDALL) {
      for (int k = 1; k < 4; k++)
        if (t->hp[k] <= 0) {
          t->hp[k] = (s16)(t->mhp[k] * f->pow / 100);
        }
      if (!sim) {
        t->dirty = 1;
        glow(t, FX_PLUS, SFX_HEAL);
      }
    }
    if (!foe && f->kind == FK_RUSH) {
      t->boost = 700;
      if (!sim) {
        spark(FX_UP, t->x, t->y - 40, 0, -4, an(26));
        hold(5);
      }
    }
    if (!foe && f->kind == FK_WALL) {
      t->shield = 900;
      if (!sim) {
        spark(FX_SHIELD, t->x, t->y - 30, 0, 0, an(26));
        hold(5);
      }
    }
  }
  if (f->kind == FK_LANCE && !over) {
    Bot *t = B + b->tgt;
    t = nearest(!b->side, t);
    if (t) {
      if (!sim) anim_attack(b, t, HEAD, 8);
      strike(b, t, 0, f->pow * lv / 100, 100, 1, exposed(t) ? 0 : 9);
      if (!sim) anim_back(b);
    }
  }
  if (!sim) pips();
}

static int usable(const Bot *b, int s) { return s < 3 && b->hp[s] > 0 && (!pt(b, s)->uses || b->uses > 0); }

static int unarmed(const Bot *b) {
  for (int s = 0; s < 3; s++) {
    int k = actions[pt(b, s)->act].kind;
    if (usable(b, s) && (is_attack(k) || k == AK_BLAST || k == AK_MIMIC)) return 0;
  }
  return 1;
}

static int barge_pow(const Bot *b) {
  return 12 + b->lv / 2;
} // with every weapon gone a Cobber can still put its shoulder down and run

static void perform(Bot *b) {
  acts++;
  b->open = 0;
  if (acts == TIRED && !sim) {
    msg("Everyone's getting wobbly! Hits hurt more.");
    hold(50);
  }
  if (b->cmd == FOCUS && unarmed(b)) {
    Bot *t = nearest(!b->side, B + b->tgt);
    b->flash = (s16)MIN(100, b->flash + 20);
    if (t) {
      if (!sim) {
        msg3(b->name, ": Shoulder Barge!", "");
        anim_attack(b, t, RARM, 2);
      }
      strike(b, t, HEAD, barge_pow(b), 88 - evade(t) / 2, 0, 9);
      if (!sim) {
        anim_back(b);
        pips();
      }
    }
    if (alive(b)) set_phase(b, PH_REC, 2);
    return;
  }
  if (b->cmd == FOCUS) {
    b->flash = (s16)MIN(100, b->flash + 34);
    if (!sim) {
      msg3(b->name, " steadies and focuses.", "");
      glow(b, FX_STAR, SFX_FOCUS);
    }
    set_phase(b, PH_REC, 0);
    return;
  }
  if (b->cmd >= FLASH0) {
    do_flash(b, b->cmd - FLASH0);
    if (alive(b)) set_phase(b, PH_REC, 3);
    return;
  }
  int s = b->cmd;
  const Part *p = pt(b, s);
  const Action *A = &actions[p->act];
  int k = A->kind, pw = base_dmg(b, s);
  if (b->hp[s] <= 0) {
    if (!sim) {
      msg3(b->name, "'s part is broken!", "");
      hold(24);
    }
    set_phase(b, PH_REC, 0);
    return;
  }
  if (p->uses) b->uses--;
  b->used[A->skill]++;
  if (!sim) {
    char *q = str_cpy(mb, b->name);
    q = str_cpy(q, ": ");
    q = str_cpy(q, p->name);
    str_cpy(q, "!");
    msg(mb);
    cv_text(10, 133, C_PALE, A->name);
  }
  if (k == AK_MIMIC && last_act) {
    A = &actions[last_act];
    k = A->kind;
    pw = MAX(last_pow, 8) * (100 + b->skill[2]) / 100;
    if (!sim) cv_text(10, 145, C_CYAN, A->name);
  } else if (k != AK_MIMIC) {
    last_act = p->act;
    last_pow = p->pow;
  }
  Bot *t = B + b->tgt;
  if (is_attack(k) || k == AK_MIMIC) {
    t = nearest(!b->side, t);
    if (!t) return;
    if (k != AK_MISSILE)
      for (int i = 0; i < 6; i++)
        if (B[i].side != b->side && alive(B + i) && B[i].cover) {
          t = B + i;
          break;
        }
    int aim = t->mark && B + b->tgt == t ? b->tpart : 9, acc = hit_pct(b, s, t);
    if (!aim) acc = MAX(acc - HEADSHOT, 15);
    if (k == AK_MIMIC) k = AK_JAB;
    if (!sim) anim_attack(b, t, s, A->fx);
    if (k <= AK_DRILL && t->trap && !over) {
      t->trap = 0;
      if (!sim) {
        msg("A trap springs!");
        boom(b, 0);
      }
      hurt(t, b, pick_part(t, 0, b), 14 + t->lv, 0);
    }
    if (alive(b) && !over) {
      if (k == AK_BURST)
        for (int i = 0; i < 3 && alive(t) && !over; i++) strike(b, t, s, pw / 2, acc, 0, 9);
      else
        strike(b, t, s, pw, acc, k == AK_DRILL || k == AK_LASER, aim);
      if (alive(t) && !over && R(1, 100) <= acc) {
        if (k == AK_RUST) {
          t->rust = 600;
          if (!sim) {
            msg3(t->name, " starts to rust!", "");
            hold(16);
          }
        }
        if (k == AK_SHOCK) {
          t->stun = (s16)(70 + b->skill[2]);
          if (!sim) {
            msg3(t->name, " is stunned!", "");
            hold(16);
          }
        }
        if (k == AK_NET) {
          t->slow = 600;
          if (!sim) {
            msg3(t->name, " is tangled up!", "");
            hold(16);
          }
        }
      }
      if (k == AK_DRAIN) {
        int q = weakest_part(b, 0);
        if (q >= 0) b->hp[q] = (s16)MIN(b->mhp[q], b->hp[q] + pw / 2);
      }
      if (k == AK_SMASH || k == AK_CANNON) b->open = 1;
    }
    if (!sim) {
      anim_back(b);
      pips();
    }
  } else if (k == AK_BLAST) {
    if (!sim) {
      shine(b, 1);
      hold(10);
      shine(b, 0);
    }
    for (int i = 0; i < 6 && !over; i++)
      if (B[i].side != b->side && alive(B + i)) {
        if (!sim) {
          spark(FX_BOOM + 1, B[i].x, B[i].y - 28, 0, 0, an(12));
          sfx(SFX_BOOM);
        }
        strike(b, B + i, s, pw, 100, 0, 9);
      }
  } else {
    int bon = 100 + b->skill[3] * 2 + (temper(b) == 5 ? 25 : 0);
    if (!sim) {
      b->pose = s == LARM ? 2 : s == RARM ? 1 : 0;
      b->dirty = 1;
      hold(6);
    }
    for (int i = 0; i < 6; i++) {
      t = B + i;
      if (!alive(t)) continue;
      int mate = t->side == b->side;
      if (k == AK_MEND && i == b->tgt && mate) {
        for (int n = 0; n < 2; n++) {
          int q = weakest_part(t, 0);
          if (q >= 0) t->hp[q] = (s16)MIN(t->mhp[q], t->hp[q] + p->pow * bon / 100);
        }
        if (!sim) {
          glow(t, FX_PLUS, SFX_HEAL);
          number(t, -(p->pow * bon / 100), 0);
        }
      }
      if (k == AK_REBUILD && i == b->tgt && mate) {
        int q = weakest_part(t, 1);
        if (q > 0) t->hp[q] = (s16)(t->mhp[q] * CLAMP(p->pow * bon / 100, 20, 80) / 100);
        if (!sim) {
          t->dirty = 1;
          glow(t, FX_PLUS, SFX_HEAL);
        }
      }
      if (k == AK_SHIELD && mate) {
        t->shield = (s16)(420 + b->skill[3] * 6);
        if (!sim) {
          spark(FX_SHIELD, t->x, t->y - 30, 0, 0, an(26));
          sfx(SFX_FOCUS);
          hold(6);
        }
      }
      if (k == AK_SCAN && !mate) {
        t->mark = (s16)(600 + b->skill[3] * 6);
        if (!sim) {
          spark(FX_CURSOR, t->x, t->y - 34, 0, 0, an(26));
          sfx(SFX_SCAN);
          hold(6);
        }
      }
      if (k == AK_BOOST && mate) {
        t->boost = (s16)(500 + b->skill[3] * 6);
        if (!sim) {
          spark(FX_UP, t->x, t->y - 40, 0, -4, an(26));
          sfx(SFX_FOCUS);
          hold(6);
        }
      }
      if (k == AK_TRAP && mate) t->trap = 1;
      if (k == AK_COVER && t == b) {
        b->cover = (s16)(500 + b->skill[3] * 6);
      }
    }
    if (!sim) {
      if (k == AK_TRAP || k == AK_COVER) glow(b, FX_SHIELD, SFX_FOCUS);
      hold(14);
      b->pose = 0;
      b->dirty = 1;
      pips();
    }
  }
  if (alive(b)) {
    int o = b->open;
    set_phase(b, PH_REC, p->rec);
    b->open = (u8)o;
  }
}

static void commit_cmd(Bot *b, int cmd, int tgt, int tp) {
  b->cmd = (u8)cmd;
  b->tgt = (u8)tgt;
  b->tpart = (u8)tp;
  set_phase(b, PH_WIND, cmd == FOCUS ? 2 : cmd >= FLASH0 ? 2 : pt(b, cmd)->wind);
  b->open = cmd < 3 && actions[pt(b, cmd)->act].kind == AK_CANNON;
}

static void think(Bot *b, int lvl) { // lvl 0 silly .. 3 sharp
  int best = -9999, bc = FOCUS, bt = b->side ? 0 : 3, bp = 9;
  for (int s = 0; s < 3; s++) {
    if (!usable(b, s)) continue;
    const Part *p = pt(b, s);
    int k = actions[p->act].kind, cost = 4 + p->wind + p->rec;
    for (int i = 0; i < 6; i++) {
      Bot *t = B + i;
      if (!alive(t)) continue;
      int mate = t->side == b->side, v = -9999;
      if ((is_attack(k) || k == AK_MIMIC) && !mate) {
        v = base_dmg(b, s) * hit_pct(b, s, t) / 10;
        if (k == AK_BURST) v = v * 13 / 10;
        if (k == AK_RUST && !t->rust) v += 60;
        if (k == AK_SHOCK && !t->stun) v += 70;
        if (k == AK_NET && !t->slow) v += 60;
        if (!t->slot) v = v * (lvl >= 3 ? 14 : lvl == 2 ? 12 : 10) / 10;
        if (exposed(t)) {
          v = v * 12 / 10;
          if (t->hp[0] <= base_dmg(b, s)) v = v * 13 / 10;
        }
      } else if (k == AK_BLAST && !mate)
        v = base_dmg(b, s) * 10 * count_side(!b->side);
      else if (k == AK_MEND && mate) {
        int q = weakest_part(t, 0), miss = q < 0 ? 0 : t->mhp[q] - t->hp[q];
        v = MIN(miss, p->pow) * 14 - 40;
        if (q == 0 && exposed(t)) v += 60;
      } else if (k == AK_REBUILD && mate) {
        v = weakest_part(t, 1) > 0 ? 330 + (t->slot ? 0 : 80) : -500;
      } else if (i == (b->side ? 3 : 0) || t == b) {
        if (k == AK_SHIELD) v = b->shield ? -200 : 190;
        if (k == AK_BOOST) v = b->boost ? -200 : 180;
        if (k == AK_TRAP) v = b->trap ? -200 : 130;
        if (k == AK_COVER) v = b->slot && !b->cover ? 170 : -200;
        if (k == AK_SCAN) {
          int m = 0;
          for (int q = 0; q < 6; q++)
            if (B[q].side != b->side && alive(B + q) && B[q].mark) m = 1;
          v = m ? -200 : 185;
        }
      }
      if (v < -9000) continue;
      v = v * 10 / cost;
      v += R(0, lvl >= 3 ? 12 : lvl == 2 ? 40 : lvl == 1 ? 90 : 170);
      if (v > best) {
        best = v;
        bc = s;
        bt = i;
      }
    }
  }
  if (bc == FOCUS || unarmed(b))
    for (int i = 0; i < 6; i++)
      if (alive(B + i) && B[i].side != b->side) {
        int v = barge_pow(b) * (B[i].slot ? 13 : 18);
        if (v > best) {
          best = v;
          bc = FOCUS;
          bt = i;
        }
      }
  int nf = b->lv >= 20 ? 3 : b->lv >= 10 ? 2 : 1;
  for (int f = nf - 1; f >= 0 && lvl; f--) {
    const Flash *q = &flashes[opal_kinds[b->kind].flash[f]];
    if (b->flash >= q->cost) {
      int broke = 0;
      for (int i = 0; i < 6; i++)
        if (B[i].side == b->side && alive(B + i))
          for (int p = 1; p < 4; p++) broke += B[i].hp[p] <= 0;
      if (q->kind == FK_MENDALL && !broke) continue;
      if (q->kind == FK_RUSH && b->boost) continue;
      if (q->kind == FK_WALL && b->shield) continue;
      if (R(0, 3) < lvl) {
        bc = FLASH0 + f;
        break;
      }
    }
  }
  if (bc == FOCUS && b->flash >= 90) {
    for (int f = nf - 1; f >= 0; f--)
      if (b->flash >= flashes[opal_kinds[b->kind].flash[f]].cost) {
        bc = FLASH0 + f;
        break;
      }
  }
  if (B[bt].mark && B[bt].side != b->side && R(0, 99) < (lvl >= 3 ? 60 : lvl == 2 ? 25 : 0)) {
    bp = exposed(B + bt) ? 0 : weakest_part(B + bt, 0);
    if (bp == 0 && !exposed(B + bt)) bp = B[bt].hp[3] > 0 ? 3 : 1;
  }
  commit_cmd(b, bc, bt, bp);
}

static void tick(Bot *b) {
  if (!alive(b)) return;
  if (b->stun) {
    b->stun--;
    return;
  }
#define DEC(f) \
  if (b->f) b->f--
  DEC(slow);
  DEC(mark);
  DEC(shield);
  DEC(boost);
  DEC(cover);
  if (b->rust && --b->rust % 60 == 0) {
    int q = R(1, 3);
    if (b->hp[q] > 1) {
      b->hp[q] = (s16)MAX(1, b->hp[q] - MAX(1, b->mhp[q] / 14));
      if (!sim) pips();
    }
  }
  if (b->phase != PH_READY) {
    b->pos += b->inc;
  }
}

// ---------------- player command UI ----------------
static const char *speed_word(int v) { return v <= 2 ? "Quick" : v <= 4 ? "Medium" : v <= 6 ? "Slow" : "V.Slow"; }

static void part_list(const Bot *b, int s, const Bot *t) { // left card: health of every part (+ odds when aiming)
  cv_fill(4, 115, 86, 42, C_WIN2);
  cv_text(7, 117, t->side ? C_ORANGE : C_CYAN, t->name);
  if (t->shield) cv_text(72, 117, C_CYAN, "\x06");
  int w[4] = {0}, sum = 0;
  if (b && t->side) {
    odds(b, s, t, w);
    sum = w[0] + w[1] + w[2] + w[3];
  }
  static const char gl[4][2] = {"\x07", "\x08", "\x09", "\x0b"};
  for (int k = 0; k < 4; k++) {
    int x = 6 + (k & 1) * 42, y = 129 + (k >> 1) * 13,
        c = t->hp[k] * 2 > t->mhp[k]   ? C_GREEN
            : t->hp[k] * 4 > t->mhp[k] ? C_GOLD
                                       : C_RED;
    cv_text(x, y + 1, t->hp[k] > 0 ? C_TEXT : C_GREY, gl[k]);
    if (b && t->side) {
      if (!k && !exposed(t))
        cv_text(x + 9, y + 1, C_GREY, "safe");
      else if (t->hp[k] <= 0)
        cv_text(x + 9, y + 1, C_GREY, "gone");
      else {
        char q[8];
        str_cpy(str_num(q, sum ? w[k] * 100 / sum : 0), "%");
        cv_text(x + 9, y, c, q);
      }
      cv_bar(x + 9, y + 9, 30, 3, MAX(t->hp[k], 0), t->mhp[k], c);
    } else {
      cv_num(x + 9, y, c, MAX(t->hp[k], 0));
      cv_bar(x + 9, y + 9, 30, 3, MAX(t->hp[k], 0), t->mhp[k], c);
    }
  }
}

static void move_cell(Bot *b, int s, int sel) {
  int x = 93 + (s == 2 || s == 3 ? 72 : 0), y = s == 0 || s == 3 ? 115 : 129, ok = s == 3 ? 1 : usable(b, s);
  cv_fill(x, y, 71, 13, sel ? C_SEL : C_WIN2);
  static const char g[4][2] = {"\x07", "\x08", "\x09", "\x06"};
  cv_text(x + 2, y + 3, ok ? C_GOLD : C_GREY, g[s]);
  char n[24];
  if (s == 3) {
    int can = b->flash >= flashes[opal_kinds[b->kind].flash[0]].cost;
    char *q = str_cpy(n, can ? "Flash " : unarmed(b) ? "Barge " : "Focus ");
    str_cpy(str_num(q, b->flash), "%");
    cv_text(x + 12, y + 3, can ? C_CYAN : C_TEXT, n);
  } else {
    char *q = str_cpy(n, actions[pt(b, s)->act].name);
    if (pt(b, s)->uses) {
      *q++ = ' ';
      *q++ = 'x';
      str_num(q, b->uses);
    }
    cv_text(x + 12, y + 3, ok ? C_TEXT : C_GREY, b->hp[s] <= 0 ? "broken" : n);
  }
}

static void info(const char *a, int ca, const char *b) {
  cv_fill(93, 143, 143, 14, C_WIN);
  cv_textn(95, 146, ca, a, 40);
  if (b) cv_right(235, 146, C_PALE, b);
}

static int choose_target(Bot *b, int s, int want_mate, int *tp) {
  int cur = -1;
  for (int i = 0; i < 6; i++) {
    int k = want_mate ? i : 3 + i;
    if (k < 6 && alive(B + k) && (B[k].side != b->side) != want_mate) {
      if (cur < 0) cur = k;
    }
  }
  if (cur < 0) return -1;
  if (!want_mate && alive(B + b->tgt) && B[b->tgt].side) cur = b->tgt;
  *tp = 9;
  for (int redraw = 1;;) {
    Bot *t = B + cur;
    if (redraw) {
      redraw = 0;
      part_list(want_mate ? 0 : b, s, t);
      char q[32];
      if (want_mate)
        info("Help which mate?", C_TEXT, "");
      else {
        char *z = str_cpy(q, "Hit ");
        z = str_num(z, hit_pct(b, s, t));
        str_cpy(z, "%");
        info(q, C_GOLD, t->mark ? "\x01 pick a part" : screen(t) ? "Captain: screened" : t->slot ? "" : "Captain");
      }
    }
    cursor_on = (u8)(cur + 1);
    bframe();
    int d = repeated & (K_DOWN | K_RIGHT) ? 1 : repeated & (K_UP | K_LEFT) ? -1 : 0;
    if (d) {
      int lo = want_mate ? 0 : 3;
      for (int i = 0; i < 3; i++) {
        cur = lo + (cur - lo + d + 3) % 3;
        if (alive(B + cur)) break;
      }
      redraw = 1;
      sfx(SFX_CURSOR);
    }
    if (pressed & K_B) {
      cursor_on = 0;
      return -1;
    }
    if (pressed & K_A) {
      sfx(SFX_OK);
      cursor_on = 0;
      if (t->mark && !want_mate) {
        int p = -1;
        for (int i = 0; i < 4; i++)
          if (t->hp[i] > 0 && (i || exposed(t))) {
            p = i;
            break;
          }
        static const char *const nm[4] = {"Aim: head", "Aim: right arm", "Aim: left arm", "Aim: legs"};
        cursor_on = (u8)(cur + 1);
        for (int go = 1;;) {
          if (go) {
            char q[16];
            str_cpy(str_num(str_cpy(q, "Hit "), MAX(hit_pct(b, s, t) - (p ? 0 : HEADSHOT), 15)), "%");
            info(nm[p], C_GOLD, q);
            go = 0;
          }
          bframe();
          int e = repeated & (K_DOWN | K_RIGHT) ? 1 : repeated & (K_UP | K_LEFT) ? 3 : 0;
          if (e) {
            do p = (p + e) % 4;
            while (t->hp[p] <= 0 || (!p && !exposed(t)));
            go = 1;
            sfx(SFX_CURSOR);
          }
          if (pressed & K_A) {
            *tp = p;
            cursor_on = 0;
            sfx(SFX_OK);
            return cur;
          }
          if (pressed & K_B) break;
        }
        redraw = 1;
        continue;
      }
      return cur;
    }
  }
}

static int battle_menu(void) { // START: speed, auto, retreat
  static const char *const sp_[3] = {"Speed: 1x", "Speed: 2x", "Speed: 4x"};
  const char *o[3];
  int sel = 0;
  for (;;) {
    o[0] = sp_[spd_opt];
    o[1] = autoplay ? "Auto: on" : "Auto: off";
    o[2] = can_flee ? "Retreat" : "Can't retreat";
    cv_window(140, 62, 96, 48);
    for (int i = 0; i < 3; i++) {
      if (i == sel) cv_fill(144, 66 + i * 13, 88, 13, C_SEL);
      cv_text(150, 69 + i * 13, i == 2 && !can_flee ? C_GREY : C_TEXT, o[i]);
    }
    bframe();
    if (repeated & K_DOWN) {
      sel = (sel + 1) % 3;
      sfx(SFX_CURSOR);
    }
    if (repeated & K_UP) {
      sel = (sel + 2) % 3;
      sfx(SFX_CURSOR);
    }
    int done = 0;
    if (pressed & K_A) {
      sfx(SFX_OK);
      if (sel == 0) {
        spd_opt = (u8)((spd_opt + 1) % 3);
        G.o_speed = spd_opt;
      } else if (sel == 1) {
        autoplay ^= 1;
      } else if (can_flee) {
        fled = 1;
        over = 3;
        done = 1;
      }
    }
    if (pressed & (K_B | K_START)) done = 1;
    if (done) {
      cv_fill(140, 62, 96, 50, 0);
      pips();
      return fled || autoplay;
    }
  }
}

static void command(Bot *b) {
  int s = b->cmd < 3 && usable(b, b->cmd) ? b->cmd : usable(b, 1) ? 1 : usable(b, 2) ? 2 : usable(b, 0) ? 0 : 3;
  panel();
  sfx(SFX_READY);
  shine(b, 1);
  b->oy = -3;
  for (int i = 0; i < 5; i++) bframe();
  shine(b, 0);
  for (int redraw = 2;;) {
    cursor_on = (u8)(b - B + 1);
    if (redraw) {
      if (redraw == 2) {
        panel();
        part_list(0, 0, b);
      }
      for (int i = 0; i < 4; i++) move_cell(b, i, i == s);
      redraw = 0;
      char q[40];
      if (s == 3)
        info(b->flash >= flashes[opal_kinds[b->kind].flash[0]].cost ? "Let the opal shine"
             : unarmed(b)                                           ? "No weapons? Shoulder down, and run!"
                                                                    : "Brace, charge the Flash",
             C_TEXT, "");
      else {
        const Part *p = pt(b, s);
        char *z = str_cpy(q, p->name);
        (void)z;
        char r[40];
        z = r;
        if (p->pow && actions[p->act].kind < AK_SHIELD) {
          z = str_cpy(z, "Pow ");
          z = str_num(z, actions[p->act].kind >= AK_MEND ? p->pow : base_dmg(b, s));
          *z++ = ' ';
        }
        str_cpy(z, speed_word((p->wind + p->rec + 1) / 2));
        info(q, C_TEXT, r);
      }
    }
    bframe();
    int n = s;
    if (repeated & K_UP) n = s == 1 ? 0 : s == 2 ? 3 : s;
    if (repeated & K_DOWN) n = s == 0 ? 1 : s == 3 ? 2 : s;
    if (repeated & K_LEFT) n = s == 3 ? 0 : s == 2 ? 1 : s;
    if (repeated & K_RIGHT) n = s == 0 ? 3 : s == 1 ? 2 : s;
    if (n != s) {
      s = n;
      redraw = 1;
      sfx(SFX_CURSOR);
    }
    if (pressed & K_START) {
      if (battle_menu()) {
        cursor_on = 0;
        b->oy = 0;
        if (!over) think(b, 3);
        panel();
        return;
      }
      redraw = 2;
    }
    if (pressed & K_SEL && s < 3) {
      panel();
      cv_text(8, 118, C_GOLD, pt(b, s)->name);
      cv_wrap(8, 131, 224, C_TEXT, actions[pt(b, s)->act].desc, 2);
      for (;;) {
        bframe();
        if (pressed) break;
      }
      redraw = 2;
    }
    if (!(pressed & K_A)) continue;
    if (s == 3) {
      int cmd = FOCUS;
      const OpalKind *ok = &opal_kinds[b->kind];
      if (b->flash >= flashes[ok->flash[0]].cost) {
        int nf = b->lv >= 20 ? 3 : b->lv >= 10 ? 2 : 1, c = 0;
        panel();
        for (int go = 1;;) {
          if (go) {
            go = 0;
            for (int i = 0; i <= nf; i++) {
              cv_fill(4 + (i & 1) * 116, 115 + (i >> 1) * 13, 115, 13, i == c ? C_SEL : C_WIN2);
              char q[28];
              if (i == nf)
                str_cpy(q, unarmed(b) ? "Barge" : "Focus");
              else {
                char *z = str_cpy(q, flashes[ok->flash[i]].name);
                *z++ = ' ';
                str_num(z, flashes[ok->flash[i]].cost);
              }
              cv_text(8 + (i & 1) * 116, 118 + (i >> 1) * 13,
                      i == nf || b->flash >= flashes[ok->flash[i]].cost ? C_TEXT : C_GREY, q);
            }
            cv_fill(4, 143, 232, 14, C_WIN);
            cv_text(8, 146, C_PALE,
                    c == nf ? unarmed(b) ? "Shoulder down, and run!" : "Brace and charge up" : flashes[ok->flash[c]].desc);
          }
          bframe();
          int d = repeated & (K_RIGHT) ? 1 : repeated & K_LEFT ? -1 : repeated & K_DOWN ? 2 : repeated & K_UP ? -2 : 0;
          if (d && c + d >= 0 && c + d <= nf) {
            c += d;
            go = 1;
            sfx(SFX_CURSOR);
          }
          if (pressed & K_B) {
            cmd = 99;
            break;
          }
          if (pressed & K_A) {
            if (c == nf) {
              cmd = FOCUS;
              break;
            }
            if (b->flash >= flashes[ok->flash[c]].cost) {
              cmd = FLASH0 + c;
              break;
            }
            sfx(SFX_BAD);
          }
        }
        if (cmd == 99) {
          redraw = 2;
          continue;
        }
      }
      int tg = 3;
      if (cmd >= FLASH0 && flashes[ok->flash[cmd - FLASH0]].kind == FK_LANCE) {
        int tp;
        panel();
        part_list(0, 0, b);
        tg = choose_target(b, 0, 0, &tp);
        if (tg < 0) {
          redraw = 2;
          continue;
        }
      }
      sfx(SFX_OK);
      commit_cmd(b, cmd, tg, 9);
      break;
    }
    if (!usable(b, s)) {
      sfx(SFX_BAD);
      continue;
    }
    int k = actions[pt(b, s)->act].kind, tp = 9, tg = b->side * 3;
    if (is_attack(k) || k == AK_MIMIC) {
      tg = choose_target(b, s, 0, &tp);
      if (tg < 0) {
        redraw = 2;
        continue;
      }
    } else if (k == AK_MEND || k == AK_REBUILD) {
      tg = choose_target(b, s, 1, &tp);
      if (tg < 0) {
        redraw = 2;
        continue;
      }
    } else
      sfx(SFX_OK);
    commit_cmd(b, s, tg, tp);
    break;
  }
  cursor_on = 0;
  b->oy = 0;
  panel();
}

// ---------------- set-up, loop, rewards ----------------
static void init_bot(int i, const u8 *pr, int kind, int lv, const u8 *skill, int tune, const char *name, int mine) {
  Bot *b = B + i;
  mem_set(b, 0, sizeof *b);
  b->side = (u8)(i >= 3);
  b->slot = (u8)(i % 3);
  b->kind = (u8)kind;
  b->gem = opal_kinds[kind].gem;
  b->lv = (u8)lv;
  b->name = name;
  b->tgt = b->side ? 0 : 3;
  b->setb = 1;
  b->cmd = 1;
  b->dirty = 1;
  for (int k = 0; k < 4; k++) {
    b->part[k] = pr[k];
    b->tune[k] = (u8)(mine ? G.tune[pr[k]] : tune);
    b->mhp[k] = b->hp[k] = (s16)(stat_hp(pr[k], b->tune[k]) * (100 + lv) / 100);
    b->skill[k] = skill ? skill[k] : (u8)(lv * 7 / 10);
    if (pr[k] / 4 != pr[0] / 4) b->setb = 0;
  }
  if (b->side)
    for (int k = 0; k < 4; k++) b->hp[k] = b->mhp[k] = (s16)(b->mhp[k] * might() / 100);
  b->uses = parts[pr[0]].uses;
  static const s16 px[3] = {34, 70, 92}, py[3] = {92, 76, 107};
  b->x = b->side ? 240 - px[b->slot] : px[b->slot];
  b->y = py[b->slot];
  b->phase = PH_REC;
  b->pos = R(4000, 12000);
  b->inc = 16000 * speed_pct(b) / 4000;
}

static int run_rules(int lvlA, int lvlB) { // returns 1 left wins, 2 right wins
  int guard = 0;
  while (!over && guard++ < 60000)
    for (int i = 0; i < 6 && !over; i++) {
      Bot *b = B + i;
      if (!alive(b)) continue;
      tick(b);
      if (b->stun) continue;
      if (b->phase == PH_REC && b->pos >= 16000) b->phase = PH_READY;
      if (b->phase == PH_READY)
        think(b, b->side ? lvlB : lvlA);
      else if (b->phase == PH_WIND && b->pos >= 16000)
        perform(b);
    }
  return over;
}

static void load_foes(const Team *t) {
  for (int i = 0; i < 3; i++) {
    if (i >= t->n) {
      B[3 + i].phase = PH_OUT;
      B[3 + i].side = 1;
      B[3 + i].slot = (u8)i;
      B[3 + i].hide = 1;
      continue;
    }
    const Foe *f = &t->f[i];
    init_bot(3 + i, f->part, f->opal, f->lv, 0, t->tune, models[f->part[0] / 4].name, 0);
  }
}

int battle_sim(int a, const Team *foe, u32 seed, int *turns) { // team a (or the player's own when a < 0) against foe
  sim = 1;
  srnd = seed | 1;
  over = 0;
  acts = 0;
  last_act = 0;
  terr = back_terrain[foe->bg];
  T = foe;
  load_foes(foe);
  if (a >= 0) {
    Bot keep[3];
    for (int i = 0; i < 3; i++) keep[i] = B[3 + i];
    load_foes(&teams[a]);
    for (int i = 0; i < 3; i++) {
      B[i] = B[3 + i];
      B[i].side = 0;
      B[3 + i] = keep[i];
      if (B[i].tgt == 0) B[i].tgt = 3;
    }
  } else
    for (int i = 0; i < 3; i++) {
      Cobber *c = &G.team[i];
      if (c->opal == 255) {
        B[i].phase = PH_OUT;
        B[i].side = 0;
        B[i].slot = (u8)i;
        continue;
      }
      init_bot(i, c->part, G.opal[c->opal].kind, G.opal[c->opal].lv, G.opal[c->opal].skill, 0, "", 1);
    }
  int r = run_rules(3, foe->ai);
  sim = 0;
  if (turns) *turns = acts;
  return r == 1;
}

static void load_video(void) {
  panel_up = 0;
  DISPCNT = SCREEN_OFF;
  gfx_init();
  BLDCNT = 0x3F00; // (only the sprites that ask for it are see-through)
  BLDALPHA = 8 | 8 << 8;
  const Back *k = &backs[T->bg];
  dma_copy(HW_VRAM, ASSET(k->pix), 390 * 64);
  u16 *m = MAPBLOCK(29);
  for (int i = 0; i < 1024; i++) m[i] = 391;
  dma_fill(HW_VRAM + 391 * 64, 0, 64);
  for (int y = 0; y < 13; y++)
    for (int x = 0; x < 30; x++) m[(y + 2) * 32 + x] = (u16)(y * 30 + x);
  pal_load(0, (const u16 *)ASSET(k->pal), 224);
  pal_load(256, master_pal, 240);
  pal_load(256 + 240, (const u16 *)ASSET(A_FXPAL), 16);
  dma_copy(HW_VRAM + 0x10000 + 816 * 32, ASSET(A_FX), FX_TILES * 32);
  BGCNT(1) = 3 | 1 << 7 | 29 << 8;
  scroll[2] = scroll[3] = 0;
  mem_set(sp, 0, sizeof sp);
  num_t = 0;
  cursor_on = 0;
  for (int i = 0; i < 6; i++)
    if (alive(B + i)) {
      dma_copy(HW_VRAM + 0x10000 + (768 + i * 8) * 32, ASSET(models[B[i].part[0] / 4].icon), 256);
      refresh(i);
    }
  timeline();
  panel();
  pips();
}

static int fight(void) {
  over = 0;
  acts = 0;
  fled = 0;
  last_act = 0;
  for (int i = 0; i < 3; i++) {
    Cobber *c = &G.team[i];
    if (c->opal == 255) {
      mem_set(B + i, 0, sizeof *B);
      B[i].phase = PH_OUT;
      B[i].slot = (u8)i;
      B[i].hide = 1;
      continue;
    }
    Opal *o = &G.opal[c->opal];
    init_bot(i, c->part, o->kind, o->lv, o->skill, 0, o->nick, 1);
  }
  load_foes(T);
  load_video();
  for (int i = 0; i < 6; i++) B[i].ox = (s16)(B[i].side ? 110 : -110);
  objs_begin();
  vsync();
  DISPCNT = 0x1040 | 0x300;
  fade_level = 16;
  msg(T->name);
  cv_text(10, 133, C_PALE, T->hail ? T->hail : T->n == 1 && !T->cast ? "is looking for trouble!" : "wants a " T_FIGHT "!");
  fade(0, 10);
  sfx(SFX_ALERT);
  for (int f = 0; f < 18; f++) {
    for (int i = 0; i < 6; i++) B[i].ox = (s16)(B[i].ox * 3 / 4);
    bframe();
  }
  for (int i = 0; i < 6; i++) B[i].ox = 0;
  for (int i = 0; i < 40 && !(pressed & K_A); i++) bframe();
  panel();
  cv_text(10, 120, C_GREY, "START: speed, auto, retreat");
  while (!over) {
    int sp_ = spd_opt == 2 ? 6 : spd_opt == 1 ? 3 : 2;
    if (pressed & K_START) {
      battle_menu();
      if (over) break;
    }
    for (int n = 0; n < sp_ && !over; n++)
      for (int i = 0; i < 6 && !over; i++) {
        Bot *b = B + i;
        if (!alive(b)) continue;
        tick(b);
        if (b->stun) continue;
        if (b->phase == PH_REC && b->pos >= 16000) {
          b->phase = PH_READY;
          b->open = 0;
        }
        if (b->phase == PH_READY) {
#ifdef AUTOPILOT
          ap_orders += !b->side;
#endif
          if (b->side || autoplay)
            think(b, b->side ? T->ai : 3);
          else
            command(b);
        } else if (b->phase == PH_WIND && b->pos >= 16000)
          perform(b);
      }
    bframe();
  }
  return over;
}

int part_ok(int p) { return p != NOPART; }

int opal_need(int lv) { return 20 + lv * 9 + lv * lv / 3; }

void opal_init(Opal *o, int kind, int lv) {
  mem_set(o, 0, sizeof *o);
  o->kind = (u8)kind;
  o->lv = (u8)lv;
  for (int i = 0; i < 4; i++) o->skill[i] = (u8)(lv * opal_kinds[kind].grow[i] / 10);
  str_cpy(o->nick, opal_kinds[kind].name);
}

static int xp_for(const Opal *o, int xp, int foe) {
  int pct = 100 + (foe - o->lv) * 22;
  return xp * CLAMP(pct, 35, 260) / 100;
} // catch up fast when behind, slow down when ahead: nobody has to grind

void opal_gain(Opal *o, int xp, int *ups) {
  int n = 0;
  if (o->lv >= 60) return;
  o->exp = (u16)(o->exp + xp);
  while (o->lv < 60 && o->exp >= opal_need(o->lv)) {
    o->exp = (u16)(o->exp - opal_need(o->lv));
    o->lv++;
    n++;
    for (int i = 0; i < 4; i++) {
      int w = o->lv * opal_kinds[o->kind].grow[i] / 10;
      if (o->skill[i] < w) o->skill[i]++;
    }
  }
  *ups = n;
}

static int lvsum, xp; // what this fight is worth

static void tally(void) {
  lvsum = 0;
  for (int i = 0; i < T->n; i++) lvsum += T->f[i].lv;
  xp = 12 + lvsum * 5 / 2 + T->n * 4;
}

static int lesson(void) {
  int n = 0;
  tally();
  for (int i = G.away ? 1 : 0; i < G.nopal; i++) {
    int ups;
    opal_gain(&G.opal[i], xp_for(&G.opal[i], xp, lvsum / T->n) * 35 / 100, &ups);
    for (int k = 0; k < 3; k++)
      if (G.team[k].opal == i) n += ups;
  }
  return n;
} // losing teaches too, so nobody is ever stuck for good

static void rewards(void) {
  music_play(MUS_VICTORY);
  tally();
  int scrap = 1 + T->n + lvsum / 12;
  G.money += T->money;
  G.scrap = (u16)MIN(G.scrap + scrap, 9999);
  G.wins++;
  for (int i = 0; i < 3; i++)
    if (alive(B + i)) {
      B[i].oy = -4;
    }
  panel();
  char *q = str_cpy(mb, "You won!  $");
  q = str_num(q, T->money);
  q = str_cpy(q, "  Scrap +");
  str_num(q, scrap);
  cv_text(10, 119, C_GOLD, mb);
  int y = 132;
  for (int i = 0; i < 3; i++) {
    Cobber *c = &G.team[i];
    if (c->opal == 255) continue;
    Opal *o = &G.opal[c->opal];
    int ups = 0, best = 0;
    for (int k = 1; k < 4; k++)
      if (B[i].used[k] > B[i].used[best]) best = k;
    opal_gain(o, xp_for(o, xp, lvsum / T->n), &ups);
    if (ups) {
      o->skill[best] = (u8)MIN(99, o->skill[best] + ups);
      char z[40];
      char *e = str_cpy(z, o->nick);
      e = str_cpy(e, " Lv ");
      str_num(e, o->lv);
      cv_text(10 + i * 76, y, C_CYAN, z);
      cv_text(10 + i * 76, y + 11, C_PALE, "Level up!");
      sfx(SFX_LEVEL);
    } else {
      cv_text(10 + i * 76, y, C_TEXT, o->nick);
      cv_bar(10 + i * 76, y + 12, 60, 5, o->exp, opal_need(o->lv), C_CYAN);
    }
  }
  for (int i = G.away ? 1 : 0; i < G.nopal; i++) {
    int on = 0, ups;
    for (int k = 0; k < 3; k++) on |= G.team[k].opal == i;
    if (!on) opal_gain(&G.opal[i], xp_for(&G.opal[i], xp, lvsum / T->n) * 7 / 10, &ups);
  } // the bench learns by watching
  for (int i = 0; i < 400; i++) {
    bframe();
    if (i > 20 && pressed & (K_A | K_B)) break;
  }
  for (int i = 0; i < 3; i++) B[i].oy = 0;
  // choose one part from the loser's kit
  u8 off[3];
  int n = 0;
  for (int t = 0; t < 40 && n < 3; t++) {
    int f = rnd_range(0, T->n - 1), s = rnd_range(0, 3);
    int p = T->f[f].part[s], dup = 0;
    for (int i = 0; i < n; i++) dup |= off[i] == p;
    if (t < 24 && G.own[p] >= 2) dup = 1;
    if (!dup) off[n++] = (u8)p;
  }
  if (n && T->money) {
    int s = 0;
    for (int go = 1;;) {
      if (go) {
        go = 0;
        panel();
        for (int i = 0; i < n; i++) {
          cv_fill(5, 116 + i * 13, 110, 13, i == s ? C_SEL : C_WIN2);
          static const char gl[4][2] = {"\x07", "\x08", "\x09", "\x0b"};
          cv_text(8, 119 + i * 13, C_GOLD, gl[off[i] & 3]);
          cv_text(19, 119 + i * 13, C_TEXT, parts[off[i]].name);
        }
        const Part *p = &parts[off[s]];
        cv_text(121, 118, C_PALE, "Pick a prize part");
        cv_textn(121, 131, C_TEXT, (off[s] & 3) == 3 ? leg_names[p->act] : actions[p->act].name, 20);
        char z[40];
        char *e = str_cpy(z, "HP ");
        e = str_num(e, stat_hp(off[s], G.tune[off[s]]));
        if ((off[s] & 3) != 3 && p->pow) {
          e = str_cpy(e, " Pow ");
          e = str_num(e, p->pow);
        }
        e = str_cpy(e, "  Own ");
        str_num(e, G.own[off[s]]);
        cv_text(121, 144, C_TEXT, z);
      }
      bframe();
      if (repeated & K_DOWN) {
        s = (s + 1) % n;
        go = 1;
        sfx(SFX_CURSOR);
      }
      if (repeated & K_UP) {
        s = (s + n - 1) % n;
        go = 1;
        sfx(SFX_CURSOR);
      }
      if (pressed & K_A) {
        if (G.own[off[s]] < 9) G.own[off[s]]++;
        sfx(SFX_GET);
        break;
      }
    }
  }
}

int battle_start(int id, int may_flee) {
  int mus = music_current();
  T = id == TEAM_RING ? ring_team() : match_up(teams + id);
  terr = back_terrain[T->bg];
  can_flee = (u8)may_flee;
  spd_opt = G.o_speed;
  autoplay = 0;
  handicap = 0;
  int res = 0;
#ifdef AUTOPILOT
  autoplay = 1;
  if (ap_speed >= 0) spd_opt = (u8)ap_speed;
#if DESKTOP
  if (G.team[0].opal == 255 && G.team[1].opal == 255 && G.team[2].opal == 255) {
    extern void ap_stop(int);
    printf("STUCK: a fight with %s, and nobody in the team yet (%s, step %d)\n", T->name, M->name, G.step);
    ap_stop(4);
  }
#endif
#endif

  sfx(SFX_ALERT);
  fade_white = 1;
  if (!G.o_flash) {
    fade(12, 7);
    fade(0, 7);
  }
  fade_white = 0;
  fade(16, 9);
  music_play(T->music);
  for (;;) {
    int r = fight();
#if defined(AUTOPILOT) && DESKTOP
    printf("%s %d step %d vs %s lv %d ours %d moves %d\n", r == 1 ? "WIN" : "LOSS", id, G.step, T->name, T->f[0].lv,
           G.opal[G.away ? 1 : 0].lv, acts);
    if (r != 1 && getenv("AP_LOG"))
      for (int i = 0; i < 6; i++)
        if (i < 3 ? G.team[i].opal != 255 : i - 3 < T->n) {
          printf("   %s %s lv%d:", i < 3 ? "us" : "them", B[i].name, B[i].lv);
          for (int k = 0; k < 4; k++) {
            const Part *q = pt(B + i, k);
            printf(" %s[%s] hp%d/%d p%d a%d;", q->name, k < 3 ? actions[q->act].name : leg_names[q->act], B[i].hp[k],
                   B[i].mhp[k], k < 3 ? base_dmg(B + i, k) : q->pow, q->acc);
          }
          printf("\n");
        }
#endif
    if (r == 1) {
      if (T->lose) {
        msg(T->name);
        cv_text(10, 133, C_TEXT, T->lose);
        for (int i = 0; i < 200; i++) {
          bframe();
          if (i > 15 && pressed & K_A) break;
        }
      }
      rewards();
      res = 1;
      break;
    }
    if (fled) {
      msg("You back away, no worries.");
      hold(50);
      break;
    }
    music_play(MUS_SAD);
    int up = lesson();
    for (int sel = 0, go = 1;;) {
      static const char *const o[4] = {"Have another crack", "Change parts first", "Ask for a fair go (foes weaker)",
                                       "Leave it for now"};
      int n = can_flee ? 4 : 3;
      if (go) {
        go = 0;
        cv_window(30, 40, 180, 30 + n * 13);
        cv_center(30, 180, 47, C_GOLD, up ? "Learned heaps! Your team levelled up." : "Bad luck, mate. You learned a bit.");
        for (int i = 0; i < n; i++) {
          cv_fill(36, 60 + i * 13, 168, 13, i == sel ? C_SEL : C_WIN);
          cv_text(42, 63 + i * 13, i == 2 && handicap >= 3 ? C_GREY : C_TEXT, o[i]);
        }
      }
      AP(UI_LOST);
      bframe();
      AP(UI_BATTLE);
      if (repeated & K_DOWN) {
        sel = (sel + 1) % n;
        go = 1;
        sfx(SFX_CURSOR);
      }
      if (repeated & K_UP) {
        sel = (sel + n - 1) % n;
        go = 1;
        sfx(SFX_CURSOR);
      }
      if (!(pressed & K_A)) continue;
      if (sel == 1) {
        fade(16, 8);
        menu_workshop();
        load_video();
        DISPCNT = 0x1040 | 0x300;
        fade(0, 8);
        go = 1;
        cv_fill(0, 30, 240, 84, 0);
        continue;
      }
      if (sel == 2) {
        if (handicap >= 3) {
          sfx(SFX_BAD);
          continue;
        }
        handicap++;
      }
      if (sel == 3) {
        res = 0;
        goto out;
      }
      break;
    }
    fade(16, 8);
    music_play(T->music);
  }
out:
  fade(16, 10);
  music_play(mus);
  world_reload();
  world_frame();
  fade_in();
  return res;
}
