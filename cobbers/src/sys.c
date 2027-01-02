#include "sys.h"
#include "audio.h"
#ifdef AUTOPILOT
u8 ap_ui;
#endif
u16 keys, pressed, repeated;
u32 frames;
static u8 rep;
static volatile u8 ready;
u16 scroll[8];
EWRAM u16 pal_src[512];
EWRAM static u16 pal_out[512];
int fade_level, fade_white;
u8 tint;
static u8 pdirty;
static u16 oam[512];
static int nobj;
int obj_blend;

typedef struct {
  void *d;
  const void *s;
  u32 n;
} Copy;

static Copy q[40];
static int nq;
static u32 seed = 0x1234567;

void rnd_seed(u32 s) { seed = s ? s : 1; }

u32 rnd(void) {
  seed ^= seed << 13;
  seed ^= seed >> 17;
  seed ^= seed << 5;
  return seed;
}

int rnd_range(int a, int b) { return b <= a ? a : a + (int)((rnd() >> 4) % (u32)(b - a + 1)); }

void *mem_set(void *d, int v, u32 n) {
  u8 *p = d;
  while (n--) *p++ = (u8)v;
  return d;
}

void *mem_cpy(void *d, const void *s, u32 n) {
  u8 *p = d;
  const u8 *q_ = s;
  while (n--) *p++ = *q_++;
  return d;
}
#if GBA
void *memset(void *d, int v, size_t n) { return mem_set(d, v, n); }

void *memcpy(void *d, const void *s, size_t n) { return mem_cpy(d, s, n); }
#endif
int str_len(const char *s) {
  int n = 0;
  while (s[n]) n++;
  return n;
}

char *str_cpy(char *d, const char *s) {
  while (*s) *d++ = *s++;
  *d = 0;
  return d;
}

char *str_num(char *d, int v) {
  char t[12];
  int n = 0;
  if (v < 0) {
    *d++ = '-';
    v = -v;
  }
  do t[n++] = (char)('0' + v % 10);
  while (v /= 10);
  while (n) *d++ = t[--n];
  *d = 0;
  return d;
}

void dma_copy(void *dst, const void *src, u32 bytes) {
#if GBA
  if (!bytes) return;
  R32(0xD4) = (u32)src;
  R32(0xD8) = (u32)dst;
  R32(0xDC) = ((bytes + 3) / 4) | 0x84000000;
#else
  u32 *d = dst;
  const u32 *s = src;
  for (u32 i = 0; i < (bytes + 3) / 4; i++) d[i] = s[i];
#endif
}

void dma_fill(void *dst, u32 v, u32 bytes) {
#if GBA
  static volatile u32 f;
  f = v;
  if (!bytes) return;
  R32(0xD4) = (u32)&f;
  R32(0xD8) = (u32)dst;
  R32(0xDC) = ((bytes + 3) / 4) | 0x85000000;
#else
  u32 *d = dst;
  for (u32 i = 0; i < (bytes + 3) / 4; i++) d[i] = v;
#endif
}

void queue_copy(void *d, const void *s, u32 n) {
  if (nq < COUNT(q))
    q[nq++] = (Copy){d, s, n};
  else
    dma_copy(d, s, n);
}

void pal_load(int at, const u16 *src, int n) {
  for (int i = 0; i < n; i++) pal_src[at + i] = src[i];
  pdirty = 1;
}

void pal_dirty(void) { pdirty = 1; }

FAST static void pal_calc(void) {
  int k = fade_level, w = fade_white ? 31 : 0;
  static const u8 tm[3][4] = {{32, 32, 32, 0}, {13, 17, 25, 2}, {33, 25, 19, 1}};
  const u8 *t = tm[tint]; // day, night, dusk
  for (int i = 0; i < 512; i++) {
    int c = pal_src[i], r = c & 31, g = c >> 5 & 31, b = c >> 10 & 31;
    if (tint && (i < 240 || (i >= 256 && i < 464))) {
      r = r * t[0] >> 5;
      g = g * t[1] >> 5;
      b = (b * t[2] >> 5) + t[3];
      if (r > 31) r = 31;
      if (b > 31) b = 31;
    }
    if (k) {
      r += (w - r) * k >> 4;
      g += (w - g) * k >> 4;
      b += (w - b) * k >> 4;
    }
    pal_out[i] = (u16)(r | g << 5 | b << 10);
  }
}

static void commit(void) {
  dma_copy(HW_OAM, oam, sizeof oam);
  if (pdirty) {
    dma_copy(HW_PAL, pal_out, sizeof pal_out);
    pdirty = 0;
  }
  for (int i = 0; i < 8; i++) R16(0x10 + i * 2) = scroll[i];
  for (int i = 0; i < nq; i++) dma_copy(q[i].d, q[i].s, q[i].n);
  nq = 0;
}

void vblank_isr(void) {
  audio_swap();
  if (ready) {
    commit();
    ready = 0;
  }
  audio_mix();
}

static void read_keys(void) {
#ifdef AUTOPILOT
  u16 k = autopilot();
#elif GBA
  u16 k = ~KEYINPUT & 0x3FF;
#else
  u16 k = plat_keys();
#endif
  pressed = k & ~keys;
  repeated = pressed;
  if (k && k == keys) {
    if (++rep >= 18) {
      rep = 14;
      repeated = k;
    }
  } else
    rep = 0;
  keys = k;
}

void vsync(void) {
  for (int i = nobj; i < 128; i++) oam[i * 4] = 0x200;
  if (pdirty) pal_calc();
  ready = 1;
#if GBA
  while (ready) __asm__ volatile("swi 2" ::: "r0", "r1", "r2", "r3", "memory");
#else
  vblank_isr();
  plat_present();
#endif
  frames++;
  read_keys();
  rnd();
}

void wait_frames(int n) {
  while (n-- > 0) vsync();
}

void fade(int to, int n) {
  int a = fade_level;
  for (int i = 1; i <= n; i++) {
    fade_level = a + (to - a) * i / n;
    pdirty = 1;
    vsync();
  }
  fade_level = to;
  pdirty = 1;
}

void fade_in(void) { fade(0, 12); }

void fade_out(void) {
  fade_white = 0;
  fade(16, 12);
}

void objs_begin(void) {
  nobj = 0;
  obj_blend = 0;
}

int obj_add(int x, int y, int shape, int size, int tile, int pal, int prio, int flip, int b8) {
  if (nobj >= 128 || x <= -128 || x >= 240 || y <= -128 || y >= 160) return -1;
  u16 *o = oam + nobj * 4;
  o[0] = (u16)((y & 255) | (obj_blend ? 0x400 : 0) | (b8 ? 0x2000 : 0) | shape << 14);
  o[1] = (u16)((x & 511) | (flip & 1 ? 0x1000 : 0) | (flip & 2 ? 0x2000 : 0) | size << 14);
  o[2] = (u16)(tile | prio << 10 | pal << 12);
  return nobj++;
}

void sram_write(int at, const void *src, int n) {
  const u8 *s = src;
  for (int i = 0; i < n; i++) HW_SRAM[at + i] = s[i];
#if DESKTOP
  plat_saved();
#endif
}

void sram_read(int at, void *dst, int n) {
  u8 *d = dst;
  for (int i = 0; i < n; i++) d[i] = HW_SRAM[at + i];
}

const char save_tag[] __attribute__((used, aligned(4))) = "SRAM_V113"; // lets emulators detect the save type

void sys_init(void) {
  fade_level = 16;
  DISPCNT = SCREEN_OFF;
  dma_fill(HW_PAL, 0, 1024);
  pdirty = 1;
#if GBA
  R16(0x04) = 8;
  R16(0x200) = 1;
  R16(0x208) = 1;
#endif
  audio_init();
}
