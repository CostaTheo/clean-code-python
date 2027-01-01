#pragma once
#include "data.h"

typedef struct {
  s16 x, y;
  u8 cx, cy, dir, spr, ent, on, move, t, dur, from_x, from_y, step, timer, emote, emot, pal, solid, hid, big;
  u8 q[24];
  u8 qn, qi;
  s8 hop;
  u8 forced;
} Actor;

enum { D_DOWN, D_UP, D_RIGHT, D_LEFT };

#define NACT 26
extern Actor act[NACT];
extern int cam_x, cam_y;
extern u8 script_on;
extern const Map *M;
const Map *map_now(int map);
void world_load(int map, int x, int y, int dir);
void world_reload(void);
void world_frame(void);
void world_loop(void);
Actor *actor_of(int ent);
void walk_queue(Actor *a, u8 mv);
int walking(void);
void world_refresh(void);
void world_pan(int dx, int dy, int fr);
int cond_ok(int c);
int guide(int *tx, int *ty, int *kind);
extern u8 guide_via, guide_job;
int job_open(int i);
const Ent *guide_ent(void);
int solid_at(int x, int y);
void player_sprite(void);
void script_run(u32 at);
int say(int who, int ex, const char *t);
int ask(int n, const char *const *o);
void say_end(void);
void toast(const char *t);
extern u8 follow_on, quit_game;
void world_weather(int w);
void actor_hide(int ent);
void actor_show(int ent);
FAST void nav_flood(void);
extern u8 navmap[4096];
extern u16 nav_from[4096];
