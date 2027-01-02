#include "gfx.h"
#include "data.h"
static u32 spread[256];

static u32 *row(int x, int y) { return (u32 *)(CV_TILES + ((y >> 3) * 30 + (x >> 3)) * 32 + (y & 7) * 4); }

void gfx_init(void) {
  tint = 0;
  for (int i = 0; i < 256; i++) {
    u32 v = 0;
    for (int b = 0; b < 8; b++)
      if (i >> b & 1) v |= 15u << b * 4;
    spread[i] = v;
  }
  cv_clear();
  u16 *m = MAPBLOCK(28);
  for (int y = 0; y < 32; y++)
    for (int x = 0; x < 32; x++) m[y * 32 + x] = (u16)((x < 30 && y < 20 ? y * 30 + x : 0) | 15 << 12);
  static const u16 ui[16] = {0,      0x7FDE, 0x1884, 0x28A4, 0x3506, 0x5EC9, 0x41E6, 0x4D86,
                             0x1F1E, 0x2D5D, 0x238D, 0x4E10, 0x7BAB, 0x1A3E, 0x6F37, 0x0842};
  pal_load(240, ui, 16);
  BGCNT(0) = 0 | 2 << 2 | 28 << 8;
  scroll[0] = scroll[1] = 0;
}

void cv_clear(void) { dma_fill(CV_TILES, 0, 600 * 32); }

FAST void cv_fill(int x, int y, int w, int h, int c) {
  if (x < 0) {
    w += x;
    x = 0;
  }
  if (y < 0) {
    h += y;
    y = 0;
  }
  if (x + w > 240) w = 240 - x;
  if (y + h > 160) h = 160 - y;
  if (w <= 0 || h <= 0) return;
  u32 col = c * 0x11111111u;
  int x2 = x + w;
  for (int j = y; j < y + h; j++)
    for (int i = x & ~7; i < x2; i += 8) {
      u32 m = 0xFFFFFFFF;
      if (i < x) m &= 0xFFFFFFFFu << (x - i) * 4;
      if (i + 8 > x2) m &= 0xFFFFFFFFu >> (i + 8 - x2) * 4;
      u32 *p = (u32 *)(CV_TILES + ((j >> 3) * 30 + (i >> 3)) * 32 + (j & 7) * 4);
      *p = m == 0xFFFFFFFF ? col : (*p & ~m) | (col & m);
    }
}

FAST static void glyph(int x, int y, int c, const u8 *g, int ofs) {
  u32 col = c * 0x11111111u;
  x += ofs;
  y += ofs;
  int s = (x & 7) * 4;
  for (int j = 0; j < 9; j++, y++) {
    u32 b = spread[g[j]];
    if (!b || y < 0 || y >= 160) continue;
    u32 *p = (u32 *)(CV_TILES + ((y >> 3) * 30 + (x >> 3)) * 32 + (y & 7) * 4), a = b << s;
    *p = (*p & ~a) | (col & a);
    if (s && x < 232) {
      a = b >> (32 - s);
      if (a) {
        p += 8;
        *p = (*p & ~a) | (col & a);
      }
    }
  }
}

#if defined(AUTOPILOT) && DESKTOP
#include <stdio.h>
void cv_check(const char *s, int w) {
  static u32 seen[64];
  static int n;
  u32 h = 5381;
  if (cv_width(s) <= w) return;
  for (const char *p = s; *p; p++) h = h * 33 + (u8)*p;
  for (int i = 0; i < 64; i++)
    if (seen[i] == h) return;
  seen[n++ & 63] = h;
  printf("TOO WIDE by %d: %s\n", cv_width(s) - w, s);
}
#endif

int cv_textn(int x, int y, int c, const char *s, int n) {
  int x0 = x;
  char ch;
  while (n-- > 0 && (ch = *s++)) {
    u8 k = (u8)ch;
    if (k == '\n') {
      x = x0;
      y += 12;
      continue;
    }
    if (k == CH_NAME || k == CH_PARTNER) {
      x = cv_textn(x, y, c, k == CH_NAME ? G.name : partner_name(), 99);
      continue;
    }
    if (k >= 0x10 && k < 0x20) {
      c = k - 0x10;
      continue;
    }
    if (k > 127) k = '?';
    int w = font_w[k];
    if (!w) continue;
    if (x >= 0 && x + w <= 240 && y >= 0 && y < 152) {
      if (c != C_SHADE && c != C_CLEAR) glyph(x, y, C_SHADE, font_r[k], 1);
      glyph(x, y, c, font_r[k], 0);
    }
    x += w + 1;
  }
  return x;
}

int cv_text(int x, int y, int c, const char *s) {
  cv_check(s, x < 0 ? -1 : 240 - x);
  return cv_textn(x, y, c, s, 9999);
}

int cv_num(int x, int y, int c, int v) {
  char b[12];
  str_num(b, v);
  return cv_text(x, y, c, b);
}

int cv_width(const char *s) {
  int w = 0, best = 0;
  for (; *s; s++) {
    u8 k = (u8)*s;
    if (k == '\n') {
      best = MAX(best, w);
      w = 0;
    } else if (k == CH_NAME)
      w += cv_width(G.name);
    else if (k == CH_PARTNER)
      w += cv_width(partner_name());
    else if (k < 128 && !(k >= 0x10 && k < 0x20) && font_w[k])
      w += font_w[k] + 1;
  }
  return MAX(best, w);
}

void cv_center(int x, int w, int y, int c, const char *s) { cv_text(x + (w - cv_width(s)) / 2, y, c, s); }

void cv_right(int x, int y, int c, const char *s) { cv_text(x - cv_width(s), y, c, s); }

void cv_panel(int x, int y, int w, int h, int f, int e) {
  cv_fill(x + 1, y, w - 2, h, e);
  cv_fill(x, y + 1, w, h - 2, e);
  cv_fill(x + 1, y + 1, w - 2, h - 2, f);
}

void cv_window(int x, int y, int w, int h) {
  cv_fill(x + 2, y, w - 4, h, C_BLACK);
  cv_fill(x, y + 2, w, h - 4, C_BLACK);
  cv_fill(x + 1, y + 1, w - 2, h - 2, C_BLACK);
  cv_fill(x + 2, y + 1, w - 4, h - 2, C_EDGE);
  cv_fill(x + 1, y + 2, w - 2, h - 4, C_EDGE);
  cv_fill(x + 2, y + 2, w - 4, h - 4, C_EDGE2);
  cv_fill(x + 3, y + 3, w - 6, h - 6, C_WIN);
}

void cv_bar(int x, int y, int w, int h, int v, int mx, int c) {
  cv_fill(x, y, w, h, C_BLACK);
  int f = mx > 0 ? (v * (w - 2) + mx - 1) / mx : 0;
  f = CLAMP(f, 0, w - 2);
  cv_fill(x + 1, y + 1, w - 2, h - 2, C_WIN2);
  if (f) cv_fill(x + 1, y + 1, f, h - 2, c);
}

void cv_gauge(int x, int y, int c, int k, int v, int mx) {
  const u8 *r = font_r[k];
  u8 g[9];
  int h = 9;
  while (h && !r[h - 1]) h--;
  int lit = v <= 0 ? 0 : v >= mx ? h : 1 + v * (h - 1) / mx;
  for (int i = 0; i < 9; i++) g[i] = i >= h - lit && i < h ? r[i] : 0;
  glyph(x, y, C_EDGE2, r, 0);
  glyph(x, y, c, g, 0);
}

int cv_wrap(int x, int y, int w, int c, const char *s, int lines) { // greedy word wrap for descriptions. Gives where the next line would go
  while (*s && lines--) {
    int n = 0, last = 0, pw = 0;
    while (s[n] && s[n] != '\n') {
      u8 k = (u8)s[n];
      pw += k < 128 ? font_w[k] + 1 : 0;
      if (pw > w) break;
      n++;
      if (s[n] == ' ' || !s[n] || s[n] == '\n') last = n;
    }
    if (!last) last = n ? n : 1;
    cv_textn(x, y, c, s, last);
    s += last;
    while (*s == ' ' || *s == '\n') s++;
    y += 11;
  }
  return y;
}
