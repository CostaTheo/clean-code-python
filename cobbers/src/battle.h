#pragma once
#include "data.h"
int battle_start(int team, int may_flee);           // 1 won, 0 lost/fled. Loads and restores the overworld.
int battle_sim(int a, int b, u32 seed, int *turns); // headless, for balance tests
void compose_robot(u8 *dst, const u8 *part, const u8 *broken, int gem, int pose, int bright);
void robot_to_vram(const u8 *buf, int tile);
void opal_gain(Opal *o, int xp, int *ups);
int opal_need(int lv);
int part_ok(int p);
void opal_init(Opal *o, int kind, int lv);
