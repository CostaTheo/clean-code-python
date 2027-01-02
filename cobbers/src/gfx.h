// Full-screen 30x20 tile "canvas" on BG0: pixel-addressable UI over everything else.
#pragma once
#include "sys.h"

enum {
  C_CLEAR,
  C_TEXT,
  C_SHADE,
  C_WIN,
  C_WIN2,
  C_EDGE,
  C_EDGE2,
  C_SEL,
  C_GOLD,
  C_RED,
  C_GREEN,
  C_GREY,
  C_CYAN,
  C_ORANGE,
  C_PALE,
  C_BLACK
};

#define CV_TILES (HW_VRAM + 0x8000)
#define MAPBLOCK(n) ((u16 *)(HW_VRAM + 0x800 * (n)))
void gfx_init(void); // canvas on, clears it
void cv_clear(void);
void cv_fill(int x, int y, int w, int h, int c);
int cv_text(int x, int y, int c, const char *s); // returns end x; handles \n and colour codes
int cv_textn(int x, int y, int c, const char *s, int n);
int cv_num(int x, int y, int c, int v);
int cv_width(const char *s);
#if defined(AUTOPILOT) && DESKTOP
void cv_check(const char *s, int w); // the self-player reports text that doesn't fit in w pixels
#else
#define cv_check(s, w) ((void)0)
#endif
void cv_center(int x, int w, int y, int c, const char *s);
void cv_right(int x, int y, int c, const char *s);
void cv_window(int x, int y, int w, int h);
void cv_panel(int x, int y, int w, int h, int fill, int edge);
void cv_bar(int x, int y, int w, int h, int v, int max, int c);
void cv_gauge(int x, int y, int c, int k, int v, int max); // one character, filled from the bottom up like a glass
int cv_wrap(int x, int y, int w, int c, const char *s, int lines);
#define COL(n) ((char)(0x10 + (n))) // inline colour code

enum { CH_NAME = 0x1C, CH_PARTNER = 0x1D, CH_PAGE = 0x1E };
