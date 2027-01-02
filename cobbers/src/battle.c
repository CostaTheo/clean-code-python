// 3-a-side timeline battles. Rules are separate from presentation so balance can be simulated headless.
#include "battle.h"
#include <stdarg.h>
#if (defined(AUTOPILOT) || defined(DEBUG_START)) && DESKTOP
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
  u8 pose, bright, dirty, hide, shake, hit; // hit = 1 + the part that's lit up on its plate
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

#define HEADSHOT 10 // a head's harder to hit, unless the foe's been scanned
#define SURE 14     // ours hit a bit more often than the part itself says (and the number on the screen counts that in)

static int hit_pct(const Bot *a, int s, const Bot *t) {
  const Part *p = pt(a, s);
  int k = actions[p->act].kind;
  if (k == AK_MISSILE || k == AK_BLAST) return 100;
  int h = p->acc + a->skill[actions[p->act].skill] / 3 - evade(t) - screen(t) + (t->mark ? 20 : 0) + (a->setb ? 5 : 0) +
          (temper(a) == 4 ? 8 : 0) + (a->side ? 0 : SURE);
  if (a->side == 0 && handicap) h += 6;
  return CLAMP(h, 15, 99);
}

static int can_aim(int k) { return (is_attack(k) && k != AK_BURST && k != AK_MISSILE) || k == AK_MIMIC; }

static int aim_ok(const Bot *t, int p) { return p < 4 && t->hp[p] > 0 && (p || exposed(t)); }

static int aim_pct(const Bot *a, int s, const Bot *t, int p) {
  return MAX(hit_pct(a, s, t) - (p || t->mark ? 0 : HEADSHOT), 15);
}

static int soak(const Bot *t, int d, int pierce) { // what gets through to it
  int g = t->hp[LEGS] > 0 ? MIN(pt(t, LEGS)->wind, 40) : 0;
  if (!pierce) d = d * (100 - g) / 100;
  if (t->shield && !pierce) d /= 2;
  if (t->cover) d = d * 7 / 10;
  if (temper(t) == 2) d = d * 9 / 10;
  if (t->phase == PH_WIND && t->cmd == FOCUS) d = d * 6 / 10;
  return MAX(d, 1);
}

static int best_aim(const Bot *t, int d) { // where a sensible Cobber hits it: the head once that's open, until then what breaks first
  if (exposed(t)) return HEAD;
  int best = LEGS, q = 9999;
  for (int i = 1; i < 4; i++) {
    int n = (t->hp[i] + d - 1) / d * 4 - (t->phase == PH_WIND && t->cmd == i) * 2 - (i == LEGS);
    if (n < q) q = n, best = i;
  }
  return best;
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

static int pick_part(const Bot *t) { // for the ones that can't aim: a head's a smaller thing to hit
  static const u8 bw[4] = {2, 3, 3, 3};
  int w[4];
  for (int i = 0; i < 4; i++) w[i] = aim_ok(t, i) ? bw[i] : 0;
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
    fxput(FX_CURSOR, t->x, MAX(t->y - 60, 35) + (int)(frames >> 3 & 1), 0); // (clear of the line under the track)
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
    obj_add(12 + p, -1, 0, 1, 768 + i * 8, 0, 1, b->side, 1);
  }
  obj_blend = 0;
  clockt++;
}

static void pips(void);
static u8 stale; // something wore off: the plates under the Cobbers are out of date

static void bframe(void) {
  AP_BACK(UI_BATTLE, UI_LOST);
  if (stale) pips();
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

static const char icon[6][2] = {"\x07", "\x08", "\x09", "\x0b", "\x06", "\x0c"}; // head, arms, legs, opal, Captain: the same everywhere
static const char *const part_name[4] = {"Head", "Right arm", "Left arm", "Legs"};
static const char *const part_low[4] = {"head", "right arm", "left arm", "legs"};

static int health(const Bot *b, int k) {
  return b->hp[k] * 2 > b->mhp[k] ? C_GREEN : b->hp[k] * 4 > b->mhp[k] ? C_GOLD : C_RED;
}

static void gauge(const Bot *b, int k, int x, int y) { // a part, filled up with what's left of it. A locked head is blue
  int shut = !k && !exposed(b), lit = b->hit == k + 1;
  if (b->hp[k] <= 0)
    cv_text(x, y, lit ? C_TEXT : C_GREY, "\x0f");
  else
    cv_gauge(x, y, lit ? C_TEXT : shut ? C_EDGE : health(b, k), (u8)icon[k][0], shut ? 1 : b->hp[k], shut ? 1 : b->mhp[k]);
}

static void pips(void) { // the plate under each Cobber
  stale = 0;
  for (int i = 0; i < 6; i++) {
    Bot *b = B + i;
    int x = b->x - 17, y = b->y + 1;
    cv_fill(x - 9, y, 53, 10, 0);
    if (!alive(b)) continue;
    cv_fill(x, y, 35, 10, cursor_on == i + 1 ? C_GOLD : b->shield || b->cover ? C_CYAN : C_BLACK);
    cv_fill(x + 1, y + 1, 33, 8, C_BLACK);
    for (int k = 0; k < 4; k++) gauge(b, k, x + 2 + k * 8, y + 1);
    if (!b->slot) cv_text(x - 8, y + 1, C_GOLD, icon[5]);
    if (b->stun || b->slow || b->boost) cv_text(x + 37, y + 1, b->boost && !b->stun ? C_GREEN : C_ORANGE, b->boost && !b->stun ? "\x03" : "\x04");
  }
}

static void timeline(void) { // everybody runs to the ? to choose, and on to the ! to have their go
  cv_fill(0, 0, 240, 16, 0);
  cv_fill(14, 15, 124, 1, C_EDGE2);
  cv_fill(138, 15, 100, 1, C_ORANGE);
  cv_panel(127, 1, 11, 15, C_BLACK, C_EDGE); // they stop just short of the signs
  cv_text(130, 4, C_TEXT, "?");
  cv_panel(227, 1, 11, 15, C_BLACK, C_ORANGE);
  cv_text(231, 4, C_GOLD, "!");
}

static void point(int i) { // who it's about: a marker overhead, and a gold edge to their plate. -1 = nobody
  if (cursor_on == i + 1) return;
  cursor_on = (u8)(i + 1);
  stale = 1;
}

static u8 panel_up;

static void panel(void) {
  if (!panel_up) {
    panel_up = 1;
    cv_window(0, 112, 240, 48);
  } else
    cv_fill(3, 115, 234, 42, C_WIN);
}

static const char *join(const char *s, ...) { // sticks pieces of text together
  static char b[128];
  char *q = b;
  va_list v;
  va_start(v, s);
  for (; s; s = va_arg(v, const char *)) q = str_cpy(q, s);
  va_end(v);
  return b;
}
#define JOIN(...) join(__VA_ARGS__, (const char *)0)

static const char *digits(int v) {
  static char b[8];
  str_num(b, v);
  return b;
}

static u32 told_at;
static u16 told; // letters put up since somebody last had the time to read

static void tell(int line, int c, const char *s) { // the panel has room for three lines: who does what, to whom, and what came of it
  cv_fill(4, 117 + line * 12, 232, 12, C_WIN);
  cv_text(10, 119 + line * 12, c, s);
  cv_check(s, 224);
  if (!told) told_at = frames;
  told = (u16)(told + str_len(s));
}

static void linger(void) { // leave it up for as long as it takes to read: 17 letters a second, 30, or 120. A moves on
  static const u8 rate[3] = {7, 4, 1};
  int need = told * rate[spd_opt] / 2;
  for (int i = 0; (int)(frames - told_at) < need && (i < an(20) || !(pressed & (K_A | K_B))); i++) {
    if (i == an(20)) cv_text(226, 145, C_CYAN, "\x04");
    bframe();
  }
  cv_fill(224, 145, 10, 9, C_WIN);
  told = 0;
}

static void msg(const char *s) {
  panel();
  tell(0, C_TEXT, s);
}

static void strip(const char *name, const char *s) { // under the track, while you choose: what the highlighted thing does
  cv_fill(0, 16, 240, 12, C_WIN);
  cv_fill(0, 28, 240, 1, C_EDGE2);
  if (!*name || cv_width(name) + cv_width(s) > 226) name = s, s = "";
  cv_check(name, 232);
  cv_text(cv_text(5, 18, *s ? C_GOLD : C_TEXT, name) + 5, 18, C_TEXT, s);
}

static void strip_off(void) { cv_fill(0, 16, 240, 13, 0); }

// ---- tips: each one's given once, ever, at the moment that it matters. The first person you fight gives them in person
enum { TIP_WIN, TIP_MOVE, TIP_AIM, TIP_TRACK, TIP_OPEN, TIP_LOST, TIP_FLASH, TIP_MATES, TIP_SOON, TIP_FAST };

static int tip(int n) { // gives 1 if it was: whatever's under the track has to be drawn again
  static const char *const what[] = {
      "See the star? That's the Captain. Break the Captain's head, and you've won!",
      "Each of these is a part of your Cobber, and what it does. The line up top tells you more.",
      "Now pick where to hit. The head's locked until some other part breaks. So break something!",
      "See the track, up top? Everyone runs to the ? to choose, and then to the ! to have a go.",
      "Something broke, so now its head's open. It isn't blue any more. Go for the head!",
      "That part's out, and what it does is gone. It all goes back on after the fight.",
      "Your opal's charged up! Have a look at the last one on the list. It's a Flash!",
      "Left and Right picks who. Only the Captain's head wins it, but the mates get in your way.",
      "See the orange one? It's just about to use that. Break it first, and it can't!",
      "Got the hang of it? START makes fights go quicker, and A hurries the words along.",
  };
  if (sim || G.tips >> n & 1) return 0;
  G.tips |= (u16)(1 << n);
  int y = n == TIP_WIN || n == TIP_FAST ? 112 : 16; // (over the list that it's about, not on top of it)
  cv_window(0, y, 240, 48);
  cv_text(10, y + 7, C_GOLD, !G.wins && T->cast ? T->name : "Tip");
  cv_wrap(10, y + 19, 214, C_TEXT, what[n], 2);
  cv_text(226, y + 32, C_CYAN, "\x04");
  sfx(SFX_CURSOR);
  for (int i = 0; i < 12 || !(pressed & (K_A | K_B)); i++) bframe();
  cv_fill(0, y, 240, 48, 0);
  panel_up &= y < 112;
  return 1;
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
    tell(1, t->side ? C_GOLD : C_ORANGE, JOIN(t->name, t->slot ? "'s head broke! Out of the fight." : t->side ? "'s head broke! That's the Captain!" : "'s head broke! That's your Captain."));
    tell(2, 0, "");
    boom(t, 1);
    t->hide = 1;
    pips();
    linger();
  }
  if (!t->slot)
    over = (u8)(t->side ? 1 : 2);
  else if (!count_side(t->side))
    over = (u8)(t->side ? 1 : 2);
}

#define TIRED 90 // after this many moves everyone starts to wobble, so no fight can drag on for ever

static int hurt(Bot *a, Bot *t, int p, int d, int pierce) { // returns damage dealt
  if (acts > TIRED) d = d * (100 + (acts - TIRED) * 5) / 100;
  d = soak(t, d, pierce);
  int over_ = d - t->hp[p], was = exposed(t);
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
    t->hit = (u8)(p + 1);
    pips();
  }
  if (!t->hp[p]) {
    if (!sim) {
      sfx(SFX_BREAK);
      for (int i = 0; i < 4; i++) spark(FX_SMOKE + i % 3, t->x - 9 + i * 6, t->y - 30, (i * 2 - 3) * 2, -5, an(20));
      if (p) {
        tell(1, t->side ? C_GOLD : C_ORANGE, JOIN(t->name, "'s ", part_low[p], " broke!", p == LEGS ? " It's slow, and easy to hit." : " No more ", p == LEGS ? "" : actions[pt(t, p)->act].name, p == LEGS ? "" : "."));
        tell(2, C_CYAN, was ? "" : t->side ? "Its head's open now!" : "Careful: its head's open now.");
      }
      number(t, d, FX_BROKEN);
      hold(20);
      if (p) linger();
      t->hit = 0;
      pips();
      if (p && !was) tip(t->side ? TIP_OPEN : TIP_LOST);
    }
    if (p == HEAD) {
      ko(t);
      return d;
    }
    if (pierce && over_ > 0) {
      int q = pick_part(t);
      if (t->hp[q] > 0) hurt(a, t, q, over_, 1);
    }
  }
  return d;
}

static int strike(Bot *a, Bot *t, int s, int pw, int acc, int pierce, int aim) { // gives 1 if it hit, and there's anything left of them
  if (!alive(t) || over) return 0;
  int h = R(1, 100) <= acc;
  if (!h) {
    if (!sim) {
      sfx(SFX_MISS);
      tell(2, C_GREY, "Missed!");
      number(t, 9999, FX_MISS);
      int d = t->side ? 10 : -10;
      t->ox = (s16)d;
      hold(16);
      t->ox = 0;
      linger();
    }
    return 0;
  }
  int p = aim_ok(t, aim) ? aim : pick_part(t),
      crit = R(1, 100) <= 5 + a->skill[actions[pt(a, s)->act].skill] / 4 + (t->open ? 20 : 0) + (temper(a) == 6 ? 8 : 0);
  int d = pw * R(90, 110) / 100;
  if (crit) d = d * 3 / 2;
  if (!sim) {
    spark(FX_HIT + 1, t->x, t->y - 28, 0, 0, an(9));
    sfx(crit ? SFX_CRIT : SFX_HIT);
  }
  int dealt = hurt(a, t, p, d, pierce);
  if (!sim && alive(t) && t->hp[p] > 0) {
    const char *rip = crit ? "What a ripper! " : "";
    tell(2, crit ? C_GOLD : C_TEXT, p == aim ? JOIN(rip, digits(dealt), " damage.") : JOIN(rip, t->name, "'s ", part_low[p], ": ", digits(dealt), " damage."));
    number(t, dealt, crit ? FX_CRIT : 0);
    hold(10);
    linger();
    t->hit = 0;
    pips();
  }
  return alive(t) && !over;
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

static void mend(Bot *t, int q, int v) { // put some back on a part
  if (q < 0) return;
  v = MIN(v, t->mhp[q] - t->hp[q]);
  t->hp[q] = (s16)(t->hp[q] + v);
  if (sim) return;
  if (!v) tell(2, C_GREY, "Nothing to patch up.");
  else tell(2, C_GREEN, JOIN(t->name, "'s ", part_low[q], ": +", digits(v), ".")), number(t, -v, 0);
  pips();
  hold(10);
  linger();
}

static void do_flash(Bot *b, int n) {
  const Flash *f = &flashes[opal_kinds[b->kind].flash[n]];
  b->flash = (s16)MAX(0, b->flash - f->cost);
  int lv = 100 + b->lv * 2;
  if (!sim) {
    panel();
    tell(0, b->side ? C_ORANGE : C_CYAN, JOIN(b->name, ": ", f->name, "!"));
    tell(1, C_PALE, f->desc);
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
      int pw = f->pow * lv / 100;
      if (!sim) anim_attack(b, t, HEAD, 8);
      strike(b, t, 0, pw, 100, 1, t == B + b->tgt && aim_ok(t, b->tpart) ? b->tpart : best_aim(t, soak(t, pw, 1)));
      if (!sim) anim_back(b);
    }
  }
  if (!sim) {
    pips();
    if (told) linger();
  }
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
    msg("Everyone's wobbly! Hits hurt more from now on.");
    linger();
  }
  if (b->cmd == FOCUS && unarmed(b)) {
    Bot *t = nearest(!b->side, B + b->tgt);
    b->flash = (s16)MIN(100, b->flash + 20);
    if (t) {
      if (!sim) {
        panel();
        tell(0, b->side ? C_ORANGE : C_CYAN, JOIN(b->name, ": Shoulder Barge!"));
        tell(1, C_PALE, JOIN("No weapons left. It runs at ", t->name, "!"));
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
      panel();
      tell(0, b->side ? C_ORANGE : C_CYAN, JOIN(b->name, " braces, and charges up."));
      tell(1, C_PALE, JOIN("Its opal's ", digits(b->flash), "% full."));
      glow(b, FX_STAR, SFX_FOCUS);
      linger();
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
      panel();
      tell(0, b->side ? C_ORANGE : C_CYAN, JOIN(b->name, ": ", p->name, "..."));
      tell(1, C_PALE, JOIN("...but that's broken now. No more ", A->name, "!"));
      linger();
    }
    set_phase(b, PH_REC, 0);
    return;
  }
  if (p->uses) b->uses--;
  b->used[A->skill]++;
  if (!sim) {
    panel();
    tell(0, b->side ? C_ORANGE : C_CYAN, JOIN(b->name, ": ", p->name, "!"));
    tell(1, C_PALE, A->desc);
  }
  if (k == AK_MIMIC && last_act) {
    A = &actions[last_act];
    k = A->kind;
    pw = MAX(last_pow, 8) * (100 + b->skill[2]) / 100;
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
    int pierce = k == AK_DRILL || k == AK_LASER, aim = 9;
    if (can_aim(actions[p->act].kind) && b->tpart < 4) // gone, or somebody else got in the way: then the next best thing
      aim = t == B + b->tgt && aim_ok(t, b->tpart) ? b->tpart : best_aim(t, soak(t, pw, pierce));
    int acc = aim < 4 ? aim_pct(b, s, t, aim) : hit_pct(b, s, t);
    if (!sim) {
      const char *own = p->act == AK_MIMIC ? "Copies " : "";
      tell(1, C_PALE, aim < 4 ? JOIN(own, A->name, ", at ", t->name, "'s ", part_low[aim], ".") : JOIN(own, A->name, ", at ", t->name, "."));
    }
    if (k == AK_MIMIC) k = AK_JAB;
    if (!sim) anim_attack(b, t, s, A->fx);
    if (k <= AK_DRILL && t->trap && !over) {
      t->trap = 0;
      if (!sim) {
        tell(1, C_ORANGE, JOIN("A trap springs! It gets ", b->name, "."));
        tell(2, 0, "");
        boom(b, 0);
      }
      hurt(t, b, pick_part(b), 14 + t->lv, 0);
      if (!sim && told) linger();
      b->hit = 0;
    }
    if (alive(b) && !over) {
      int hit = 0;
      if (k == AK_BURST)
        for (int i = 0; i < 3 && alive(t) && !over; i++) strike(b, t, s, pw / 2, acc, 0, 9);
      else
        hit = strike(b, t, s, pw, acc, pierce, aim);
      const char *then = 0;
      if (hit && k == AK_RUST) t->rust = 600, then = " starts to rust. It'll lose a bit at a time.";
      if (hit && k == AK_SHOCK) t->stun = (s16)(70 + b->skill[2]), then = " is stunned! It stops where it is.";
      if (hit && k == AK_NET) t->slow = 600, then = " is tangled up: slow, and easy to hit.";
      if (then && !sim) {
        pips();
        tell(2, t->side ? C_CYAN : C_ORANGE, JOIN(t->name, then));
        linger();
      }
      if (hit && k == AK_DRAIN) mend(b, weakest_part(b, 0), pw / 2);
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
      if (k == AK_MEND || k == AK_REBUILD) tell(1, C_PALE, t == b ? JOIN(A->name, ", for itself.") : JOIN(A->name, ", for ", t->name, "."));
      hold(6);
    }
    for (int i = 0; i < 6; i++) {
      t = B + i;
      if (!alive(t)) continue;
      int mate = t->side == b->side;
      if (k == AK_MEND && i == b->tgt && mate) {
        if (!sim) glow(t, FX_PLUS, SFX_HEAL);
        for (int n = 0; n < 2; n++) mend(t, weakest_part(t, 0), p->pow * bon / 100);
      }
      if (k == AK_REBUILD && i == b->tgt && mate) {
        int q = weakest_part(t, 1);
        if (q > 0) t->hp[q] = (s16)(t->mhp[q] * CLAMP(p->pow * bon / 100, 20, 80) / 100);
        if (!sim) {
          t->dirty = 1;
          glow(t, FX_PLUS, SFX_HEAL);
          tell(2, C_GREEN, q > 0 ? JOIN(t->name, "'s ", part_low[q], q == LEGS ? " are back on!" : " is back on!") : "Nothing was broken.");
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
      pips();
      hold(14);
      if (told) linger();
      b->pose = 0;
      b->dirty = 1;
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
  int best = -9999, bc = FOCUS, bt = b->side ? 0 : 3, bp = 9, smart = !b->side || R(0, 3) < lvl; // does it aim?
  for (int s = 0; s < 3; s++) {
    if (!usable(b, s)) continue;
    const Part *p = pt(b, s);
    int k = actions[p->act].kind, cost = 4 + p->wind + p->rec;
    for (int i = 0; i < 6; i++) {
      Bot *t = B + i;
      if (!alive(t)) continue;
      int mate = t->side == b->side, v = -9999, aim = 9;
      if ((is_attack(k) || k == AK_MIMIC) && !mate) {
        int d = soak(t, base_dmg(b, s), k == AK_DRILL || k == AK_LASER);
        if (smart && can_aim(k)) aim = best_aim(t, d);
        v = base_dmg(b, s) * (aim < 4 ? aim_pct(b, s, t, aim) : hit_pct(b, s, t)) / 10;
        if (aim < 4 && t->hp[aim] <= d) v = v * 13 / 10; // that would break it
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
        bp = aim;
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
  commit_cmd(b, bc, bt, bp);
}

static void tick(Bot *b) {
  if (!alive(b)) return;
  if (b->stun) {
    b->stun--;
    return;
  }
#define DEC(f) \
  if (b->f && !--b->f) stale = 1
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
static const char *speed_word(int v) { return v <= 2 ? "quick" : v <= 4 ? "medium" : v <= 6 ? "slow" : "v.slow"; }

static int flash_ready(const Bot *b) { return b->flash >= flashes[opal_kinds[b->kind].flash[0]].cost; }

static void wipe_card(const Bot *t) { // the left of the panel
  cv_fill(4, 115, 86, 42, C_WIN2);
  cv_center(4, 86, 117, t->side ? C_ORANGE : C_CYAN, JOIN(t->slot ? "" : "\x0c ", t->name));
}

static void card(const Bot *t) { // one of ours: what's left of every part
  wipe_card(t);
  for (int k = 0; k < 4; k++) {
    int x = 7 + (k & 1) * 42, y = 129 + (k >> 1) * 13;
    gauge(t, k, x, y + 1);
    cv_num(x + 9, y, health(t, k), MAX(t->hp[k], 0));
    cv_bar(x + 9, y + 9, 28, 3, MAX(t->hp[k], 0), t->mhp[k], health(t, k));
  }
}

static void line(int i, int on, const char *ic, int ci, const char *s, int c) { // the right of the panel is a list of four
  int y = 116 + i * 10;
  cv_fill(92, y, 145, 10, on ? C_SEL : C_WIN2);
  cv_text(95, y + 1, ci, ic);
  cv_text(105, y + 1, c, s);
}

static void charge(const Bot *b, int i) {
  cv_bar(162, 118 + i * 10, 40, 6, b->flash, 100, C_CYAN);
  cv_right(235, 117 + i * 10, C_CYAN, JOIN(digits(b->flash), "%"));
}

static void move_line(const Bot *b, int s, int on) { // what each part does, how hard and how fast
  int y = 117 + s * 10;
  if (s == 3) {
    int can = flash_ready(b);
    line(s, on, icon[4], C_GOLD, can ? "Flash!" : unarmed(b) ? "Barge" : "Charge up", can ? C_CYAN : C_TEXT);
    charge(b, s);
    return;
  }
  const Part *p = pt(b, s);
  const Action *a = &actions[p->act];
  int ok = usable(b, s);
  line(s, on, icon[s], ok ? C_GOLD : C_GREY, p->uses ? JOIN(a->name, " x", digits(b->uses)) : a->name, ok ? C_TEXT : C_GREY);
  if (!ok) {
    cv_right(235, y, C_GREY, b->hp[s] <= 0 ? "broken" : "used up");
    return;
  }
  if (p->pow && a->kind < AK_SHIELD) cv_right(200, y, C_TEXT, a->kind >= AK_MEND ? JOIN("+", digits(p->pow)) : JOIN(digits(base_dmg(b, s)), " dmg"));
  cv_right(235, y, C_PALE, speed_word((p->wind + p->rec + 1) / 2));
}

static int next_bot(int cur, int d) { // the next one standing on the same side
  int lo = cur / 3 * 3;
  do cur = lo + (cur - lo + d + 3) % 3;
  while (!alive(B + cur));
  return cur;
}

static void light(int k) { // light up one part on everybody's plate, or none
  for (int i = 0; i < 6; i++) B[i].hit = 0;
  if (k >= 0) B[k >> 2].hit = (u8)((k & 3) + 1);
  stale = 1;
}

static const char *reason(const Bot *t, int p, int k, int pierce) { // why it's easy or hard to hit
  return t->shield && !pierce        ? "Shield: half hurt"
         : t->cover                  ? "Toughened up"
         : k == AK_MISSILE           ? "Never misses"
         : t->open                   ? "Wide open!"
         : t->stun                   ? "Stunned"
         : t->hp[LEGS] <= 0          ? "Can't dodge"
         : t->slow                   ? "Tangled up"
         : t->mark                   ? "Scanned"
         : screen(t)                 ? "Mates in the way"
         : !p && k >= 0 && can_aim(k) ? "Small target"
         : t->phase == PH_REC        ? "Out of puff"
                                     : "";
}

// Left and right picks who, up and down picks which part of them. s = the part that does it, or FLASH0 + n
static int choose_foe(Bot *b, int s, int *tp) {
  int cur = b->tgt >= 3 && alive(B + b->tgt) ? b->tgt : next_bot(5, 1), many = count_side(1) > 1, lance = s >= FLASH0;
  int k = lance ? -1 : actions[pt(b, s)->act].kind, aims = lance || can_aim(k), pierce = lance || k == AK_DRILL || k == AK_LASER;
  int raw = lance ? flashes[opal_kinds[b->kind].flash[s - FLASH0]].pow * (100 + b->lv * 2) / 100 : base_dmg(b, s), p = b->tpart;
  if (!aim_ok(B + cur, p)) p = best_aim(B + cur, soak(B + cur, raw, pierce));
  for (int redraw = 1, told = 0;;) {
    Bot *t = B + cur;
    if (redraw) {
      redraw = 0;
      int shut = aims && !p && !exposed(t), d = soak(t, raw, pierce), h = lance ? 100 : aims ? aim_pct(b, s, t, p) : hit_pct(b, s, t);
      wipe_card(t);
      if (many) cv_text(6, 117, C_CYAN, "\x02"), cv_text(83, 117, C_CYAN, "\x01");
      cv_text(8, 128, shut ? C_EDGE : h < 50 ? C_RED : h < 75 ? C_GOLD : C_GREEN, shut ? "Locked" : JOIN("Hit ", digits(h), "%"));
      if (!shut) cv_text(8, 138, C_TEXT, aims && t->hp[p] * 10 <= d * 9 ? "Breaks it!" : JOIN(digits(d), " damage"));
      cv_text(8, 148, C_PALE, shut ? "" : reason(t, p, k, pierce));
      for (int i = 0; i < 4; i++) {
        int y = 117 + i * 10, soon = i < 3 && t->phase == PH_WIND && t->cmd == i;
        line(i, aims && i == p, icon[i], t->hp[i] <= 0 ? C_GREY : C_GOLD, part_name[i], t->hp[i] <= 0 ? C_GREY : C_TEXT);
        if (!i && !exposed(t))
          cv_text(150, y, C_EDGE, "locked");
        else if (t->hp[i] <= 0)
          cv_text(150, y, C_GREY, "broken");
        else {
          cv_text(150, y, soon ? C_ORANGE : C_PALE, i == LEGS ? "" : JOIN(actions[pt(t, i)->act].name, soon ? "!" : ""));
          cv_bar(190, y + 1, 30, 6, t->hp[i], t->mhp[i], health(t, i));
          cv_right(236, y, C_TEXT, digits(t->hp[i]));
        }
      }
      if (!aims)
        strip("", actions[pt(b, s)->act].desc);
      else if (shut)
        strip("", "Locked! Break any other part first, and it opens.");
      else if (!p)
        strip("", t->slot ? "Break its head, and it's out of the fight." : "Break the Captain's head, and you win!");
      else if (p == LEGS)
        strip("", exposed(t) ? "Break them: it's slow, and easy to hit." : "Break them: it's slow, and the head opens up.");
      else if (t->phase == PH_WIND && t->cmd == p)
        strip("", "It's just about to use this! Break it first.");
      else
        strip("", JOIN("Break it: no more ", actions[pt(t, p)->act].name, exposed(t) ? "." : ", and the head opens up."));
      light(aims ? cur << 2 | p : -1);
      int soon = aims && t->phase == PH_WIND && t->cmd < 3 && (t->cmd || exposed(t));
      if (!told && (tip(TIP_AIM) || (many && tip(TIP_MATES)) || (soon && tip(TIP_SOON)))) { // one at a time
        told = redraw = 1;
        continue;
      }
    }
    point(cur);
    bframe();
    int d = repeated & (K_RIGHT | K_R) ? 1 : repeated & (K_LEFT | K_L) ? -1 : 0, e = repeated & K_DOWN ? 1 : repeated & K_UP ? 3 : 0;
    if (!aims && e) d = e == 1 ? 1 : -1;
    if (d && many) {
      cur = next_bot(cur, d);
      p = best_aim(B + cur, soak(B + cur, raw, pierce));
      redraw = 1;
    } else if (e && aims) {
      do p = (p + e) % 4;
      while (t->hp[p] <= 0);
      redraw = 1;
    }
    if (redraw) sfx(SFX_CURSOR);
    if (pressed & K_A && aims && !aim_ok(t, p)) {
      sfx(SFX_BAD);
      continue;
    }
    if (!(pressed & (K_A | K_B))) continue;
    cursor_on = 0;
    light(-1);
    strip_off();
    if (pressed & K_B) return -1;
    sfx(SFX_OK);
    *tp = aims ? p : 9;
    return cur;
  }
}

static int choose_mate(Bot *b, int s) { // who gets patched up
  int fix = actions[pt(b, s)->act].kind == AK_REBUILD, cur = (int)(b - B), most = -1;
  for (int i = 0; i < 3; i++) {
    int q = weakest_part(B + i, fix), need = !alive(B + i) ? -1 : fix ? q > 0 : 100 - B[i].hp[q] * 100 / B[i].mhp[q];
    if (need > most) most = need, cur = i;
  }
  for (int redraw = 1;;) {
    if (redraw) {
      redraw = 0;
      card(B + cur);
      for (int i = 0; i < 3; i++) {
        int ok = alive(B + i);
        line(i, i == cur, i ? "" : icon[5], C_GOLD, ok ? B[i].name : "", C_TEXT);
        for (int k = 0; ok && k < 4; k++) gauge(B + i, k, 190 + k * 11, 117 + i * 10);
      }
      cv_fill(92, 146, 145, 11, C_WIN);
      strip(pt(b, s)->name, actions[pt(b, s)->act].desc);
    }
    point(cur);
    bframe();
    int d = repeated & (K_DOWN | K_RIGHT) ? 1 : repeated & (K_UP | K_LEFT) ? -1 : 0;
    if (d) {
      cur = next_bot(cur, d);
      redraw = 1;
      sfx(SFX_CURSOR);
    }
    if (!(pressed & (K_A | K_B))) continue;
    point(-1);
    strip_off();
    if (pressed & K_B) return -1;
    sfx(SFX_OK);
    return cur;
  }
}

static int choose_flash(Bot *b) { // gives the order, or -1
  const OpalKind *ok = &opal_kinds[b->kind];
  int nf = b->lv >= 20 ? 3 : b->lv >= 10 ? 2 : 1, c = 0;
  while (c + 1 < nf && b->flash >= flashes[ok->flash[c + 1]].cost) c++; // the biggest one it's ready for
  for (int redraw = 1;;) {
    if (redraw) {
      redraw = 0;
      cv_fill(92, 115, 145, 42, C_WIN);
      for (int i = 0; i < nf; i++) {
        const Flash *f = &flashes[ok->flash[i]];
        int can = b->flash >= f->cost;
        line(i, i == c, icon[4], can ? C_CYAN : C_GREY, f->name, can ? C_TEXT : C_GREY);
        cv_right(235, 117 + i * 10, can ? C_CYAN : C_GREY, JOIN("needs ", digits(f->cost), "%"));
      }
      line(nf, c == nf, icon[4], C_GOLD, unarmed(b) ? "Barge" : "Charge up", C_TEXT);
      charge(b, nf);
      if (c == nf)
        strip("", unarmed(b) ? "No weapons left? Shoulder down, and run!" : "Brace yourself, and save up for a bigger one.");
      else
        strip(flashes[ok->flash[c]].name, flashes[ok->flash[c]].desc);
    }
    bframe();
    int d = repeated & K_DOWN ? 1 : repeated & K_UP ? nf : 0;
    if (d) {
      c = (c + d) % (nf + 1);
      redraw = 1;
      sfx(SFX_CURSOR);
    }
    if (pressed & K_B) return -1;
    if (!(pressed & K_A)) continue;
    if (c == nf) return FOCUS;
    if (b->flash >= flashes[ok->flash[c]].cost) return FLASH0 + c;
    sfx(SFX_BAD);
  }
}

static void help(void) { // SELECT: how a fight works, on three small pages
  static const char *const head_[3] = {"How to win", "Whose go is it?", "Your opal"};
  static const char *const what[3][4] = { // (what it's about, then the line: six lines a page at most)
      {"\x0c Break the Captain's head, and you win.", "\x07 A blue head's locked. Break any other part of that Cobber, and it opens up.",
       "\x08 Break an arm, and what it does is gone.", "\x0b Break the legs: it's slow, and easy to hit."},
      {"? Everybody runs along the track, up top. At the ? they choose what to do.", "! At the ! they do it. Then it's back to the start.",
       "\x01 Quick moves run faster, there and back.", "\x07 Whoever's running back is easy to hit."},
      {"\x06 It fills up when you hit, get hit or charge up.", "\x06 Full enough? Then there's a Flash, last on the list.",
       "\x0c Shield and Cover look after your Captain.", "\x01 START has the speed, auto-battle and retreat."},
  };
  for (int page = 0, go = 1;;) {
    if (go) {
      go = 0;
      cv_window(4, 17, 232, 94);
      cv_text(12, 23, C_GOLD, head_[page]);
      cv_right(228, 23, C_GREY, JOIN(digits(page + 1), "/3"));
      for (int i = 0, y = 38; i < 4; i++) {
        cv_textn(12, y, C_CYAN, what[page][i], 1);
        y = cv_wrap(23, y, 208, C_TEXT, what[page][i] + 2, 2) + 3;
      }
    }
    bframe();
    if (!(pressed & (K_A | K_B | K_SEL | K_START | K_LEFT | K_RIGHT))) continue;
    sfx(SFX_CURSOR);
    if (pressed & (K_B | K_START) || (pressed & (K_A | K_SEL) && page == 2)) break;
    page = (page + (pressed & K_LEFT ? 2 : 1)) % 3;
    go = 1;
  }
  cv_fill(4, 17, 232, 95, 0);
  pips();
}

static int battle_menu(void) { // START. Gives 1 when the player's no longer the one to choose
  static const char *const sp_[3] = {"Speed: 1x", "Speed: 2x", "Speed: 4x"};
  const char *o[4];
  int sel = 0;
  for (;;) {
    o[0] = sp_[spd_opt];
    o[1] = autoplay ? "Auto-battle: on" : "Auto-battle: off";
    o[2] = "How to fight";
    o[3] = can_flee ? "Retreat" : "Can't retreat";
    cv_window(132, 50, 104, 60);
    for (int i = 0; i < 4; i++) {
      if (i == sel) cv_fill(136, 54 + i * 13, 96, 13, C_SEL);
      cv_text(142, 57 + i * 13, i == 3 && !can_flee ? C_GREY : C_TEXT, o[i]);
    }
    bframe();
    if (repeated & (K_DOWN | K_UP)) {
      sel = (sel + (repeated & K_DOWN ? 1 : 3)) & 3;
      sfx(SFX_CURSOR);
    }
    int done = pressed & (K_B | K_START);
    if (pressed & K_A) {
      sfx(sel == 3 && !can_flee ? SFX_BAD : SFX_OK);
      if (sel == 0) {
        spd_opt = (u8)((spd_opt + 1) % 3);
        G.o_speed = spd_opt;
      } else if (sel == 1)
        autoplay ^= 1;
      else if (sel == 2) {
        cv_fill(132, 50, 104, 62, 0);
        pips();
        help();
      } else if (can_flee) {
        fled = 1;
        over = 3;
        done = 1;
      }
    }
    if (done) {
      cv_fill(132, 50, 104, 62, 0);
      pips();
      return fled || autoplay;
    }
  }
}

static int suggest(const Bot *b) { // what's highlighted first: the same blow as last time, or any other blow before a helping move
  for (int i = 0; i < 8; i++) {
    int s = i & 3 ? (i & 3) % 3 : b->cmd, k = s < 3 ? actions[pt(b, s)->act].kind : 0;
    if (s < 3 && usable(b, s) && (i > 3 || is_attack(k) || k == AK_BLAST)) return s;
  }
  return 3;
}

static void command(Bot *b) {
  int s = suggest(b);
  sfx(SFX_READY);
  shine(b, 1);
  b->oy = -3;
  for (int i = 0; i < 5; i++) bframe();
  shine(b, 0);
  for (int redraw = 2, wait = 8;;) { // (a moment before it listens: you might have been hurrying the last message along)
    point((int)(b - B));
    if (redraw) {
      if (redraw == 2) {
        panel();
        card(b);
      }
      redraw = 0;
      for (int i = 0; i < 4; i++) move_line(b, i, i == s);
      if (s < 3)
        strip(pt(b, s)->name, actions[pt(b, s)->act].desc);
      else
        strip("", flash_ready(b) ? "Your opal's ready to shine. Have a look!"
                  : unarmed(b)   ? "No weapons left? Shoulder down, and run!"
                                 : "Brace yourself, and charge the opal for a Flash.");
      if (tip(TIP_MOVE) || (flash_ready(b) && tip(TIP_FLASH))) {
        redraw = 1;
        continue;
      }
    }
    bframe();
    int d = repeated & (K_DOWN | K_RIGHT) ? 1 : repeated & (K_UP | K_LEFT) ? 3 : 0;
    if (d) {
      s = (s + d) & 3;
      redraw = 1;
      sfx(SFX_CURSOR);
    }
    if (pressed & (K_START | K_SEL)) {
      strip_off();
      int gone = 0;
      if (pressed & K_SEL)
        help();
      else
        gone = battle_menu();
      if (gone) {
        point(-1);
        b->oy = 0;
        if (!over) think(b, 3);
        panel();
        return;
      }
      redraw = 2;
    }
    if (wait && wait--) continue;
    if (!(pressed & K_A)) continue;
    int cmd = s, tg = b->side * 3, tp = 9;
    if (s == 3) {
      cmd = flash_ready(b) ? choose_flash(b) : FOCUS;
      tg = 3;
      if (cmd >= FLASH0 && flashes[opal_kinds[b->kind].flash[cmd - FLASH0]].kind == FK_LANCE) tg = choose_foe(b, cmd, &tp);
      if (cmd == FOCUS && unarmed(b)) tg = next_bot(5, 1);
    } else if (!usable(b, s)) {
      sfx(SFX_BAD);
      continue;
    } else {
      int k = actions[pt(b, s)->act].kind;
      if (is_attack(k) || k == AK_MIMIC)
        tg = choose_foe(b, s, &tp);
      else if (k == AK_MEND || k == AK_REBUILD)
        tg = choose_mate(b, s);
    }
    if (cmd < 0 || tg < 0) { // changed their mind
      redraw = 2;
      continue;
    }
    sfx(SFX_OK);
    commit_cmd(b, cmd, tg, tp);
    break;
  }
  point(-1);
  b->oy = 0;
  strip_off();
  tip(TIP_TRACK);
  panel();
  const char *what = b->cmd < 3 ? actions[pt(b, b->cmd)->act].name : b->cmd == FOCUS ? unarmed(b) ? "Barge" : "Charge up" : flashes[opal_kinds[b->kind].flash[b->cmd - FLASH0]].name;
  tell(0, C_CYAN, JOIN(b->name, " gets ready: ", what, "."));
  if (b->tpart < 4) tell(1, C_PALE, JOIN("It's going for ", B[b->tgt].name, "'s ", part_low[b->tpart], "."));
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
  static const s16 px[3] = {34, 70, 92}, py[3] = {89, 74, 101};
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
      u16 *t = (u16 *)(HW_VRAM + 0x10000 + (768 + i * 8) * 32);
      dma_copy(t, ASSET(models[B[i].part[0] / 4].icon), 256);
      for (int k = 88; k < 128; k += k == 95 ? 25 : 1) t[k] = B[i].side ? 0xF4F4 : 0xFAFA; // orange under theirs on the track, blue under ours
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
#if defined(DEBUG_START) && DESKTOP
    if (getenv("GAME_FULL")) B[i].flash = 100, B[i].hp[2] = 0, B[i].hp[3] /= 3; // charged up and knocked about, to look at the lists
#endif
  }
  load_foes(T);
  load_video();
  for (int i = 0; i < 6; i++) B[i].ox = (s16)(B[i].side ? 110 : -110);
  objs_begin();
  vsync();
  DISPCNT = 0x1040 | 0x300;
  fade_level = 16;
  msg(T->name);
  tell(1, C_PALE, T->hail ? T->hail : T->n == 1 && !T->cast ? "is looking for trouble!" : "wants a " T_FIGHT "!");
  tell(2, C_GOLD, JOIN("\x0c ", B[3].name, T->n == 1 ? "" : " is the Captain."));
  fade(0, 10);
  sfx(SFX_ALERT);
  for (int f = 0; f < 18; f++) {
    for (int i = 0; i < 6; i++) B[i].ox = (s16)(B[i].ox * 3 / 4);
    bframe();
  }
  for (int i = 0; i < 6; i++) B[i].ox = 0;
  for (int i = 0; i < 40 && !(pressed & K_A); i++) bframe();
  if (!autoplay) {
    point(3);
    tip(TIP_WIN);
    point(-1);
    if (!spd_opt && G.wins > 2) tip(TIP_FAST);
  }
  panel();
  tell(0, C_GREY, "START: speed, auto, retreat");
  tell(1, C_GREY, "SELECT: how to fight");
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
  char mb[48], *q = str_cpy(mb, "You won!  $");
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
          e = str_cpy(e, " Dmg ");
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
  autoplay = ap_hands == 3 ? G.wins % 3 > 0 : !ap_hands;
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
      strip_off();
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
