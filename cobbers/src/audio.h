#pragma once
#include "gba.h"
void audio_init(void); void audio_swap(void); void audio_mix(void);
void music_play(int song); void music_stop(void); void sfx(int id); void sfx_pitch(int id, int pct); int music_current(void);
extern u8 opt_music, opt_sfx;   // 0..4 volumes
