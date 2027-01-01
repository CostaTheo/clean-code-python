// The Show Circuit: every town's ring puts on three rounds, as often as you like. Its people are fixed, but what they
// field is drawn from the ring's own pool at your level, so it's always a fair fight and there are always new parts to win.
#include "battle.h"
#include "audio.h"
#include "menu.h"
#include "sys.h"
#include "world.h"

static u8 at, rank, round_, ord[12];

void ring_enter(int id) {
  int n = rings[id].nwho - 1;
  at = (u8)id;
  rank = round_ = 0;
  for (int i = 0; i < n; i++) ord[i] = (u8)i;
  for (int i = n - 1; i > 0; i--) {
    int k = rnd_range(0, i);
    u8 t = ord[i];
    ord[i] = ord[k];
    ord[k] = t;
  }
}

void ring_rank(int r) { rank = (u8)r; }

int ring_ribbons(void) { return G.rib[at]; }

int ring_total(void) {
  int n = 0;
  for (int i = 0; i < n_rings; i++) n += G.rib[i];
  return n;
}

static int best_level(int *n) {
  int lv = 1;
  *n = 0;
  for (int i = 0; i < 3; i++)
    if (G.team[i].opal != 255) {
      lv = MAX(lv, G.opal[G.team[i].opal].lv);
      ++*n;
    }
  return lv;
}

const Team *ring_team(void) {
  static Team t;
  static const s8 up[3][3] = {{-2, -2, -1}, {-1, 0, 0}, {0, 0, 1}};
  static const u8 might[3] = {88, 94, 90}; // measured with tests/rings.py
  const Ring *r = rings + at;
  int n, lv = best_level(&n), rd = MIN(round_, 2);
  int cap = MIN(1 + lv / 9 + (rank == 2), 5), L = CLAMP(lv + up[rank][rd], 2, 60);
  const RingWho *w = ring_who + r->who + (rank == 2 && rd == 2 ? r->nwho - 1 : ord[rd % (r->nwho - 1)]);
  u8 m[3];
  round_++;
  t.name = w->name;
  t.cast = w->cast;
  t.hail = w->hail;
  t.lose = w->lose;
  t.bg = r->bg;
  t.music = r->music;
  t.n = (u8)MAX(n, 1);
  t.ai = rank ? 3 : 2;
  t.tune = (u8)(rank == 2 ? lv / 8 : rank ? lv / 16 : 0); // you get better at the workshop, and so do they
  t.might = might[rank];
  t.you = -99;
  t.money = (u16)(L * (5 + 2 * rank));
  for (int i = 0; i < t.n; i++) {
    for (int k = 0; k < 60; k++) {
      int c = r->pool[rnd_range(0, r->n - 1)], dup = 0, tier = parts[c * 4].tier;
      for (int j = 0; j < i; j++) dup |= m[j] == c;
      m[i] = (u8)c;
      if (dup || tier > cap + (k > 40)) continue;
      if (k > 20 || tier >= cap - 1 - (rank == 0)) break; // the good stuff comes out as you get better
    }
    t.f[i].opal = (u8)(rank == 2 && !i ? OPAL_ACE : OPAL_SHOW);
    t.f[i].lv = (u8)(i ? MAX(L - 1, 2) : L);
    for (int s = 0; s < 4; s++) t.f[i].part[s] = (u8)(m[i] * 4 + s);
  }
  if (t.n > 1 && rank) { // and somebody's been at the spares box
    int i = rnd_range(0, t.n - 1), s = rnd_range(1, 2);
    t.f[i].part[s] = (u8)(m[(i + 1) % t.n] * 4 + s);
  }
  return &t;
}

void ring_award(void) {
  static const char *const col[3] = {"green", "blue", "purple"};
  int n, lv = best_level(&n), first = G.rib[at] <= rank;
  char b[64], *q;
  if (first) {
    G.rib[at] = (u8)(rank + 1);
    q = str_cpy(b, "You won the ");
    q = str_cpy(q, col[rank]);
    str_cpy(q, " ribbon!");
    sfx(SFX_GET);
    toast(b);
  }
  give(GV_MONEY, lv * (first ? 20 : 10) * (rank + 1), 0);
  give(GV_SCRAP, (first ? 12 : 5) * (rank + 1), 0);
  if (first && rank == 2) give(GV_PART, rings[at].prize, 0);
}
