// Software mixer (8 voices, 18157 Hz mono, 304 samples a frame) + tick sequencer. Voices 0-5 music, 6-7 effects.
#include "sys.h"
#include "audio.h"
#include "data.h"
#define SPF 304

typedef struct {
  const s8 *d;
  u32 pos, inc, end, loop;
  s32 vol;
} Voice;

typedef struct {
  const u8 *p, *loop;
  s16 wait, gate;
  u8 ins, vol, pct, note, stage, on;
  s16 env;
  u16 age;
} Track;

static s8 buf[2][SPF] __attribute__((aligned(4)));
static s16 acc[SPF];
static Voice v[8];
static Track tr[6];
static u8 cur, song = 255, sfxn;
static u16 tacc;
static volatile u8 lock;
u8 opt_music = 3, opt_sfx = 3;

FAST static void mix_voice(Voice *c, s16 *o) {
  const s8 *d = c->d;
  u32 pos = c->pos, inc = c->inc, end = c->end;
  s32 vol = c->vol;
  int n = SPF;
  while (n--) {
    *o++ += (s16)(d[pos >> 12] * vol);
    pos += inc;
    if (pos >= end) {
      if (!c->loop) {
        c->d = 0;
        break;
      }
      pos -= c->loop;
    }
  }
  c->pos = pos;
}

FAST static void mix_out(s8 *o) {
  for (int i = 0; i < SPF; i++) {
    s32 a = acc[i] >> 7;
    o[i] = (s8)(a < -128 ? -128 : a > 127 ? 127 : a);
  }
}

static void start(Voice *c, const Sample *s, u32 inc, s32 vol) {
  c->d = (const s8 *)ASSET(s->off);
  c->pos = 0;
  c->end = s->len << 12;
  c->loop = s->loop << 12;
  c->inc = inc;
  c->vol = vol;
}

static u32 pitch(const Sample *s, int note, int cents) { // cents in 1/16 semitone
  int n = note * 16 + cents;
  n = CLAMP(n, 0, 127 * 16);
  u32 a = note_inc[n >> 4], b = note_inc[(n >> 4) + 1];
  a += (b - a) * (u32)(n & 15) >> 4;
  return (u32)(((unsigned long long)a * s->inc60) >> 16);
}

static void read_track(Track *t, Voice *c) {
  for (int guard = 0; guard < 64; guard++) {
    u8 k = *t->p++;
    if (k < 0x80) {
      u8 l = *t->p++;
      const Instr *in = &instrs[t->ins];
      const Sample *s = &samples[in->drum ? in->sample + k : in->sample];
      t->wait = l;
      t->gate = (s16)(in->drum ? l + 1 : MAX(1, l * t->pct / 100));
      t->note = k;
      t->age = 0;
      t->stage = 0;
      t->env = in->atk >= 255 ? 255 : 0;
      t->on = 1;
      start(c, s, in->drum ? s->inc60 : pitch(s, k, 0), 0);
      return;
    }
    if (k == 0x80) {
      t->wait = *t->p++;
      return;
    }
    if (k == 0x81)
      t->ins = *t->p++;
    else if (k == 0x82)
      t->vol = *t->p++;
    else if (k == 0x83)
      t->loop = t->p;
    else if (k == 0x85)
      t->pct = *t->p++;
    else {
      if (t->loop)
        t->p = t->loop;
      else {
        t->p = 0;
        return;
      }
    }
  }
}

static void sequence(void) {
  const Song *s = &songs[song];
  tacc += s->tempo;
  while (tacc >= 256) {
    tacc -= 256;
    for (int i = 0; i < s->n; i++) {
      Track *t = tr + i;
      if (!t->p) continue;
      if (t->gate > 0 && --t->gate == 0) t->stage = 3;
      if (--t->wait <= 0) read_track(t, v + i);
    }
  }
  for (int i = 0; i < 6; i++) {
    Track *t = tr + i;
    if (!t->on || !v[i].d) {
      v[i].vol = 0;
      continue;
    }
    const Instr *in = &instrs[t->ins];
    t->age++;
    if (t->stage == 0) {
      t->env += in->atk;
      if (t->env >= 255) {
        t->env = 255;
        t->stage = 1;
      }
    } else if (t->stage == 1) {
      t->env -= in->dec;
      if (t->env <= in->sus) {
        t->env = in->sus;
        t->stage = 2;
      }
    } else if (t->stage == 3) {
      t->env -= in->rel;
      if (t->env <= 0) {
        t->env = 0;
        t->on = 0;
        v[i].d = 0;
        continue;
      }
    }
    v[i].vol = t->env * t->vol * in->vol * opt_music >> 17;
    if (in->vib && t->age > in->vdelay && !in->drum) {
      int a = (t->age * in->vrate) & 63;
      a = a < 32 ? a - 16 : 48 - a;
      v[i].inc = pitch(&samples[in->sample], t->note, a * in->vib >> 5);
    }
  }
}

void audio_mix(void) {
  if (!lock && song != 255) sequence();
  mem_set(acc, 0, sizeof acc);
  for (int i = 0; i < 8; i++)
    if (v[i].d && v[i].vol > 0)
      mix_voice(v + i, acc);
    else if (v[i].d && i < 6) {
      v[i].pos += 0;
    }
  mix_out(buf[cur]);
#if !GBA
  extern void plat_audio(const s8 *, int);
  plat_audio(buf[cur], SPF);
#endif
}

void audio_swap(void) {
#if GBA
  if (cur == 1) {
    R16(0xC6) = 0;
    R16(0xC6) = 0;
    R32(0xBC) = (u32)buf[0];
    R32(0xC0) = 0x040000A0;
    R16(0xC4) = 4;
    R16(0xC6) = 0xB640;
  }
#endif
  cur ^= 1;
}

void audio_init(void) {
#if GBA
  R16(0x84) = 0x80;
  R16(0x82) = 0x0B04;
  R16(0x100) = (u16)(65536 - 924);
  R16(0x102) = 0x80;
#endif
  cur = 1;
}

int music_current(void) { return song; }

void music_play(int s) {
  if (s == song) return;
  lock = 1;
  for (int i = 0; i < 6; i++) {
    v[i].d = 0;
    tr[i] = (Track){0};
  }
  song = (u8)s;
  tacc = 0;
  if (s != 255)
    for (int i = 0; i < songs[s].n; i++) {
      tr[i].p = ASSET(songs[s].tr[i]);
      tr[i].vol = 100;
      tr[i].pct = 90;
      tr[i].wait = 1;
    }
  lock = 0;
}

void music_stop(void) { music_play(255); }

void sfx_pitch(int id, int pct) {
  const Sample *s = &samples[SFX_BASE + id];
  if (!opt_sfx) return;
  sfxn ^= 1;
  Voice *c = v + 6 + sfxn;
  c->d = 0;
  start(c, s, s->inc60 * (u32)pct / 100, 9 * opt_sfx);
}

void sfx(int id) { sfx_pitch(id, 100); }
