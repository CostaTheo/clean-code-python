// Desktop test harness: GAME_SHOTS="frame,frame,..." saves PPM files; GAME_KEYS="frame:keys,..." scripts input;
// GAME_WAV=path records sound.
#include "sys.h"
#include <stdio.h>
#include <stdlib.h>
#include <setjmp.h>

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
