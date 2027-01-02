// All full-screen menus: title, saves, workshop, almanac, shops, options, quest log, credits.
#include "menu.h"
#include "gfx.h"
#include "audio.h"
#include "battle.h"
#include "world.h"
Save G;
static EWRAM u8 pbuf[4096];

static struct {
  u8 on;
  s16 x, y;
} pv[3];

static u32 mt;
static const char GL[4][2] = {"\x07", "\x08", "\x09", "\x0b"};

const char *partner_name(void) { return G.nopal ? G.opal[0].nick : models[G.starter].name; }

int stat_hp(int p, int t) { return parts[p].hp * (160 + 8 * t) / 100; }

int stat_pow(int p, int t) { return parts[p].pow * (100 + 6 * t) / 100; }

static void mframe(void) {
  objs_begin();
  for (int i = 0; i < 3; i++)
    if (pv[i].on) obj_add(pv[i].x, pv[i].y - ((mt >> 4 & 3) == 3), 0, 3, i * 128, 0, 0, 0, 1);
  vsync();
  mt++;
}

static void preview(int i, int x, int y, const u8 *p, int gem) {
  compose_robot(pbuf, p, 0, gem, 0, 0);
  robot_to_vram(pbuf, i * 128);
  pv[i].on = 1;
  pv[i].x = (s16)x;
  pv[i].y = (s16)y;
}

static void open_screen(const char *title) { // plain canvas screen with a header
  AP(UI_MENU);
  if (!fade_level) fade_out();
  DISPCNT = SCREEN_OFF;
  pv[0].on = pv[1].on = pv[2].on = 0;
  gfx_init();
  BLDCNT = 0;
  pal_src[0] = 0x28A4;
  pal_load(256, master_pal, 240);
  objs_begin();
  vsync();
  DISPCNT = 0x1040 | 0x100;
  cv_fill(0, 0, 240, 160, C_WIN);
  cv_fill(0, 0, 240, 15, C_EDGE2);
  cv_fill(0, 15, 240, 1, C_BLACK);
  cv_text(8, 3, C_TEXT, title);
}

static void foot(const char *s) {
  cv_fill(0, 148, 240, 12, C_BLACK);
  cv_text(6, 149, C_PALE, s);
}

static int nav(int sel, int n) {
  if (!n) return 0;
  if (repeated & K_DOWN) {
    sfx(SFX_CURSOR);
    return (sel + 1) % n;
  }
  if (repeated & K_UP) {
    sfx(SFX_CURSOR);
    return (sel + n - 1) % n;
  }
  return sel;
}

// ---- items ----
void give(int kind, int id, int n) {
  char b[64];
  char *q = b;
  sfx(SFX_GET);
  if (kind == GV_PART) {
    G.own[id] = (u8)MIN(9, G.own[id] + n);
    q = str_cpy(q, GL[id & 3]);
    q = str_cpy(q, " Got ");
    q = str_cpy(q, parts[id].name);
    str_cpy(q, "!");
  } else if (kind == GV_MONEY) {
    G.money += (u32)id * (u32)MAX(n, 1);
    q = str_cpy(q, "Got $");
    str_num(q, id * MAX(n, 1));
  } else if (kind == GV_SCRAP) {
    G.scrap = (u16)(G.scrap + id);
    q = str_cpy(q, "Got ");
    q = str_num(q, id);
    str_cpy(q, " scrap!");
  } else if (kind == GV_OPAL) {
    if (G.nopal < 12) {
      Opal *o = &G.opal[G.nopal];
      int lv = n;
      for (int i = 0; i < G.nopal; i++) lv = MAX(lv, G.opal[i].lv - 1);
      opal_init(o, id, lv);
      for (int i = 0; i < 3; i++)
        if (G.team[i].opal == 255) {
          G.team[i].opal = G.nopal;
          break;
        }
      G.nopal++;
      q = str_cpy(q, "\x06 ");
      q = str_cpy(q, o->nick);
      str_cpy(q, " joined the team!");
    }
  } else if (kind == GV_KEY) {
    SETFLAG(KEYFLAG + id);
    q = str_cpy(q, "Got the ");
    q = str_cpy(q, key_names[id]);
    str_cpy(q, "!");
  } else {
    for (int i = 0; i < G.nopal; i++) {
      int u;
      opal_gain(&G.opal[i], id, &u);
    }
    q = str_cpy(q, "The team feels stronger!");
  }
  toast(b);
}

// ---- saves: slot 0 = auto, 1-3 manual ----
static u32 checksum(const Save *s) {
  u32 h = 2166136261u;
  const u8 *p = (const u8 *)s;
  for (u32 i = 0; i < offsetof(Save, sum); i++) h = (h ^ p[i]) * 16777619u;
  return h;
}

#define SLOT_AT(n) ((n) * 1536)

void save_game(int s) {
  G.magic = SAVE_MAGIC;
  G.ver = SAVE_VER;
  G.size = sizeof(Save);
  G.sum = checksum(&G);
  sram_write(SLOT_AT(s), &G, sizeof G);
}

static EWRAM Save tmps;

static int peek(int s) {
  sram_read(SLOT_AT(s), &tmps, sizeof tmps);
  return tmps.magic == SAVE_MAGIC && tmps.ver == SAVE_VER && tmps.size == sizeof(Save) && tmps.sum == checksum(&tmps) &&
         tmps.step < N_STEPS && tmps.map < N_MAPS && tmps.nopal <= 12;
}

int load_game(int s) {
  if (!peek(s)) return 0;
  G = tmps;
  opt_music = G.o_music;
  opt_sfx = G.o_sfx;
  job_fresh = 0;
  if (G.track > n_jobs || (G.track && !job_open(G.track - 1))) G.track = 0; // the list has changed since that version
  if (G.wins && !G.tips && G.o_speed == 1) G.o_speed = 0; // saved before there were tips, when fights went by too fast to read
  return 1;
}

static int slots_ui(int saving) {
  open_screen(saving ? "Save game" : "Load game");
  int sel = saving ? 0 : 0, n = saving ? 3 : 4;
  static const char *const nm[4] = {"Auto", "File 1", "File 2", "File 3"};
  for (int i = 0; i < n; i++) {
    int s = i + (saving ? 1 : 0), ok = peek(s), y = 20 + i * 31;
    cv_panel(8, y, 224, 29, C_WIN2, C_EDGE2);
    cv_text(14, y + 5, C_GOLD, nm[s]);
    if (!ok) {
      cv_text(60, y + 5, C_GREY, "Empty");
      continue;
    }
    cv_text(60, y + 5, C_TEXT, tmps.name);
    char b[40], *q = b;
    if (tmps.nopal) { // nobody to have a level until the first Cobber wakes
      q = str_cpy(q, "Lv ");
      q = str_num(q, tmps.opal[0].lv);
      q = str_cpy(q, "  ");
    }
    q = str_num(q, (int)(tmps.time / 216000));
    *q++ = ':';
    int m = (int)(tmps.time / 3600 % 60);
    if (m < 10) *q++ = '0';
    str_num(q, m);
    cv_right(226, y + 5, C_PALE, b);
    cv_text(60, y + 17, C_PALE, chapter_names[steps[tmps.step].chapter]);
  }
  foot("\x01 A: choose   B: back");
  fade_in();
  int old = -1;
  for (;;) {
    if (sel != old) {
      if (old >= 0) cv_text(2, 24 + old * 31, C_WIN, "\x01"), cv_fill(0, 20 + old * 31, 8, 24, C_WIN);
      cv_text(2, 24 + sel * 31, C_GOLD, "\x01");
      old = sel;
    }
    mframe();
    sel = nav(sel, n);
    if (pressed & K_B) {
      sfx(SFX_BACK);
      return -1;
    }
    if (pressed & K_A) {
      int s = sel + (saving ? 1 : 0);
      if (saving) {
        save_game(s);
        sfx(SFX_GET);
        toast("Saved!");
        return s;
      }
      if (peek(s)) {
        sfx(SFX_OK);
        return s;
      }
      sfx(SFX_BAD);
    }
  }
}

// ---- part cards ----
static void part_card(int x, int y, int p, int cmp) { // stats, with arrows against part cmp
  const Part *a = &parts[p], *c = cmp >= 0 && cmp != NOPART ? &parts[cmp] : 0;
  int legs = (p & 3) == 3, t = G.tune[p], ct = c ? G.tune[cmp] : 0;
  cv_panel(x, y, 232, 44, C_WIN2, C_EDGE2);
  char b[24];
#define CMP(v, w, lab, X, suf)                                                                              \
  do {                                                                                                      \
    cv_text(x + (X), y + 17, C_PALE, lab);                                                                  \
    char *q = str_num(b, v);                                                                                \
    str_cpy(q, suf);                                                                                        \
    int ex = cv_text(x + (X) + cv_width(lab) + 3, y + 17, C_TEXT, b);                                       \
    if (c && (v) != (w)) cv_text(ex + 1, y + 18, (v) > (w) ? C_GREEN : C_RED, (v) > (w) ? "\x03" : "\x04"); \
  } while (0)
  cv_text(x + 5, y + 4, C_GOLD, GL[p & 3]);
  int ex = cv_text(x + 16, y + 4, C_TEXT, a->name);
  if (t) {
    b[0] = '+';
    str_num(b + 1, t);
    cv_text(ex + 3, y + 4, C_GREEN, b);
  }
  cv_right(x + 227, y + 4, C_CYAN, legs ? leg_names[a->act] : actions[a->act].name);
  CMP(stat_hp(p, t), c ? stat_hp(cmp, ct) : 0, "HP", 5, "");
  if (legs) {
    CMP(a->pow, c ? c->pow : 0, "Speed", 52, "");
    CMP(a->acc, c ? c->acc : 0, "Dodge", 112, "");
    CMP(a->wind, c ? c->wind : 0, "Guard", 172, "%");
  } else {
    if (a->pow) CMP(stat_pow(p, t), c ? stat_pow(cmp, ct) : 0, "Dmg", 52, "");
    if (a->pow && actions[a->act].target == 0) CMP(a->acc, c ? c->acc : 0, "Hit", 100, "%");
    int s = 20 - a->wind - a->rec, cs = c ? 20 - c->wind - c->rec : 0;
    CMP(s, cs, "Haste", 152, "");
    if (a->uses) {
      str_cpy(str_num(str_cpy(b, "x"), a->uses), "");
      cv_right(x + 227, y + 17, C_ORANGE, b);
    }
  }
  cv_textn(x + 5, y + 30, C_PALE, legs ? leg_desc[a->act] : actions[a->act].desc, 60);
}

static int used_count(int p) {
  int n = 0;
  for (int i = 0; i < 3; i++)
    if (G.team[i].opal != 255)
      for (int k = 0; k < 4; k++) n += G.team[i].part[k] == p;
  return n;
}

static int tune_cost(int p) {
  int t = G.tune[p];
  return (t + 1) * (2 + parts[p].tier);
}

static int pick_part_ui(int who, int slot) {
  static EWRAM u8 L[256];
  int n = 0, cur = G.team[who].part[slot], sel = 0, top = 0;
rebuild:
  n = 0;
  for (int p = slot; p < N_PARTS; p += 4)
    if (G.own[p] && (G.own[p] > used_count(p) || p == cur)) {
      if (p == cur) sel = n;
      L[n++] = (u8)p;
    }
  sel = MIN(sel, MAX(n - 1, 0));
  for (int go = 1;;) {
    if (go) {
      go = 0;
      if (sel < top) top = sel;
      if (sel > top + 5) top = sel - 5;
      if (top > MAX(0, n - 6)) top = MAX(0, n - 6);
      cv_fill(80, 18, 160, 82, C_WIN);
      for (int i = 0; i < 6 && top + i < n; i++) {
        int p = L[top + i], y = 19 + i * 13;
        cv_fill(82, y, 152, 13, top + i == sel ? C_SEL : C_WIN2);
        cv_text(86, y + 3, p == cur ? C_GREEN : C_GOLD, p == cur ? "\x0d" : GL[slot]);
        cv_text(98, y + 3, C_TEXT, parts[p].name);
        char b[8];
        b[0] = 'x';
        str_num(b + 1, G.own[p]);
        cv_right(231, y + 3, C_PALE, b);
      }
      if (top) cv_text(226, 12, C_GOLD, "\x03");
      part_card(4, 101, L[sel], cur);
      u8 t[4];
      for (int k = 0; k < 4; k++) t[k] = G.team[who].part[k];
      t[slot] = L[sel];
      cv_fill(4, 88, 74, 10, C_WIN);
      if (t[0] / 4 == t[1] / 4 && t[0] / 4 == t[2] / 4 && t[0] / 4 == t[3] / 4) cv_center(4, 74, 88, C_CYAN, "\x0c True Blue");
      preview(0, 6, 22, t, opal_kinds[G.opal[G.team[who].opal].kind].gem);
      char b[48], *q = str_cpy(b, "A fit  B back  R tune ");
      q = str_num(q, tune_cost(L[sel]));
      q = str_cpy(q, "  SEL scrap (");
      q = str_num(q, G.scrap);
      str_cpy(q, ")");
      foot(b);
    }
    mframe();
    int s = nav(sel, n);
    if (repeated & K_RIGHT) s = MIN(n - 1, sel + 6);
    if (repeated & K_LEFT) s = MAX(0, sel - 6);
    if (s != sel) {
      sel = s;
      go = 1;
    }
    if (pressed & K_B) {
      sfx(SFX_BACK);
      return -1;
    }
    if (pressed & K_A) {
      sfx(SFX_EQUIP);
      return L[sel];
    }
    if (pressed & K_R) {
      int p = L[sel], c = tune_cost(p);
      if (G.tune[p] >= 9 || G.scrap < c)
        sfx(SFX_BAD);
      else {
        G.scrap = (u16)(G.scrap - c);
        G.tune[p]++;
        sfx(SFX_LEVEL);
      }
      go = 1;
    }
    if (pressed & K_SEL) {
      int p = L[sel];
      if (G.own[p] > used_count(p) && p != cur) {
        G.own[p]--;
        G.scrap = (u16)(G.scrap + 2 + parts[p].tier * 2);
        sfx(SFX_BREAK);
        goto rebuild;
      }
      sfx(SFX_BAD);
    }
  }
}

static int pick_opal_ui(int who) {
  int sel = G.team[who].opal, n = G.nopal;
  if (G.away && G.nopal < 2) return -1;
  for (int go = 1;;) {
    if (go) {
      go = 0;
      cv_fill(80, 18, 160, 82, C_WIN);
      int top = sel > 5 ? sel - 5 : 0;
      for (int i = 0; i < 6 && top + i < n; i++) {
        Opal *o = &G.opal[top + i];
        int y = 19 + i * 13;
        cv_fill(82, y, 152, 13, top + i == sel ? C_SEL : C_WIN2);
        cv_text(86, y + 3, C_CYAN, "\x06");
        int out = G.away && top + i == 0;
        cv_text(98, y + 3, out ? C_GREY : C_TEXT, o->nick);
        char b[12];
        str_num(str_cpy(b, "Lv "), o->lv);
        cv_right(231, y + 3, C_PALE, out ? "Away" : b);
      }
      Opal *o = &G.opal[sel];
      const OpalKind *k = &opal_kinds[o->kind];
      cv_panel(4, 101, 232, 44, C_WIN2, C_EDGE2);
      static const char *const sk[4] = {"Strike", "Shoot", "Tech", "Help"};
      for (int i = 0; i < 4; i++) {
        cv_text(9 + i * 57, 105, C_PALE, sk[i]);
        cv_num(9 + i * 57 + cv_width(sk[i]) + 3, 105, C_TEXT, o->skill[i]);
      }
      cv_textn(9, 118, C_TEXT, k->desc, 60);
      char b[60], *q = str_cpy(b, "Flash: ");
      for (int i = 0; i < 3; i++) {
        q = str_cpy(q, (i == 1 && o->lv < 10) || (i == 2 && o->lv < 20) ? "???" : flashes[k->flash[i]].name);
        if (i < 2) q = str_cpy(q, ", ");
      }
      cv_textn(9, 131, C_CYAN, b, 60);
      foot("A swap in  B back");
    }
    mframe();
    int s = nav(sel, n);
    if (s != sel) {
      sel = s;
      go = 1;
    }
    if (pressed & K_B) {
      sfx(SFX_BACK);
      return -1;
    }
    if (pressed & K_A) {
      if (G.away && !sel) {
        sfx(SFX_BAD);
        continue;
      }
      sfx(SFX_EQUIP);
      return sel;
    }
  }
}

void menu_workshop(void) {
  open_screen("Workshop");
  int who = 0, sel = 1;
  for (int go = 2;;) {
    if (go) {
      Cobber *c = &G.team[who];
      if (go == 2) {
        cv_fill(0, 16, 240, 132, C_WIN);
        cv_fill(80, 0, 160, 15, C_EDGE2);
        for (int i = 0; i < 3; i++) {
          int x = 84 + i * 52;
          if (i == who) cv_fill(x, 1, 50, 14, C_SEL);
          cv_textn(x + 3, 3,
                   G.team[i].opal == 255 ? C_GREY
                   : i == who            ? C_GOLD
                                         : C_TEXT,
                   G.team[i].opal == 255 ? "-" : G.opal[G.team[i].opal].nick, 9);
        }
        if (c->opal == 255) {
          pv[0].on = 0;
          cv_text(90, 50, C_GREY, "Empty spot.");
          cv_text(90, 64, C_GREY, "Find another opal!");
        } else
          preview(0, 6, 22, c->part, opal_kinds[G.opal[c->opal].kind].gem);
      }
      if (c->opal != 255) {
        Opal *o = &G.opal[c->opal];
        for (int i = 0; i < 5; i++) {
          int y = 20 + i * 15;
          cv_fill(80, y, 156, 14, i == sel ? C_SEL : C_WIN2);
          if (!i) {
            cv_text(84, y + 3, C_CYAN, "\x06");
            cv_text(96, y + 3, C_TEXT, o->nick);
            char b[12];
            str_num(str_cpy(b, "Lv "), o->lv);
            cv_right(232, y + 3, C_PALE, b);
          } else {
            int p = c->part[i - 1];
            cv_text(84, y + 3, C_GOLD, GL[i - 1]);
            int e = cv_text(96, y + 3, C_TEXT, parts[p].name);
            if (G.tune[p]) {
              char b[6] = "+";
              str_num(b + 1, G.tune[p]);
              cv_text(e + 3, y + 3, C_GREEN, b);
            }
          }
        }
        int full = 1;
        for (int k = 1; k < 4; k++) full &= c->part[k] / 4 == c->part[0] / 4;
        cv_fill(4, 88, 74, 10, C_WIN);
        cv_center(4, 74, 88, full ? C_CYAN : C_GREY, full ? "\x0c True Blue" : who ? "" : "\x0c Captain");
        cv_fill(4, 101, 232, 44, C_WIN);
        if (sel)
          part_card(4, 101, c->part[sel - 1], -1);
        else {
          cv_panel(4, 101, 232, 44, C_WIN2, C_EDGE2);
          cv_textn(9, 105, C_TEXT, opal_kinds[o->kind].desc, 60);
          cv_textn(9, 118, C_PALE, "Its skills grow with the moves you use.", 60);
        }
      }
      foot("L/R mate  A change  SEL captain  B done");
      go = 0;
      if (fade_level) fade_in();
    }
    mframe();
    int s = nav(sel, 5);
    if (s != sel) {
      sel = s;
      go = 1;
    }
    int d = repeated & (K_R | K_RIGHT) ? 1 : repeated & (K_L | K_LEFT) ? 2 : 0;
    if (d) {
      who = (who + d) % 3;
      go = 2;
      sfx(SFX_CURSOR);
    }
    if (pressed & (K_B | K_START)) {
      sfx(SFX_BACK);
      break;
    }
    Cobber *c = &G.team[who];
    if (pressed & K_SEL && who && c->opal != 255) {
      Cobber t = G.team[0];
      G.team[0] = *c;
      *c = t;
      who = 0;
      sfx(SFX_EQUIP);
      go = 2;
    }
    if (pressed & K_A && c->opal != 255) {
      sfx(SFX_OK);
      if (sel) {
        int p = pick_part_ui(who, sel - 1);
        if (p >= 0) c->part[sel - 1] = (u8)p;
      } else {
        int o = pick_opal_ui(who);
        if (o >= 0) {
          for (int i = 0; i < 3; i++)
            if (i != who && G.team[i].opal == o) G.team[i].opal = c->opal;
          c->opal = (u8)o;
        }
      }
      go = 2;
      cv_fill(80, 0, 160, 15, C_EDGE2);
    }
  }
  fade_out();
  pv[0].on = 0;
}

// ---- almanac ----
static void almanac(void) {
  open_screen("Almanac");
  int sel = 0, have = 0;
  for (int i = 0; i < N_PARTS; i++) have += G.own[i] > 0 || G.tune[i];
  for (int go = 1;;) {
    if (go) {
      go = 0;
      cv_fill(150, 0, 90, 15, C_EDGE2);
      char b[24], *q = str_num(b, have);
      *q++ = '/';
      str_num(q, N_PARTS);
      cv_right(232, 3, C_GOLD, b);
      cv_fill(0, 16, 240, 132, C_WIN);
      int top = CLAMP(sel - 4, 0, N_MODELS - 9);
      for (int i = 0; i < 9; i++) {
        int m = top + i, y = 18 + i * 14, n = 0;
        for (int k = 0; k < 4; k++) n += G.own[m * 4 + k] > 0;
        cv_fill(4, y, 96, 14, m == sel ? C_SEL : C_WIN2);
        cv_text(8, y + 3, n == 4 ? C_CYAN : n ? C_TEXT : C_GREY, n ? models[m].name : "???");
      }
      const Model *m = &models[sel];
      u8 p[4];
      int n = 0;
      for (int k = 0; k < 4; k++) {
        p[k] = (u8)(G.own[sel * 4 + k] ? sel * 4 + k : NOPART);
        n += p[k] != NOPART;
      }
      cv_panel(106, 18, 130, 128, C_WIN2, C_EDGE2);
      if (n)
        preview(0, 110, 22, p, 0);
      else
        pv[0].on = 0;
      cv_text(178, 24, C_PALE, n ? m->animal : "???");
      for (int k = 0; k < 4; k++) {
        cv_text(178, 38 + k * 12, p[k] != NOPART ? C_GREEN : C_GREY, GL[k]);
        cv_num(190, 38 + k * 12, p[k] != NOPART ? C_TEXT : C_GREY, G.own[sel * 4 + k]);
      }
      cv_wrap(111, 90, 122, C_TEXT, n ? m->blurb : "Not found yet.", 2);
      cv_wrap(111, 115, 122, C_GOLD, model_where[sel], 3);
      foot("\x03\x04 browse   B back");
      if (fade_level) fade_in();
    }
    mframe();
    int s = nav(sel, N_MODELS);
    if (repeated & K_RIGHT) s = MIN(N_MODELS - 1, sel + 8);
    if (repeated & K_LEFT) s = MAX(0, sel - 8);
    if (s != sel) {
      sel = s;
      go = 1;
    }
    if (pressed & K_B) {
      sfx(SFX_BACK);
      break;
    }
  }
  fade_out();
  pv[0].on = 0;
}

// ---- quest log ----
static void quest_story(void) { // page 1: the story so far, and what is in your pockets
  const Step *s = &steps[G.step];
  if (s->chapter <= 14) {
    char b[40], *q = str_cpy(b, "Chapter ");
    str_cpy(str_num(q, s->chapter), ":");
    cv_text(cv_text(18, 16, C_CYAN, b) + 4, 16, C_TEXT, chapter_names[s->chapter]);
  } else
    cv_text(18, 16, C_CYAN, chapter_names[s->chapter]);
  cv_text(18, 34, C_GOLD, "\x0c What to do next");
  cv_wrap(18, 47, 204, C_TEXT, s->text, 3);
  cv_fill(18, 84, 204, 1, C_EDGE2);
  cv_text(18, 89, C_PALE, "Keepsakes:");
  if (ring_total()) {
    char b[24], *q = str_cpy(b, "Show ribbons: ");
    q = str_num(q, ring_total());
    q = str_cpy(q, "/");
    str_num(q, n_rings * 3);
    cv_right(222, 89, C_GOLD, b);
  }
  int n = 0, x = 18, y = 101;
  for (int i = 0; i < N_KEYS; i++) {
    if (!FLAG(KEYFLAG + i)) continue;
    int w = cv_width(key_names[i]) + 10;
    if (x + w > 224) {
      x = 18;
      y += 11;
    }
    if (y > 138) break;
    cv_text(x, y, C_TEXT, key_names[i]);
    x += w;
    n++;
  }
  if (!n) cv_text(18, 101, C_GREY, "None yet");
}

#define JOBPP 4
static int quest_jobs(int page, int sel) { // the other pages: people who are still waiting for a hand. Gives the highlighted job
  static u8 ready[JOBPP], looked;          // finding the way takes a moment: once for each page
  cv_text(18, 16, C_CYAN, "Odd jobs");
  int n = 0, y = 33, at = -1, can = 0;
  if (sel < 0) looked = 0, sel = ~sel;
  for (int i = 0; i < n_jobs; i++) {
    if (!job_open(i)) continue;
    if (n++ / JOBPP != page) continue;
    int k = (n - 1) % JOBPP, on = k == sel;
    if (!(looked >> k & 1)) ready[k] = (u8)job_ready(i), looked |= (u8)(1 << k);
    if (on) at = i, can = ready[k];
    cv_fill(14, y - 2, 212, 24, on ? C_SEL : C_WIN);
    cv_text(18, y, C_GOLD, jobs[i].name);
    if (G.track == i + 1)
      cv_right(222, y, C_CYAN, "following");
    else if (!ready[k])
      cv_right(222, y, C_GREY, "not yet");
    cv_text(18, y + 11, C_TEXT, jobs[i].text);
    y += 25;
  }
  if (at >= 0)
    cv_text(18, 138, C_GREY,
            G.track == at + 1      ? "A: follow the story again"
            : jobs[at].sub == 255  ? "You'll have to find this one yourself"
            : can                  ? "A: follow this one with the arrow"
                                   : "A: follow it, once there's a way there");
  if (!n)
    cv_wrap(18, 47, 204, C_GREY, "Nobody's waiting on you right now. Have a yarn with people: somebody always needs a hand.",
            3);
  return at;
}

void menu_quest(void) {
  sfx(SFX_OPEN);
  cv_fill(0, 0, 240, 28, 0);
  int n = 0, page = 0, sel = 0, at = -1;
  for (int i = 0; i < n_jobs; i++) n += job_open(i);
  int pages = 2 + (n ? (n - 1) / JOBPP : 0);
  if (job_fresh && job_open(job_fresh - 1)) { // just noted: straight to it
    int k = 0;
    for (int i = 0; i < job_fresh - 1; i++) k += job_open(i);
    page = 1 + k / JOBPP;
    sel = k % JOBPP;
  }
  job_fresh = 0;
  u8 was = script_on;
  script_on = 1;
  for (int draw = 1, shown = -1;;) {
    if (draw) {
      draw = 0;
      cv_window(8, 8, 224, 144);
      cv_fill(18, 28, 204, 1, C_EDGE2);
      char b[16], *q = str_num(b, page + 1);
      *q++ = '/';
      str_num(q, pages);
      cv_right(222, 16, C_GREY, b);
      if (page)
        at = quest_jobs(page - 1, page == shown ? sel : ~sel);
      else
        quest_story();
      shown = page;
    }
    world_frame();
    int here = page ? MIN(JOBPP, n - (page - 1) * JOBPP) : 0;
    if (pressed & K_A && here > 0) {
      if (at >= 0 && jobs[at].sub != 255) {
        G.track = (u8)(G.track == at + 1 ? 0 : at + 1);
        G.o_guide = 1;
        sfx(SFX_OK);
      } else
        sfx(SFX_BAD);
      draw = 1;
    } else if (pressed & (K_RIGHT | K_LEFT | K_A)) {
      page = (page + (pressed & K_LEFT ? pages - 1 : 1)) % pages;
      sel = 0;
      draw = 1;
      sfx(SFX_CURSOR);
    } else if (here > 1 && repeated & (K_UP | K_DOWN)) {
      sel = nav(sel, here);
      draw = 1;
    } else if (pressed & ~(K_UP | K_DOWN))
      break;
  }
  script_on = was;
  sfx(SFX_BACK);
  cv_clear();
}

static void options(void) {
  open_screen("Options");
  static const char *const nm[7] = {"Text speed", "Battle speed", "Reduce flashing", "Guide arrow",
                                    "Always run", "Music volume", "Sound volume"};
  static const char *const tx[3] = {"Relaxed", "Quick", "Instant"};
  static const char *const bs[3] = {"1x", "2x", "4x"};
  static const char *const oo[2] = {"Off", "On"};
  static const char *const vl[5] = {"Off", "1", "2", "3", "4"};
  int sel = 0;
  for (int go = 1;;) {
    u8 *v[7] = {&G.o_text, &G.o_speed, &G.o_flash, &G.o_guide, &G.o_run, &G.o_music, &G.o_sfx};
    static const u8 mx[7] = {3, 3, 2, 2, 2, 5, 5};
    if (go) {
      go = 0;
      for (int i = 0; i < 7; i++) {
        int y = 22 + i * 17;
        cv_fill(8, y, 224, 15, i == sel ? C_SEL : C_WIN2);
        cv_text(14, y + 3, C_TEXT, nm[i]);
        const char *s = i == 0 ? tx[*v[i]] : i == 1 ? bs[*v[i]] : i < 5 ? oo[*v[i]] : vl[*v[i]];
        cv_right(224, y + 3, C_GOLD, s);
      }
      foot("\x02\x01 change   B back");
      if (fade_level) fade_in();
    }
    mframe();
    int s = nav(sel, 7);
    if (s != sel) {
      sel = s;
      go = 1;
    }
    int d = repeated & (K_RIGHT | K_A) ? 1 : repeated & K_LEFT ? mx[sel] - 1 : 0;
    if (d) {
      *v[sel] = (u8)((*v[sel] + d) % mx[sel]);
      opt_music = G.o_music;
      opt_sfx = G.o_sfx;
      sfx(SFX_CURSOR);
      go = 1;
    }
    if (pressed & K_B) {
      sfx(SFX_BACK);
      break;
    }
  }
  fade_out();
}

int menu_main(void) { // overlay on the map; returns 1 when the world was replaced
  static const char *const o[6] = {"Workshop", "Almanac", "Quest", "Save", "Options", "Title"};
  static int sel;
  objs_begin();
  int dirty = 1;
  script_on = 1;
  for (;;) {
    if (dirty) {
      dirty = 0;
      cv_window(160, 6, 76, 92);
      cv_window(160, 100, 76, 54);
      cv_text(168, 107, C_GOLD, "$");
      cv_num(176, 107, C_TEXT, (int)G.money);
      cv_text(168, 121, C_PALE, "Scrap");
      cv_num(200, 121, C_TEXT, G.scrap);
      int m = (int)(G.time / 3600);
      char b[16], *q = str_num(b, m / 60);
      *q++ = ':';
      if (m % 60 < 10) *q++ = '0';
      str_num(q, m % 60);
      cv_text(168, 135, C_PALE, b);
      for (int i = 0; i < 6; i++) {
        cv_fill(164, 11 + i * 14, 68, 13, i == sel ? C_SEL : C_WIN);
        cv_text(170, 14 + i * 14, C_TEXT, o[i]);
      }
    }
    world_frame();
    int s = nav(sel, 6);
    if (s != sel) {
      sel = s;
      dirty = 1;
    }
    if (pressed & (K_B | K_START)) {
      sfx(SFX_BACK);
      break;
    }
    if (!(pressed & K_A)) continue;
    sfx(SFX_OK);
    if (sel == 2) {
      cv_clear();
      menu_quest();
      script_on = 0;
      return 0;
    }
    if (sel == 0)
      menu_workshop();
    else if (sel == 1)
      almanac();
    else if (sel == 3) {
      G.x = act[0].cx;
      G.y = act[0].cy;
      G.dir = act[0].dir;
      slots_ui(1);
      fade_out();
    } else if (sel == 4)
      options();
    else {
      cv_clear();
      cv_window(40, 50, 160, 40);
      cv_center(40, 160, 58, C_TEXT, "Back to the title screen?");
      cv_center(40, 160, 72, C_PALE, "A yes    B no");
      int yes = 0;
      for (;;) {
        world_frame();
        if (pressed & K_A) {
          yes = 1;
          break;
        }
        if (pressed & K_B) break;
      }
      cv_clear();
      if (yes) {
        fade_out();
        script_on = 0;
        return 1;
      }
      dirty = 1;
      continue;
    }
    world_reload();
    world_frame();
    fade_in();
    dirty = 1;
  }
  script_on = 0;
  cv_clear();
  return 0;
}

void menu_shop(int id) {
  const Shop *S = &shops[id];
  open_screen(S->name);
  int sel = 0, top = 0, n = S->n;
  for (int go = 1;;) {
    if (go) {
      go = 0;
      if (sel < top) top = sel;
      if (sel > top + 5) top = sel - 5;
      cv_fill(140, 0, 100, 15, C_EDGE2);
      char b[16];
      b[0] = '$';
      str_num(b + 1, (int)G.money);
      cv_right(232, 3, C_GOLD, b);
      cv_fill(0, 16, 240, 84, C_WIN);
      for (int i = 0; i < 6 && top + i < n; i++) {
        int p = S->item[top + i], y = 19 + i * 13;
        cv_fill(82, y, 152, 13, top + i == sel ? C_SEL : C_WIN2);
        cv_text(86, y + 3, C_GOLD, GL[p & 3]);
        cv_text(98, y + 3, C_TEXT, parts[p].name);
        str_num(b + 1, parts[p].price);
        b[0] = '$';
        cv_right(231, y + 3, G.money >= parts[p].price ? C_TEXT : C_RED, b);
      }
      int p = S->item[sel], k = p & 3;
      part_card(4, 101, p, G.team[0].part[k]);
      u8 t[4];
      for (int i = 0; i < 4; i++) t[i] = (u8)(i == k ? p : G.team[0].part[i]);
      preview(0, 6, 22, t, 0);
      char f[48], *q = str_cpy(f, "A buy  B leave   You own ");
      str_num(q, G.own[p]);
      foot(f);
      if (fade_level) fade_in();
    }
    mframe();
    int s = nav(sel, n);
    if (s != sel) {
      sel = s;
      go = 1;
    }
    if (pressed & K_B) {
      sfx(SFX_BACK);
      break;
    }
    if (pressed & K_A) {
      int p = S->item[sel];
      if (G.money < parts[p].price || G.own[p] >= 9)
        sfx(SFX_BAD);
      else {
        G.money -= parts[p].price;
        G.own[p]++;
        sfx(SFX_BUY);
      }
      go = 1;
    }
  }
  fade_out();
  pv[0].on = 0;
}

int travel_menu(void) {
  int l[16], n = 0;
  for (int i = 0; i < N_TRAVEL; i++)
    if (FLAG(travel_flag[i])) l[n++] = i;
  open_screen(T_COACH);
  if (!n) {
    toast("No stops on your card yet.");
    fade_out();
    return -1;
  }
  int sel = 0;
  for (int go = 1;;) {
    if (go) {
      go = 0;
      for (int i = 0; i < n; i++) {
        int x = n > 8 ? 8 + i / 8 * 113 : 64, y = 22 + i % 8 * 15;
        cv_fill(x, y, 111, 14, i == sel ? C_SEL : C_WIN2);
        cv_text(x + 7, y + 3, C_TEXT, travel_name[l[i]]);
      }
      foot("A hop on   B stay");
      if (fade_level) fade_in();
    }
    mframe();
    int s = nav(sel, n);
    if (pressed & (K_LEFT | K_RIGHT) && n > 8) s = sel < 8 ? MIN(sel + 8, n - 1) : sel - 8;
    if (s != sel) {
      sel = s;
      go = 1;
    }
#ifdef AUTOPILOT
    extern int ap_coach(int);
    for (int i = 0; i < n; i++)
      if (ap_coach(l[i])) {
        fade_out();
        return l[i];
      }
#endif
    if (pressed & K_B) {
      sfx(SFX_BACK);
      fade_out();
      return -1;
    }
    if (pressed & K_A) {
      sfx(SFX_OK);
      fade_out();
      return l[sel];
    }
  }
}

// ---- title, new game ----
static void show_back(int pic) {
  extern int pic_index(int);
  DISPCNT = SCREEN_OFF;
  gfx_init();
  const Pic *p = pics + pic_index(pic);
  dma_copy(HW_VRAM, ASSET(p->pix), 480 * 64);
  u16 *m = MAPBLOCK(29);
  for (int y = 0; y < 32; y++)
    for (int x = 0; x < 32; x++) m[y * 32 + x] = (u16)(x < 30 && y < 16 ? y * 30 + x : 479);
  pal_load(0, (const u16 *)ASSET(p->pal), 224);
  BGCNT(1) = 3 | 1 << 7 | 29 << 8;
  scroll[2] = scroll[3] = 0;
  BLDCNT = 0;
  cv_fill(0, 128, 240, 32, C_BLACK);
  objs_begin();
  vsync();
  DISPCNT = 0x1040 | 0x300;
}

void new_game(void) {
  mem_set(&G, 0, sizeof G);
  for (int i = 0; i < 3; i++) {
    G.team[i].opal = 255;
    for (int k = 0; k < 4; k++) G.team[i].part[k] = NOPART;
  }
  G.o_guide = 1;
  G.o_music = 3;
  G.o_sfx = 3;
  G.o_text = 1;
  G.o_speed = 0; // (fights suggest a quicker one once you've won a few)
  G.money = 300;
  str_cpy(G.name, T_HERO);
  opt_music = opt_sfx = 3;
  follow_on = 1;
}

int title_screen(void) { // returns 1 once G is ready
  for (;;) {
    AP(UI_TITLE);
    music_play(MUS_TITLE);
    show_back(PIC_TITLE);
    int any = 0, best = 0;
    u32 bt = 0;
    for (int i = 0; i < 4; i++)
      if (peek(i)) {
        any = 1;
        if (tmps.time >= bt) {
          bt = tmps.time;
          best = i;
        }
      }
    const char *o[3];
    int n = 0, id[3];
    if (any) {
      o[n] = "Continue";
      id[n++] = 0;
    }
    o[n] = "New game";
    id[n++] = 1;
    if (any) {
      o[n] = "Load file";
      id[n++] = 2;
    }
    int sel = 0;
    if (fade_level) fade(0, 20);
    for (int go = 1;;) {
      if (go) {
        go = 0;
        cv_fill(0, 128, 240, 32, C_BLACK);
        for (int i = 0; i < n; i++) {
          int x = 120 - n * 38 + i * 76;
          if (i == sel) cv_panel(x + 2, 135, 72, 17, C_SEL, C_EDGE);
          cv_center(x, 76, 139, i == sel ? C_TEXT : C_GREY, o[i]);
        }
      }
      objs_begin();
      vsync();
      rnd();
      int s = sel;
      if (repeated & (K_RIGHT | K_DOWN)) s = (sel + 1) % n;
      if (repeated & (K_LEFT | K_UP)) s = (sel + n - 1) % n;
      if (s != sel) {
        sel = s;
        go = 1;
        sfx(SFX_CURSOR);
      }
      if (pressed & (K_A | K_START)) break;
    }
    sfx(SFX_OK);
    rnd_seed(rnd() ^ frames * 2654435761u);
    if (id[sel] == 1) {
      fade_out();
      new_game();
      return 1;
    }
    if (id[sel] == 0) {
      fade_out();
      if (load_game(best)) return 2;
      continue;
    }
    fade_out();
    int s = slots_ui(0);
    fade_out();
    if (s >= 0 && load_game(s)) return 2;
  }
}

void name_entry(char *out, const char *title, int mx) {
  open_screen(title);
  AP(UI_NAME);
  static const char *const rows[5] = {"ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "abcdefghijklm", "nopqrstuvwxyz", "0123456789-' "};
  int n = str_len(out), x = 6, y = n ? 5 : 0, fresh = n > 0;
  for (int go = 1;;) {
    if (go) {
      go = 0;
      cv_panel(60, 24, 120, 20, C_WIN2, C_EDGE);
      cv_center(60, 120, 29, C_TEXT, out);
      for (int j = 0; j < 5; j++)
        for (int i = 0; i < 13; i++) {
          cv_fill(16 + i * 16, 52 + j * 16, 15, 15, i == x && j == y ? C_SEL : C_WIN);
          char b[2] = {rows[j][i], 0};
          cv_center(16 + i * 16, 15, 55 + j * 16, C_TEXT, b[0] == ' ' ? "_" : b);
        }
      cv_fill(84, 133, 72, 14, y == 5 ? C_SEL : C_WIN2);
      cv_center(84, 72, 135, y == 5 ? C_GOLD : C_TEXT, "Done");
      foot("A choose   B delete   START done");
      if (fade_level) fade_in();
    }
    mframe();
    int ox = x, oy = y;
    if (repeated & K_RIGHT && y < 5) x = (x + 1) % 13;
    if (repeated & K_LEFT && y < 5) x = (x + 12) % 13;
    if (repeated & K_DOWN) y = (y + 1) % 6;
    if (repeated & K_UP) y = (y + 5) % 6;
    if (ox != x || oy != y) {
      go = 1;
      sfx(SFX_CURSOR);
    }
    int done = pressed & K_START || (pressed & K_A && y == 5);
    if (pressed & K_A && y < 5 && (n < mx || fresh)) {
      if (fresh) n = 0; // typing replaces the suggested name
      fresh = 0;
      out[n++] = rows[y][x];
      out[n] = 0;
      go = 1;
      sfx(SFX_TICK);
    }
    if (repeated & K_B && n) {
      fresh = 0;
      out[--n] = 0;
      go = 1;
      sfx(SFX_BACK);
    }
    if (!done) continue;
    int seen = 0;
    for (int i = 0; i < n; i++) seen |= out[i] != ' ';
    sfx(seen ? SFX_OK : SFX_BAD);
    if (seen) break;
  }
  fade_out();
}

int pick_partner(void) {
  open_screen("Which frame suits this opal?");
  AP(UI_PICK);
  for (int i = 0; i < 3; i++) {
    u8 p[4];
    for (int k = 0; k < 4; k++) p[k] = (u8)(i * 4 + k);
    preview(i, 12 + i * 76, 22, p, 0);
  }
  static const char *const ro[3] = {"Fast and fierce. Strikes up close.", "Sharp shooter. Hits from a distance.",
                                    "Tough and steady. Guards the team."};
  int sel = 0;
  for (int go = 1;;) {
    if (go) {
      go = 0;
      for (int i = 0; i < 3; i++) {
        cv_fill(8 + i * 76, 90, 72, 15, i == sel ? C_SEL : C_WIN2);
        cv_center(8 + i * 76, 72, 93, i == sel ? C_GOLD : C_TEXT, models[i].name);
      }
      cv_panel(8, 110, 224, 34, C_WIN2, C_EDGE2);
      cv_text(14, 115, C_CYAN, models[sel].animal);
      cv_text(14, 129, C_TEXT, ro[sel]);
      foot("\x02\x01 look   A choose");
      if (fade_level) fade_in();
    }
    mframe();
    int s = sel;
    if (repeated & K_RIGHT) s = (sel + 1) % 3;
    if (repeated & K_LEFT) s = (sel + 2) % 3;
    if (s != sel) {
      sel = s;
      go = 1;
      sfx(SFX_CURSOR);
    }
    if (pressed & K_A) {
      sfx(SFX_GET);
      break;
    }
  }
  G.starter = (u8)sel;
  G.nopal = 1;
  opal_init(&G.opal[0], 0, 3);
  str_cpy(G.opal[0].nick, models[sel].name);
  for (int k = 0; k < 4; k++) {
    G.own[sel * 4 + k] = 1;
    G.team[0].part[k] = (u8)(sel * 4 + k);
    G.own[12 + k] = 2;
  }
  G.team[0].opal = 0;
  for (int i = 1; i < 3; i++)
    for (int k = 0; k < 4; k++) G.team[i].part[k] = (u8)(12 + k);
  for (int i = 0; i < 40; i++) mframe();
  fade_out();
  pv[0].on = pv[1].on = pv[2].on = 0;
  return sel;
}

void credits(void) {
  music_play(MUS_CREDITS);
  for (int i = 0; i < n_credits; i++) {
    const char *s = credit_lines[i];
    if (s[0] == '@') {
      fade_out();
      show_back(s[1] - 'A');
      fade(0, 16);
      continue;
    }
    cv_fill(0, 128, 240, 32, C_BLACK);
    int nl = 0;
    for (const char *q = s; *q; q++) nl += *q == '\n';
    if (nl) {
      char a[64];
      int k = 0;
      while (s[k] != '\n' && k < 63) {
        a[k] = s[k];
        k++;
      }
      a[k] = 0;
      cv_center(0, 240, 132, C_GOLD, a);
      cv_center(0, 240, 145, C_TEXT, s + k + 1);
    } else
      cv_center(0, 240, 139, C_TEXT, s);
    for (int f = 0; f < 200; f++) {
      objs_begin();
      vsync();
      if (f > 20 && pressed & (K_A | K_B | K_START)) break;
    }
  }
  fade(16, 30);
  music_stop();
}
