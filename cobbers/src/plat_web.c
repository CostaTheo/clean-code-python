// Web back end: the same game compiled to WebAssembly (see tools/web.py and web/page.html).
// The page calls game_main once; whenever the game waits for the next picture, Asyncify parks it inside web_yield
// and hands control back to the browser.
#include "sys.h"
#include "gen/ids.h"

#define IMPORT(name) __attribute__((import_module("env"), import_name(name)))
#define EXPORT(name) __attribute__((export_name(name)))

IMPORT("yield") void web_yield(void);
IMPORT("audio") void web_audio(const s8 *samples, int n);

u8 assets[ASSET_BYTES + 16] __attribute__((aligned(16))); // filled in by the page before the game starts
static u32 screen[240 * 160];
static u8 parked[32768] __attribute__((aligned(16))); // where Asyncify keeps the game's stack while it is parked
static u16 held;

void plat_present(void) { web_yield(); }

u16 plat_keys(void) { return held; }

void plat_audio(const s8 *b, int n) { web_audio(b, n); }

EXPORT("set_keys") void set_keys(int k) { held = (u16)k; }

EXPORT("draw") u32 *draw(void) {
  ppu_render(screen);
  return screen;
}

EXPORT("assets_at") u8 *assets_at(void) { return assets; }

EXPORT("save_at") u8 *save_at(void) { return hw_sram; }

EXPORT("parked_at") u8 *parked_at(void) { return parked; }

EXPORT("parked_size") int parked_size(void) { return sizeof parked; }

// the compiler may ask for these by name
void *memset(void *d, int v, size_t n) { return mem_set(d, v, (u32)n); }

void *memcpy(void *d, const void *s, size_t n) { return mem_cpy(d, s, (u32)n); }

#ifdef AUTOPILOT
extern volatile u32 ap_report[16];

EXPORT("report_at") volatile u32 *report_at(void) { return ap_report; } // for tests/webplay.js
#endif
