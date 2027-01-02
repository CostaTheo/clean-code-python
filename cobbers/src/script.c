// Story bytecode interpreter + dialogue boxes.
#include "world.h"
#include "gfx.h"
#include "audio.h"
#include "menu.h"
#include "battle.h"
static int face_on = -1, face_ex;
static u8 box_on;
static const char *box_name;
static int pic_on;
static void partner_away(int out);
static const u16 talk_speed[3] = {1, 2, 255};

static void idle_frame(void) {
  if (pic_on) {
    objs_begin();
    vsync();
  } else
    world_frame();
}

static void face_draw(void) {
  if (face_on >= 0) obj_add(6, 50, 0, 3, 512 + 64, 14, 0, 0, 0);
}

static void talk_frame(void) { // world keeps living behind the box
  AP_BACK(UI_TALK, UI_ASK);
  if (pic_on) {
    objs_begin();
    face_draw();
    vsync();
    return;
  }
  for (int i = 0; i < NACT; i++) {
    extern void actor_tick_ext(int);
    actor_tick_ext(i);
  }
  extern void world_draw_ext(void);
  world_draw_ext();
  face_draw();
  vsync();
  G.time++;
}

static void set_face(int who, int ex) {
  const Person *p = cast + who;
  if (!p->face[0]) {
    face_on = -1;
    return;
  }
  if (!p->face[ex]) ex = 0;
  if (face_on == who && face_ex == ex) return;
  queue_copy(HW_VRAM + 0x10000 + 32 * (512 + 64), ASSET(p->face[ex]), 2048);
  pal_load(256 + 14 * 16, (const u16 *)ASSET(p->pal), 16);
  face_on = who;
  face_ex = ex;
}

void say_end(void) {
  if (box_on) {
    cv_fill(0, 96, 240, 64, 0);
    cv_fill(0, 40, 240, 56, 0);
    box_on = 0;
  }
  face_on = -1;
}

static const char *who_name(int who) { return who == WHO_PARTNER ? partner_name() : who == WHO_ME ? G.name : cast[who].name; }

int say(int who, int ex, const char *t) { // pages split by CH_PAGE, lines by \n
  extern void world_banner_off(void);
  world_banner_off();
#if defined(AUTOPILOT) && DESKTOP
  extern void stage_say(int);
  stage_say(who);
#endif
  if (who)
    set_face(who == WHO_ME ? (G.look ? WHO_TULLY_B : WHO_TULLY_A) : who == WHO_PARTNER ? WHO_CASSIUS + G.starter : who, ex);
  else
    face_on = -1;
  const char *n = who ? who_name(who) : 0;
  if (!box_on) cv_window(0, 113, 240, 47);
  if (!box_on || n != box_name) {
    cv_fill(0, 96, 240, 17, 0);
    cv_fill(4, 113, 232, 1, C_BLACK);
    cv_fill(3, 114, 234, 1, C_EDGE);
    if (n) {
      int w = cv_width(n) + 14, x = face_on >= 0 ? 76 : 6;
      cv_panel(x, 101, w, 14, C_EDGE2, C_BLACK);
      cv_text(x + 7, 104, C_TEXT, n);
    }
    box_name = n;
  }
  box_on = 1;
  int pit = who ? cast[who == WHO_PARTNER ? WHO_CASSIUS + G.starter : who].pitch : 0;
  for (;;) {
    int x = 9, y = 119, col = who ? C_TEXT : C_PALE, n = 0, fast = 0;
    cv_fill(3, 116, 234, 41, C_WIN);
    const char *s = t;
    char ch;
    while ((ch = *s) && ch != CH_PAGE) {
      s++;
      if (ch == '\n') {
        y += 12;
        x = 9;
        continue;
      }
      if ((u8)ch >= 0x10 && (u8)ch < 0x1C) {
        col = ch - 0x10;
        if (col == C_TEXT && !who) col = C_PALE;
        continue;
      }
      char b[2] = {ch, 0};
      x = cv_text(x, y, col, b);
      if (pressed & (K_A | K_B)) fast = 1;
      if (ch != ' ' && pit && !fast && n % 5 == 0) sfx_pitch(SFX_TALK, pit);
      n++;
      if (keys & K_L) continue;
      int sp = G.o_text >= 2 ? 999 : fast ? 8 : G.o_text ? 2 : 1;
      if (n % sp == 0) {
        talk_frame();
        if (!G.o_text && !fast && (ch == '.' || ch == '!' || ch == '?' || ch == ',') && (*s == ' ' || *s == '\n'))
          for (int i = 0; i < 5 && !(pressed & (K_A | K_B)); i++) talk_frame();
      }
      (void)talk_speed;
    }
    talk_frame();
    int last = !*s;
#ifdef AUTOPILOT
    ap_read = n;
#endif
    for (int k = 0;; k++) {
      if (pressed & (K_A | K_B) || keys & K_L) break;
      cv_fill(226, 146, 8, 9, C_WIN);
      if (k >> 4 & 1) cv_text(226, 147, C_GOLD, "\x04");
      talk_frame();
      if (last && k == 0 && !*s) {
      }
    }
    cv_fill(226, 146, 8, 9, C_WIN);
    sfx(SFX_TICK);
    if (last) break;
    t = s + 1;
    talk_frame();
  }
  return 0;
}

int ask(int n, const char *const *o) {
  int w = 40, sel = 0;
  for (int i = 0; i < n; i++) w = MAX(w, cv_width(o[i]) + 30);
  int h = n * 13 + 10, x = 236 - w, y = 110 - h;
  cv_window(x, y, w, h);
  for (AP(UI_ASK);;) {
    for (int i = 0; i < n; i++) {
      cv_fill(x + 4, y + 4 + i * 13, w - 8, 13, i == sel ? C_SEL : C_WIN);
      if (i == sel) cv_text(x + 8, y + 7 + i * 13, C_GOLD, "\x01");
      cv_text(x + 18, y + 7 + i * 13, C_TEXT, o[i]);
    }
    talk_frame();
    if (repeated & K_UP) {
      sel = (sel + n - 1) % n;
      sfx(SFX_CURSOR);
    }
    if (repeated & K_DOWN) {
      sel = (sel + 1) % n;
      sfx(SFX_CURSOR);
    }
    if (pressed & K_A) break;
    if (pressed & K_B && n == 2) {
      sel = 1;
      break;
    }
  }
  sfx(SFX_OK);
  cv_fill(x, y, w, h, 0);
  AP(UI_TALK);
  talk_frame();
  return sel + 1;
}

void toast(const char *t) {
  int w = cv_width(t) + 22;
  w = MIN(w, 236);
  int x = (240 - w) / 2;
  cv_window(x, 60, w, 22);
  cv_center(x, w, 66, C_TEXT, t);
  for (int i = 0; i < 70; i++) {
    if (i > 8 && pressed & (K_A | K_B | K_SEL)) break;
    idle_frame();
  }
  cv_fill(x, 60, w, 22, 0);
}

int pic_index(int id) { return pic_base[id] + (pic_vary[id] ? G.starter * 2 + G.look : 0); }

static void show_pic(int id) { // full-screen illustration; 255 = back to the map
  say_end();
  fade(16, 10);
  world_snap();
  if (id == 255) {
    pic_on = 0;
    world_reload();
    world_frame();
    fade_in();
    return;
  }
  DISPCNT = SCREEN_OFF;
  objs_begin();
  const Pic *p = pics + pic_index(id);
  dma_copy(HW_VRAM, ASSET(p->pix), 240 * 128 / 2 * 2);
  u16 *m = MAPBLOCK(29);
  for (int y = 0; y < 32; y++)
    for (int x = 0; x < 32; x++) m[y * 32 + x] = (u16)(x < 30 && y < 16 ? y * 30 + x : 479);
  // 8bpp picture 240x128 (480 tiles, 30 KB) above the text box
  pal_load(0, (const u16 *)ASSET(p->pal), 224);
  BGCNT(1) = 3 | 0 << 2 | 1 << 7 | 29 << 8;
  scroll[2] = scroll[3] = 0;
  BLDCNT = 0;
  cv_clear();
  cv_fill(0, 128, 240, 32, C_BLACK);
  objs_begin();
  vsync();
  DISPCNT = 0x1040 | 0x300;
  pic_on = 1;
  fade(0, 14);
}

int pic_active(void) { return pic_on; }

static void chapter_card(int n, int leaving) { // leaving: a warp comes next, so don't bring the old place back
  say_end();
  fade_out();
  DISPCNT = SCREEN_OFF;
  cv_clear();
  objs_begin();
  vsync();
  DISPCNT = 0x1040 | 0x100;
  cv_fill(0, 0, 240, 160, C_BLACK);
  cv_fill(40, 62, 160, 1, C_EDGE);
  cv_fill(40, 98, 160, 1, C_EDGE);
  char b[24];
  if (n <= 14)
    str_num(str_cpy(b, "Chapter "), n);
  else
    str_cpy(b, n > 15 ? "Mates' stories" : "");
  cv_center(0, 240, 46, C_CYAN, b);
  cv_center(0, 240, 75, C_TEXT, chapter_names[n]);
  sfx(SFX_CHAPTER);
  fade_in();
  for (int i = 0; i < 130 && !(i > 30 && pressed & K_A); i++) {
    objs_begin();
    vsync();
  }
  fade_out();
  pic_on = 0;
  G.reg |= 1;
  if (leaving) return;
  world_reload();
  world_frame();
  fade_in();
}

static u32 rd24(const u8 *p) { return p[0] | p[1] << 8 | (u32)p[2] << 16; }

static int rd16(const u8 *p) { return p[0] | p[1] << 8; }

static int test(int ty, int a, int r, int won) {
  switch (ty) {
  case 0: return FLAG(a);
  case 1: return G.step < a;
  case 2: return G.step >= a;
  case 3: return G.step == a;
  case 4: return r == a;
  case 5: return a < 3 ? G.starter == a : G.starter != a - 3;
  case 6: return won;
  case 7: return !FLAG(a);
  case 8: return (int)G.money >= a * 10;
  case 9: return G.look == a;
  case 10: return G.own[a] > 0;
  case 11: {
    for (int i = 0; i < G.nopal; i++)
      if (G.opal[i].kind == a) return 1;
    return 0;
  }
  case 12: return G.memory == a;
  case 13: return G.scrap >= a;
  case 14: return rnd_range(0, 99) < a;
  case 15: {
    int n = 0;
    for (int i = 0; i < N_PARTS; i++) n += G.own[i] > 0;
    return n >= a;
  }
  case 16: return G.wins >= a;
  case 17: return G.away;
  case 18: return ring_ribbons() >= a;
  case 19: return ring_total() >= a;
  }
  return 0;
}

static void partner_away(int out) { // the partner leaves (its frame and parts stay with you) or comes home as Captain
  G.away = (u8)out;
  if (out) {
    for (int i = 0; i < 3; i++)
      if (G.team[i].opal == 0) {
        G.team[i].opal = 255;
        for (int o = 1; o < G.nopal; o++) {
          int used = 0;
          for (int k = 0; k < 3; k++) used |= G.team[k].opal == o;
          if (!used) {
            G.team[i].opal = (u8)o;
            break;
          }
        }
      }
    if (G.team[0].opal == 255)
      for (int i = 1; i < 3; i++)
        if (G.team[i].opal != 255) {
          G.team[0].opal = G.team[i].opal;
          G.team[i].opal = 255;
          break;
        }
  } else {
    int lv = G.opal[0].lv, old = G.team[0].opal;
    for (int o = 1; o < G.nopal; o++) lv = MAX(lv, G.opal[o].lv);
    char nick[10];
    str_cpy(nick, G.opal[0].nick);
    if (lv > G.opal[0].lv) {
      opal_init(&G.opal[0], 0, lv);
      str_cpy(G.opal[0].nick, nick);
    }
    for (int i = 0; i < 3; i++)
      if (G.team[i].opal == 0) G.team[i].opal = 255;
    G.team[0].opal = 0;
    for (int i = 1; i < 3 && old != 255 && old; i++)
      if (G.team[i].opal == 255) {
        G.team[i].opal = (u8)old;
        break;
      }
  }
}

static u8 job_new; // somebody has just asked for a hand
u8 job_fresh;

static void job_begins(int f) { // ... unless it's only the next part of the same job
  int first = 0;
  if (FLAG(f)) return;
  for (int i = n_jobs; i--;) {
    if (jobs[i].to == f) return;
    if (jobs[i].from[0] == f && !jobs[i].from[1] && !FLAG(jobs[i].to)) first = i + 1;
  }
  if (first) job_new = job_fresh = (u8)first;
}

void script_run(u32 at) {
  const u8 *p = scripts + at;
  u32 stack[6];
  int sp = 0, r = 0, won = 0, outer = script_on;
  if (at == 0xFFFFFF) return;
  script_on = 1;
  for (;;) {
    u8 op = *p++;
#if defined(AUTOPILOT) && DESKTOP
    extern u32 stage_at;
    stage_at = (u32)(p - 1 - scripts);
#endif
    if (world_moving(3)) { // somebody's on the way in or out: who waits for whom?
      int w = 3;
      if (op == OP_SHOW || op == OP_HIDE || op == OP_WALK || op == OP_GO || op == OP_MUSIC || op == OP_STEP || op == OP_FLAG || op == OP_UNFLAG ||
          op == OP_JN || op == OP_JMP || op == OP_CALL || op == OP_END)
        w = 0;
      if (op == OP_WARP || op == OP_FADE || op == OP_PIC || op == OP_CHAPTER || op == OP_BATTLE) w = 1;
      if (op == OP_SFX) w = 2;
      if (w && world_moving(w)) say_end();
      while (w && world_moving(w)) world_frame();
    }
    switch (op) {
    case OP_END:
      if (sp) {
        p = scripts + stack[--sp];
        break;
      }
      goto done;
    case OP_SAY:
      say(p[0] | (p[1] >> 4) << 8, p[1] & 15, texts + rd24(p + 2));
      p += 5;
      if (*p != OP_SAY && *p != OP_ASK) {
        say_end();
        talk_frame();
      }
      break;
    case OP_ASK: {
      int n = *p++;
      const char *o[5];
      for (int i = 0; i < n; i++, p += 3) o[i] = texts + rd24(p);
      r = ask(n, o);
      if (*p != OP_SAY && *p != OP_JN) {
        say_end();
        talk_frame();
      }
    } break;
    case OP_JMP: p = scripts + rd24(p); break;
    case OP_JN:
      if (test(p[0], rd16(p + 1), r, won))
        p += 6;
      else
        p = scripts + rd24(p + 3);
      break;
    case OP_STEP:
      if (*p > G.step) {
        G.step = *p;
        world_refresh();
        G.reg |= 2;
      }
      p++;
      break;
    case OP_FLAG:
      job_begins(rd16(p));
      SETFLAG(rd16(p));
      p += 2;
      world_refresh();
      break;
    case OP_UNFLAG:
      CLRFLAG(rd16(p));
      p += 2;
      world_refresh();
      break;
    case OP_RING:
      say_end();
      if (p[0] == 0) ring_enter(p[1]);
      if (p[0] == 1) ring_rank(p[1]);
      if (p[0] == 2) ring_award();
      p += 2;
      break;
    case OP_GIVE:
      say_end();
      give(p[0], rd16(p + 1), p[3]);
      p += 4;
      break;
    case OP_BATTLE:
      say_end();
      world_snap();
      won = battle_start(rd16(p), p[2] & 1);
      p += 3;
      break;
    case OP_WARP:
      say_end();
      fade_out();
      pic_on = 0;
      world_load(p[0], p[1], p[2], p[3] & 3);
      p += 4;
      world_frame();
      if (!(p[-1] & 4)) fade_in(); // 4: the next scene is set in the dark
      break;
    case OP_HIDE:
      actor_hide(p[0], p[1], p[2]);
      p += 3;
      break;
    case OP_SHOW:
      actor_show(p[0], p[1], p[2], p[3], p[4]);
      p += 5;
      break;
    case OP_GO:
      actor_go(p[0], p[1], p[2]);
      p += 4;
      if (!p[-1]) {
        say_end();
        while (walking()) world_frame();
      }
      break;
    case OP_WALK: {
      int e = p[0], n = p[1], bg = p[2];
      p += 3;
      Actor *a = actor_as(e);
      while (n--) walk_queue(a, *p++);
      if (!bg) {
        say_end();
        while (walking()) world_frame();
      }
    } break;
    case OP_FACE: {
      Actor *a = actor_as(*p++);
      if (a) a->dir = *p;
      p++;
    } break;
    case OP_LOOK: {
      Actor *a = actor_as(p[0]), *b = actor_as(p[1]);
      p += 2;
      if (a && b) {
        int ex = b->cx - a->cx, ey = b->cy - a->cy;
        a->dir = ABS(ex) > ABS(ey) ? (ex > 0 ? D_RIGHT : D_LEFT) : (ey > 0 ? D_DOWN : D_UP);
      }
    } break;
    case OP_EMOTE: {
      Actor *a = actor_as(p[0]);
      if (a) {
        a->emote = p[1];
        a->emot = 40;
        if (p[1] != 7)
          sfx(SFX_EMOTE);
        else
          sfx(SFX_ALERT);
      }
      p += 2;
      for (int i = 0; i < 30; i++) world_frame();
    } break;
    case OP_HOP: {
      Actor *a = actor_as(*p++);
      static const s8 h[12] = {2, 4, 6, 7, 8, 8, 8, 7, 6, 4, 2, 0};
      sfx(SFX_HOP);
      for (int i = 0; i < 12; i++) {
        if (a) a->hop = h[i];
        world_frame();
      }
    } break;
    case OP_MUSIC: {
      int s = *p++;
      music_play(s == 254 ? map_now(G.map)->music : s);
    } break;
    case OP_SFX: sfx(*p++); break;
    case OP_SHAKE: {
      extern void world_shake(int);
      world_shake(*p);
      sfx(SFX_RUMBLE);
      for (int i = 0; i < *p; i++) world_frame();
      p++;
    } break;
    case OP_FADE:
      say_end();
      if (p[0] == 0)
        fade(0, p[1]);
      else {
        fade_white = p[0] == 2;
        fade(16, p[1]);
        world_snap();
      }
      p += 2;
      break;
    case OP_WAIT:
      say_end();
      for (int i = 0; i < *p; i++) idle_frame();
      p++;
      break;
    case OP_PIC: show_pic(*p++); break;
    case OP_SHOP:
      say_end();
      menu_shop(*p++);
      world_reload();
      world_frame();
      fade_in();
      break;
    case OP_REST:
      say_end();
      fade_out();
      sfx(SFX_HEAL);
      wait_frames(50);
      fade_in();
      break;
    case OP_WORKSHOP:
      say_end();
      menu_workshop();
      world_reload();
      world_frame();
      fade_in();
      break;
    case OP_PARTNER:
      say_end();
      pick_partner();
      world_reload();
      {
        if (follow_on && !act[1].on) {
          world_load(G.map, act[0].cx, act[0].cy, act[0].dir);
        }
      }
      world_frame();
      fade_in();
      break;
    case OP_CHAPTER: p++, chapter_card(p[-1], *p == OP_WARP); break;
    case OP_CALL:
      if (sp < 6) {
        stack[sp++] = (u32)(p + 3 - scripts);
        p = scripts + rd24(p);
      }
      break;
    case OP_PAN: {
      int dx = (s8)p[0] * 16, dy = (s8)p[1] * 16;
      say_end();
      world_pan(dx, dy, p[2]);
      p += 3;
    } break;
    case OP_MEMORY: G.memory = (u8)r; break;
    case OP_CREDITS:
      say_end();
      credits();
      world_reload();
      world_frame();
      break;
    case OP_SAVE:
      say_end();
      save_game(0);
      break;
    case OP_TRAVEL: {
      say_end();
      int t = travel_menu();
      world_reload();
      world_frame();
      fade_in();
      if (t >= 0) {
        const u8 *q = travel_pts + t * 4;
        fade_out();
        world_load(q[0], q[1], q[2], q[3]);
        world_frame();
        fade_in();
      }
    } break;
    case OP_FOLLOW:
      follow_on = *p++;
      if (!follow_on)
        act[1].on = 0;
      else if (!act[1].on)
        world_load(G.map, act[0].cx, act[0].cy, act[0].dir);
      break;
    case OP_PAY: {
      int n = rd16(p);
      p += 2;
      G.money = G.money > (u32)n ? G.money - (u32)n : 0;
    } break;
    case OP_NAME:
      say_end();
      {
        int me = !*p++;
        name_entry(me ? G.name : G.opal[0].nick, me ? "What's your name?" : "What's its name?", 8);
        if (pic_on) cv_clear();
        world_reload();
        world_frame();
        fade_in();
      }
      break;
    case OP_SETLOOK:
      G.look = (u8)(r == 2);
      player_sprite();
      break;
    case OP_AWAY: partner_away(*p++); break;
    case OP_TUNE: {
      int n = *p++;
      for (int k = 0; k < 4; k++) {
        int q = G.team[0].part[k];
        if (q != NOPART) G.tune[q] = (u8)MIN(9, G.tune[q] + n);
      }
      sfx(SFX_LEVEL);
      toast("Your Captain's parts got tuned up!");
    } break;
    case OP_WEATHER:
      say_end();
      vsync();
      world_weather(*p++);
      world_frame();
      break;
    case OP_TITLE:
      say_end();
      quit_game = 1;
      goto done;
    default: goto done;
    }
  }
done:
  say_end();
  if (pic_on && !outer) show_pic(255);
  script_on = (u8)outer;
  if (!outer) {
    world_refresh();
    guide_reset(); /* a door may have opened */
    if (job_new) {
      job_new = 0;
      script_on = 1;
      sfx(SFX_GET);
      toast("Odd job noted. Press SELECT.");
      script_on = 0;
      if (pressed & K_SEL) menu_quest();
    }
    extern int autosave_due(void);
    if (G.reg & 2) {
      G.reg &= (u8)~2;
      G.x = act[0].cx;
      G.y = act[0].cy;
      G.dir = act[0].dir;
      save_game(0);
    }
  }
}
