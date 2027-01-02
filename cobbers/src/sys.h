#pragma once
#include "gba.h"
extern u16 keys, pressed, repeated;
extern u32 frames; // input + time
void sys_init(void);
// while loading: no layers, so only colour 0 shows, which the fades keep black (forced blank, 0x80, would blink white)
#define SCREEN_OFF 0
void vsync(void);
void wait_frames(int n);
u32 rnd(void);
int rnd_range(int a, int b);
void rnd_seed(u32 s);
void dma_copy(void *dst, const void *src, u32 bytes); // 32-bit copies, safe for VRAM
void dma_fill(void *dst, u32 v, u32 bytes);
void queue_copy(void *dst, const void *src, u32 bytes); // done at next vblank
extern u16 scroll[8];                                   // BG0..3 x,y shadow
extern u16 pal_src[512];
extern u8 tint;
extern int fade_level, fade_white; // 0..16
void pal_load(int at, const u16 *src, int n);
void pal_dirty(void);
void fade(int to, int frames_);
void fade_in(void);
void fade_out(void);
void objs_begin(void);
int obj_add(int x, int y, int shape, int size, int tile, int pal, int prio, int flip, int bpp8);
extern int obj_blend; // next sprites become semi-transparent
void sram_write(int at, const void *src, int n);
void sram_read(int at, void *dst, int n);
void plat_saved(void); // (the desktop version can keep a file of every save: GAME_SAVES)
void *mem_set(void *d, int v, u32 n);
void *mem_cpy(void *d, const void *s, u32 n);
int str_len(const char *s);
char *str_cpy(char *d, const char *s);
char *str_num(char *d, int v);
#ifdef __wasm__
extern u8 assets[]; // filled in by the web page
#else
extern const u8 assets[];
#endif
#define ASSET(off) (assets + (off))
#define CLAMP(v, a, b) ((v) < (a) ? (a) : (v) > (b) ? (b) : (v))
#define ABS(v) ((v) < 0 ? -(v) : (v))
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define COUNT(a) ((int)(sizeof(a) / sizeof(*(a))))
// platform hooks (PC / web builds)
void plat_present(void);
void ppu_render(u32 *out);
u16 plat_keys(void);

// self-playing test build: screens announce what they are so the bot can press sensible buttons
enum { UI_WORLD, UI_TALK, UI_ASK, UI_BATTLE, UI_MENU, UI_NAME, UI_PICK, UI_TITLE, UI_LOST };
#ifdef AUTOPILOT
extern u8 ap_ui;
extern int ap_read, ap_orders, ap_human, ap_speed, ap_hands; // letters on the page now waiting to be read, battle orders given,
                                                             // human pace, battle speed, who gives the orders
u16 autopilot(void);
#define AP(n) (ap_ui = (n))
#define AP_BACK(n, menu) (ap_ui == (menu) ? 0 : (ap_ui = (n))) // a menu on top keeps its name
#else
#define AP(n) ((void)0)
#define AP_BACK(n, menu) ((void)0)
#endif
