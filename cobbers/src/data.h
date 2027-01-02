// Shared data model. Tables marked (gen) are written by tools/build.py
#pragma once
#include "gba.h"
#include "gen/ids.h"

typedef struct {
  u32 off, len, loop, inc60;
} Sample;

typedef struct {
  u8 sample, drum, vol, atk, dec, sus, rel, vib, vrate, vdelay;
} Instr;

typedef struct {
  u16 tempo;
  u8 n;
  u32 tr[6];
} Song;

extern const Sample samples[];
extern const Instr instrs[];
extern const Song songs[];
extern const u32 note_inc[129];
extern const u8 font_w[128], font_r[128][9];

// ---- world ----
typedef struct {
  u8 lo, hi;
  u16 on, off;
} Cond; // story step range + flags (0 = ignore)

enum { E_NPC, E_SIGN, E_TRIG, E_ITEM, E_WARP, E_STRAY, E_BLOCK, E_LINK }; // LINK = someone whose script takes you elsewhere

typedef struct {
  u8 type, x, y, w, h, spr, dir, move;
  u16 cond;
  u32 script;
  u16 a;
  u8 b, c, d, e;
} Ent; // warp: a=map b,c=pos d=dir e=kind

typedef struct {
  const char *name;
  u8 w, h, npal, music, bg, weather, flags, ne;
  u16 ntiles;
  u32 tiles, pal, ground, over, attr, anim;
  u16 enter;
  const Ent *ents;
} Map;

typedef struct {
  u32 off;
  u16 pal;
  u8 w, h;
} Sprite; // 9 frames: down x3, up x3, right x3

typedef struct {
  const char *name;
  u32 face[5];
  u32 pal;
  u8 pitch;
} Person;

typedef struct {
  u8 map, step, use;
} MapAlt;

extern const MapAlt map_alts[];
extern const int n_map_alts; // from that story step on, draw this map instead: same people, new landscape
extern const Map maps[];
extern const Cond conds[];
extern const Sprite sprites[];
extern const Person cast[];
extern const u16 sprite_pals[][16];
extern const u8 scripts[];
extern const char texts[];
extern const u32 enter_scripts[];

typedef struct {
  const char *text;
  u8 chapter, map, x, y;
  u16 src;
  u8 nsrc, light, map2, x2, y2, nsrc2;
  u16 src2;
} Step;

typedef struct { // one of several things to do in a step: the arrow goes here until its flag is set
  u16 flag, src;
  u8 step, map, x, y, nsrc;
} Sub;

extern const Sub subs[];
extern const int n_subs;
extern const Step steps[];
extern const char *const chapter_names[]; // src = list of arrivals that can reach the goal; map2... = where to point while
                                          // there's no known way to the goal

typedef struct {
  u16 cond, first;
  u8 n, map, x, y;
} Way;

extern const Way ways[];
extern const u16 way_first[], way_links[], step_src[]; // route graph over every exit

// ---- Cobbers ----
typedef struct {
  u8 w, h;
  s8 x, y;
  u32 off;
} Img;

typedef struct {
  const char *name, *animal, *blurb;
  Img head, arm[2][2], legs[2];
  u32 icon;
  u16 walk;
} Model;

typedef struct {
  const char *name;
  u8 hp, act, pow, acc, wind, rec, uses, tier;
  u16 price;
} Part; // id = model*4 + slot; legs: act=type pow=speed acc=evade wind=guard

typedef struct {
  const char *name, *desc;
  u8 kind, skill, target, fx;
} Action;

typedef struct {
  const char *name, *desc;
  u8 kind, cost, pow;
} Flash;

typedef struct {
  const char *name, *desc;
  u8 gem, grow[4], flash[3], temper;
} OpalKind;

typedef struct {
  u8 opal, lv, part[4];
} Foe;

typedef struct {
  const char *name;
  u8 cast, bg, music, n, ai, tune, might;
  s8 you; // optional fights keep up with you: never weaker than your level plus this (-99 = as written)
  u16 money;
  Foe f[3];
  const char *lose, *hail;
} Team;

typedef struct {
  const char *name, *hail, *lose;
  u8 cast;
} RingWho;

typedef struct { // one town's show: three rounds against regulars, with Cobbers drawn from its own pool at your level
  const char *name;
  u8 bg, music, n, nwho, pool[12];
  u16 prize, who; // the last of its people is the champion
} Ring;

extern const Ring rings[];
extern const RingWho ring_who[];
extern const int n_rings;
#define TEAM_RING 0xFFFF // battle_start: whoever's next in the ring

extern const Model models[];
extern const Part parts[];
extern const Action actions[];
extern const Flash flashes[];
extern const OpalKind opal_kinds[];
extern const Team teams[];
extern const Img torsos[];
extern const char *const leg_names[];
extern const char *const leg_desc[];
extern const s8 terrain_fit[8][8];
extern const char *const terrain_names[];

typedef struct {
  const char *name;
  u8 n, chapter, item[16];
} Shop;

extern const Shop shops[];
extern const int n_shops;

typedef struct {
  u32 pix, map, pal;
} Back;

extern const Back backs[];
extern const u8 back_terrain[];

typedef struct {
  u32 pix, pal;
} Pic;

extern const Pic pics[];

typedef struct {
  u16 from[5], to, sub, step; // open once all of 'from' are set, until 'to' is; nothing to be done before 'step'.
                              // sub = where the guide arrow leads (255 = nowhere in particular), and the places after it
  u8 places, slow;            // slow: takes the whole game, so the self-player leaves it alone
  const char *name, *text;
} Job;

extern const Job jobs[];
extern const int n_jobs; // side quests, on the go between two flags
extern const u16 master_pal[256];
extern const char *const key_names[];
extern const char *const key_desc[];
// ---- save state ----
#define NOPART 255

typedef struct {
  u8 kind, lv;
  u16 exp;
  u8 skill[4];
  char nick[10];
} Opal;

typedef struct {
  u8 opal, part[4];
} Cobber;

typedef struct {
  u32 magic;
  u16 ver, size;
  char name[10];
  u8 look, starter, step, map, x, y, dir, nopal;
  u32 time, money;
  u16 scrap, wins;
  u8 flags[96];
  Opal opal[12];
  Cobber team[3];
  u8 own[256], tune[256];
  u8 o_speed, o_text, o_flash, o_guide, o_run, o_music, o_sfx, o_auto;
  u8 home_map, home_x, home_y, reg;
  u8 memory, ngplus, away, track; // track = the odd job the arrow follows (1...), 0 = the story
  u8 rib[8]; // ribbons won in each ring of the Show Circuit (0-3)
  u16 tips;  // which of the fight's tips have been given
  u8 pad[2];
  u32 sum;
} Save;

extern Save G;
#define FLAG(n) (G.flags[(n) >> 3] >> ((n) & 7) & 1)
#define SETFLAG(n) (G.flags[(n) >> 3] |= (u8)(1 << ((n) & 7)))
#define CLRFLAG(n) (G.flags[(n) >> 3] &= (u8) ~(1 << ((n) & 7)))
const char *partner_name(void);
