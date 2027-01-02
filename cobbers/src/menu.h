#pragma once
#include "data.h"
int menu_main(void);
void menu_quest(void);
void menu_shop(int id);
void menu_workshop(void);
int title_screen(void);
void name_entry(char *out, const char *title, int max);
void credits(void);
void give(int kind, int id, int n);
void save_game(int slot);
int load_game(int slot);
int pick_partner(void);
void new_game(void);
void guide_reset(void), guide_news(void);
int travel_menu(void);

enum { GV_PART, GV_MONEY, GV_SCRAP, GV_OPAL, GV_KEY, GV_EXP };

int stat_hp(int part, int lvl);
int stat_pow(int part, int lvl);
void draw_cobber(int x, int y, const u8 *parts4, int gem, int slot);
