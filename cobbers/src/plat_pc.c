// PC + web back end: hardware arrays and a small software picture unit covering exactly what the game uses
// (mode 0, 256x256 maps, 1D sprites, alpha blending). No GBA files are needed to run this.
#include "sys.h"
#include <string.h>
u8 hw_io[0x400] __attribute__((aligned(16))), hw_vram[0x18000] __attribute__((aligned(16))), hw_sram[0x10000];
u16 hw_pal[512] __attribute__((aligned(16))), hw_oam[512] __attribute__((aligned(16)));
#define SCREEN_BACKDROP 5

typedef struct {
  u16 col;
  u8 prio, layer, semi;
} Px; // layer 0-3 background, 4 sprite, 5 backdrop

static void line_bg(int n, int y, Px *top, Px *bot) {
  u16 c = BGCNT(n);
  int prio = c & 3, b8 = c >> 7 & 1, sx = R16(0x10 + n * 4) & 255, sy = (R16(0x12 + n * 4) + y) & 255;
  const u8 *tiles = hw_vram + (c >> 2 & 3) * 0x4000;
  const u16 *map = (const u16 *)(hw_vram + (c >> 8 & 31) * 0x800) + (sy >> 3) * 32;
  for (int x = 0; x < 240; x++) {
    int px = (x + sx) & 255;
    u16 e = map[px >> 3];
    int tx = px & 7, ty = sy & 7;
    if (e & 0x400) tx = 7 - tx;
    if (e & 0x800) ty = 7 - ty;
    int ci;
    u32 at = (e & 1023) * (b8 ? 64u : 32u) + (u32)(b8 ? ty * 8 + tx : ty * 4 + tx / 2) + (u32)(tiles - hw_vram);
    if (at >= 0x10000) continue;
    ci = hw_vram[at];
    if (!b8) {
      ci = tx & 1 ? ci >> 4 : ci & 15;
      if (ci) ci |= e >> 12 << 4;
    }
    if (!ci) continue;
    Px p = {hw_pal[ci], (u8)prio, (u8)n, 0};
    if (prio < top[x].prio || (prio == top[x].prio && n < top[x].layer)) {
      bot[x] = top[x];
      top[x] = p;
    } else if (prio < bot[x].prio || (prio == bot[x].prio && n < bot[x].layer))
      bot[x] = p;
  }
}

static const u8 SW[3][4] = {{8, 16, 32, 64}, {16, 32, 32, 64}, {8, 8, 16, 32}},
                SH[3][4] = {{8, 16, 32, 64}, {8, 8, 16, 32}, {16, 32, 32, 64}};

static void line_obj(int y, Px *o) {
  for (int i = 0; i < 240; i++) o[i].prio = 255;
  for (int i = 0; i < 128; i++) {
    const u16 *a = hw_oam + i * 4;
    if ((a[0] >> 8 & 3) == 2) continue;
    int sh = a[0] >> 14, sz = a[1] >> 14;
    if (sh == 3) continue;
    int w = SW[sh][sz], h = SH[sh][sz], oy = a[0] & 255, ox = a[1] & 511;
    if (oy >= 160) oy -= 256;
    if (ox >= 256) ox -= 512;
    int ry = y - oy;
    if (ry < 0 || ry >= h) continue;
    if (a[1] & 0x2000) ry = h - 1 - ry;
    int b8 = a[0] >> 13 & 1, pr = a[2] >> 10 & 3, t0 = a[2] & 1023;
    for (int x = 0; x < w; x++) {
      int X = ox + x;
      if (X < 0 || X >= 240 || o[X].prio <= pr) continue;
      int rx = a[1] & 0x1000 ? w - 1 - x : x;
      int cell = (ry >> 3) * (w >> 3) + (rx >> 3);
      u32 at =
          0x10000 +
          (((u32)t0 * 32 + (u32)cell * (b8 ? 64u : 32u) + (u32)(b8 ? (ry & 7) * 8 + (rx & 7) : (ry & 7) * 4 + (rx & 7) / 2)) &
           0x7FFF);
      int ci = hw_vram[at];
      if (!b8) {
        ci = rx & 1 ? ci >> 4 : ci & 15;
        if (ci) ci |= a[2] >> 12 << 4;
      }
      if (!ci) continue;
      o[X] = (Px){hw_pal[256 + ci], (u8)pr, 4, (u8)((a[0] >> 10 & 3) == 1)};
    }
  }
}

void ppu_render(u32 *out) { // 240x160, 0xAABBGGRR
  u16 dc = DISPCNT, bc = BLDCNT;
  int ea = BLDALPHA & 31, eb = BLDALPHA >> 8 & 31;
  if (ea > 16) ea = 16;
  if (eb > 16) eb = 16;
  for (int y = 0; y < 160; y++) {
    Px top[240], bot[240], ob[240];
    for (int x = 0; x < 240; x++) top[x] = bot[x] = (Px){hw_pal[0], 4, SCREEN_BACKDROP, 0};
    if (dc & 0x80) {
      for (int x = 0; x < 240; x++) *out++ = 0xFFFFFFFF;
      continue;
    }
    for (int n = 0; n < 4; n++)
      if (dc >> (8 + n) & 1) line_bg(n, y, top, bot);
    if (dc & 0x1000) {
      line_obj(y, ob);
      for (int x = 0; x < 240; x++)
        if (ob[x].prio != 255) {
          if (ob[x].prio <= top[x].prio) {
            bot[x] = top[x];
            top[x] = ob[x];
          } else if (ob[x].prio <= bot[x].prio)
            bot[x] = ob[x];
        }
    }
    for (int x = 0; x < 240; x++) {
      int c = top[x].col, r = c & 31, g = c >> 5 & 31, b = c >> 10 & 31;
      int first = top[x].semi || ((bc >> top[x].layer & 1) && (bc >> 6 & 3) == 1);
      if (first && bc >> (8 + bot[x].layer) & 1) {
        int d = bot[x].col;
        r = (r * ea + (d & 31) * eb) >> 4;
        g = (g * ea + (d >> 5 & 31) * eb) >> 4;
        b = (b * ea + (d >> 10 & 31) * eb) >> 4;
        if (r > 31) r = 31;
        if (g > 31) g = 31;
        if (b > 31) b = 31;
      }
      *out++ = 0xFF000000u | (u32)(b << 3 | b >> 2) << 16 | (u32)(g << 3 | g >> 2) << 8 | (u32)(r << 3 | r >> 2);
    }
  }
}
#ifndef __wasm__
#include <stdio.h>
#include <stdlib.h>
#include <setjmp.h>
// Test harness: GAME_SHOTS="frame,frame,..." saves PPM files; GAME_KEYS="frame:keys,..." scripts input; GAME_WAV=path records
// sound.
static u32 fno;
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

void plat_present(void) {
  const char *s = getenv("GAME_SHOTS");
  fno++;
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
int main(int c, char **v) {
  if (c > 1) frame_limit = (u32)atol(v[1]);
  const char *w = getenv("GAME_WAV");
  if (w) {
    wav = fopen(w, "wb");
    for (int i = 0; i < 44; i++) fputc(0, wav);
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
#endif
