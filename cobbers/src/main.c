#include "world.h"
#include "gfx.h"
#include "audio.h"
#include "menu.h"
#include "battle.h"
#if defined(DEBUG_START) && DESKTOP
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int debug_start(void) { // GAME_START="map,x,y,step[,level[,starter]]": drops a tester straight into any scene, level 0 with
                               // empty pockets and no partner yet. GAME_FLAGS="n,n" sets story flags (desktop builds only)
  const char *e = getenv("GAME_START");
  int m, x, y, st, lv = 20, who = 0;
  if (!e || sscanf(e, "%d,%d,%d,%d,%d,%d", &m, &x, &y, &st, &lv, &who) < 4) return 0;
  new_game();
  G.step = (u8)st;
  if (lv) {
    G.starter = (u8)who;
    G.nopal = 4;
    for (int i = 0; i < 4; i++) {
      opal_init(&G.opal[i], i, lv);
      if (i < 3) G.team[i].opal = (u8)i;
    }
    str_cpy(G.opal[0].nick, models[who].name);
    for (int i = 0; i < N_PARTS; i++) G.own[i] = (u8)(i % 3 == 0 ? 0 : 2);
    for (int i = 0; i < 3; i++)
      for (int k = 0; k < 4; k++) {
        int p = (i ? 3 + i * 7 : who) * 4 + k;
        G.team[i].part[k] = (u8)p;
        G.own[p] = 1;
        G.tune[p] = (u8)(i + k);
      }
    G.money = 2500;
    G.scrap = 60;
  }
  for (const char *f = getenv("GAME_FLAGS"); f && *f; f += strcspn(f, ","), f += *f == ',') SETFLAG(atoi(f));
  e = getenv("GAME_RIB"); // how many ribbons have been won at each show: "3,0,2"
  for (int i = 0; e && *e; e += strcspn(e, ","), e += *e == ',') G.rib[i++] = (u8)atoi(e);
  world_load(m, x, y, 0);
  world_frame();
  fade_in();
  world_loop();
  return 1;
}
#endif
int main(void) {
  sys_init();
  gfx_init();
  DISPCNT = SCREEN_OFF;
  vsync();
#ifdef AUTOPILOT
  extern void autopilot_begin(void);
  autopilot_begin();
#endif
#if defined(DEBUG_START) && DESKTOP
  debug_start();
#endif
  for (;;) {
    int r = title_screen();
    if (r == 1) {
      world_load(START_MAP, START_X, START_Y, 0);
      DISPCNT = SCREEN_OFF;
      objs_begin();
      vsync();
      script_run(SCR_INTRO);
    } else {
      world_load(G.map, G.x, G.y, G.dir);
      world_frame();
      fade_in();
    }
    G.reg = 0;
    world_loop();
  }
  return 0;
}
