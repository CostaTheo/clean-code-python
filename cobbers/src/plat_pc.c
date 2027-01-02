// Desktop test harness: GAME_SHOTS="frame,frame,..." saves PPM files; GAME_KEYS="frame:keys,..." scripts input;
// GAME_WAV=path records sound. GAME_FLICKER=1 measures flashing (see tests/flicker.py). GAME_SAVE=path starts with that save file;
// GAME_SAVES=folder keeps the last save made on every step there.
#include "sys.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <setjmp.h>
#include <math.h>
#include "world.h"

static u32 fno;
extern int ppu_thin;
static FILE *wav;
static u32 wavn;
static u32 fb[240 * 160];
jmp_buf pc_exit;
u32 frame_limit = 0;

void shot(const char *path) {
  ppu_render(fb);
  FILE *f = fopen(path, "wb");
  if (!f) return;
  fprintf(f, "P6\n240 160\n255\n");
  for (int i = 0; i < 240 * 160; i++) {
    fputc(fb[i] & 255, f);
    fputc(fb[i] >> 8 & 255, f);
    fputc(fb[i] >> 16 & 255, f);
  }
  fclose(f);
}

void plat_audio(const s8 *b, int n) {
  if (!wav) return;
  for (int i = 0; i < n; i++) fputc((u8)(b[i] + 128), wav);
  wavn += (u32)n;
}

static void wav_close(void) {
  if (!wav) return;
  u32 h[11] = {0x46464952, 36 + wavn, 0x45564157, 0x20746D66, 16, 1 | 1 << 16, 18157, 18157, 1 | 8 << 16, 0x61746164, wavn};
  fseek(wav, 0, SEEK_SET);
  fwrite(h, 1, 44, wav);
  fclose(wav);
  wav = 0;
}

u16 plat_keys(void) {
  static const char *s;
  static int init;
  if (!init) {
    init = 1;
    s = getenv("GAME_KEYS");
  }
  static u16 cur;
  while (s && *s) {
    char *e;
    long f = strtol(s, &e, 10);
    if ((u32)f > fno) break;
    cur = (u16)strtol(e + 1, &e, 16);
    s = *e ? e + 1 : e;
  }
  return cur;
}

// Does too much of the screen flash more than three times in a second?  The W3C's limit is a quarter of a 10 degree view,
// with a 341x256 pixel rectangle as the rule of thumb for 10 degrees. On the web page, where the screen is never drawn at
// more than 4x, that's 85x64 pixels of this game, and a quarter of it is 21 cells of 8x8. (On a phone it's about 130.)
// A cell flashes when its brightness (0 to 1, relative luminance) goes up and down again by 0.1 or more, and the darker
// side is under 0.8. Red is counted the same way, with the older, stricter rule: the change is more than 20, and one end of
// it is saturated. Seven turns inside 60 frames are more than three flashes. Cells don't have to flash together to be
// counted, so this errs on the safe side.
typedef struct {
  float ext;
  s8 dir;
  u8 at, sat;
  u32 when[7];
} Flick;

static int turn(Flick *c, float v, int sat, float step, float dark) { // returns 1 while the cell has had too many turns
  int t = 0;
  if (!sat && !c->sat) c->ext = v, c->dir = 0; // no red at either end: nothing to count
  if (c->dir >= 0) {
    if (c->ext - v >= step && v < dark) c->dir = -1, t = 1;
    else if (v > c->ext) c->ext = v, c->sat = (u8)sat;
  }
  if (!t && c->dir <= 0) {
    if (v - c->ext >= step && c->ext < dark) c->dir = 1, t = 1;
    else if (v < c->ext) c->ext = v, c->sat = (u8)sat;
  }
  if (t) {
    c->ext = v;
    c->sat = (u8)sat;
    c->when[c->at] = fno;
    c->at = (u8)((c->at + 1) % 7);
  }
  return c->when[c->at] && fno - c->when[c->at] < 60;
}

enum { CW = 30, CH = 20, VW = 11, VH = 8, TOO_MANY = 22 };

static void flicker(void) {
  static Flick lum[CH][CW], red[CH][CW];
  static float lin[256];
  static int worst, worst_red;
  static u32 since;
  static u16 at[2];
  static char map[CH][CW + 1]; // the worst moment
  int y0 = (2 - R16(0x16)) & 3; // the lines that ppu_thin draws
  int moving = at[0] != R16(0x14) || at[1] != R16(0x16); // while the map slides by, nothing flashes: start afresh
  at[0] = R16(0x14);
  at[1] = R16(0x16);
  if (!lin[255])
    for (int i = 0; i < 256; i++) lin[i] = (float)(i < 11 ? i / 255.0 / 12.92 : pow((i / 255.0 + 0.055) / 1.055, 2.4));
  ppu_thin = 1;
  ppu_render(fb);
  ppu_thin = 0;
  int N[2][CH + 1][CW + 1] = {{{0}}}; // running counts of flashing cells
  for (int j = 0; j < CH; j++)
    for (int i = 0; i < CW; i++) {
      float r = 0, g = 0, b = 0;
      for (int y = y0; y < 8; y += 4)
        for (int x = 0; x < 8; x++) {
          u32 c = fb[(j * 8 + y) * 240 + i * 8 + x];
          r += lin[c & 255];
          g += lin[c >> 8 & 255];
          b += lin[c >> 16 & 255];
        }
      float l = (0.2126f * r + 0.7152f * g + 0.0722f * b) / 16, q = r > g + b ? (r - g - b) / 16 * 320 : 0;
      int sat = r >= 0.8f * (r + g + b) && r > 0;
      if (moving) {
        lum[j][i].ext = l;
        red[j][i].ext = q;
        lum[j][i].dir = red[j][i].dir = 0;
        red[j][i].sat = (u8)sat;
      }
      int f[2] = {turn(&lum[j][i], l, 1, 0.1f, 0.8f), turn(&red[j][i], q, sat, 20, 1e9f)};
      for (int k = 0; k < 2; k++) N[k][j + 1][i + 1] = f[k] + N[k][j][i + 1] + N[k][j + 1][i] - N[k][j][i];
    }
  int n[2] = {0, 0};
  for (int k = 0; k < 2; k++)
    for (int j = 0; j + VH <= CH; j++)
      for (int i = 0; i + VW <= CW; i++)
        n[k] = MAX(n[k], N[k][j + VH][i + VW] - N[k][j][i + VW] - N[k][j + VH][i] + N[k][j][i]);
  int m = MAX(n[0], n[1]);
  if (m > worst) {
    worst = m, since = fno, worst_red = n[1] > n[0];
    for (int j = 0; j < CH; j++)
      for (int i = 0; i < CW; i++) map[j][i] = ".#"[N[worst_red][j + 1][i + 1] - N[worst_red][j][i + 1] - N[worst_red][j + 1][i] + N[worst_red][j][i]];
  }
  if (worst && (!m || fno - since > 300)) { // one line for each bad spell: how many cells, when and where
    if (worst >= TOO_MANY) printf("FLICKER %d %u %s %d %d\n", worst, (unsigned)since, worst_red ? "red" : "light", G.map, G.step);
    for (int j = 0; worst >= TOO_MANY && strstr(getenv("GAME_FLICKER"), "map") && j < CH; j++) printf("  %s\n", map[j]);
    worst = 0;
  }
}

void plat_present(void) {
  const char *s = getenv("GAME_SHOTS");
  static long from = -1, to = 0; // GAME_FLICKER=first-last: measures flashing in these frames (and -map adds a picture of where)
  fno++;
  if (from < 0) from = 0, sscanf(getenv("GAME_FLICKER") ? getenv("GAME_FLICKER") : "", "%ld-%ld", &from, &to);
  if (fno >= (u32)from && fno < (u32)to) flicker();
  if (s) {
    char b[256];
    while (*s) {
      char *e;
      long f = strtol(s, &e, 10);
      if ((u32)f == fno) {
        snprintf(b, sizeof b, "%s/shot_%06ld.ppm", getenv("GAME_OUT") ? getenv("GAME_OUT") : ".", f);
        shot(b);
      }
      s = *e ? e + 1 : e;
    }
  }
  if (frame_limit && fno >= frame_limit) longjmp(pc_exit, 1);
}

static int ap_code;

void ap_stop(int code) {
  ap_code = code;
  longjmp(pc_exit, 2);
}

int game_main(void);
#undef main
#ifndef NO_PC_MAIN
void plat_saved(void) {
  const char *d = getenv("GAME_SAVES");
  char f[300];
  if (!d) return;
  snprintf(f, sizeof f, "%s/%03d.sav", d, G.step);
  FILE *h = fopen(f, "wb");
  if (h) fwrite(hw_sram, 1, 32768, h), fclose(h);
}

int main(int c, char **v) {
  if (c > 1) frame_limit = (u32)atol(v[1]);
  const char *w = getenv("GAME_WAV");
  if (w) {
    wav = fopen(w, "wb");
    for (int i = 0; i < 44; i++) fputc(0, wav);
  }
  if (getenv("GAME_SAVE")) {
    FILE *f = fopen(getenv("GAME_SAVE"), "rb");
    if (!f || !fread(hw_sram, 1, 32768, f)) return 4;
    fclose(f);
  }
  if (setjmp(pc_exit) == 0)
    game_main();
  else if (frame_limit && fno >= frame_limit)
    ap_code = 3;
  wav_close();
  printf("%u frames\n", (unsigned)fno);
  return ap_code;
}
#endif
