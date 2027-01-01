// Hardware layer. On GBA the macros hit real registers; elsewhere they hit arrays that a small software PPU reads.
#pragma once
#include <stdint.h>
#include <stddef.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
#ifdef __arm__
#define GBA 1
#define DESKTOP 0
#define HW_IO ((volatile u8 *)0x04000000)
#define HW_PAL ((u16 *)0x05000000)
#define HW_VRAM ((u8 *)0x06000000)
#define HW_OAM ((u16 *)0x07000000)
#define HW_SRAM ((volatile u8 *)0x0E000000)
#define FAST __attribute__((section(".iwram.text"), long_call, target("arm"), noinline, optimize("O3")))
#define EWRAM __attribute__((section(".ewram_bss")))
#else
#define GBA 0
#ifdef __wasm__
#define DESKTOP 0 // web build: no files, no environment
#else
#define DESKTOP 1
#endif
extern u8 hw_io[0x400], hw_vram[0x18000], hw_sram[0x10000];
extern u16 hw_pal[512], hw_oam[512];
#define HW_IO ((volatile u8 *)hw_io)
#define HW_PAL hw_pal
#define HW_VRAM hw_vram
#define HW_OAM hw_oam
#define HW_SRAM ((volatile u8 *)hw_sram)
#define FAST
#define EWRAM
#endif
#define R16(o) (*(volatile u16 *)(HW_IO + (o)))
#define R32(o) (*(volatile u32 *)(HW_IO + (o)))
#define DISPCNT R16(0x00)
#define BGCNT(n) R16(0x08 + 2 * (n))
#define BLDCNT R16(0x50)
#define BLDALPHA R16(0x52)
#define BLDY R16(0x54)
#define KEYINPUT R16(0x130)

enum {
  K_A = 1,
  K_B = 2,
  K_SEL = 4,
  K_START = 8,
  K_RIGHT = 16,
  K_LEFT = 32,
  K_UP = 64,
  K_DOWN = 128,
  K_R = 256,
  K_L = 512,
  K_DIR = 0xF0
};
