OUTPUT_FORMAT("elf32-littlearm")
OUTPUT_ARCH(arm)
ENTRY(_start)
MEMORY { rom (rx) : ORIGIN = 0x08000000, LENGTH = 32M
         iwram (rwx) : ORIGIN = 0x03000000, LENGTH = 29K
         ewram (rwx) : ORIGIN = 0x02000000, LENGTH = 256K }
SECTIONS {
  .text : { KEEP(*(.crt0)) *(.text .text.* .glue_7 .glue_7t .vfp11_veneer .v4_bx) . = ALIGN(4); } >rom
  .rodata : { *(.rodata .rodata.*) . = ALIGN(4); } >rom
  .ARM.exidx : { *(.ARM.exidx*) } >rom
  __iwram_lma = LOADADDR(.iwram);
  .iwram : ALIGN(4) { __iwram_start = .; *(.iwram.text .iwram.text.*) . = ALIGN(4); *(.data .data.*) . = ALIGN(4); __iwram_end = .; } >iwram AT>rom
  .bss (NOLOAD) : ALIGN(4) { __bss_start = .; *(.bss .bss.* COMMON) . = ALIGN(4); __bss_end = .; } >iwram
  .ewram_bss (NOLOAD) : ALIGN(4) { __ewram_start = .; *(.ewram_bss .ewram_bss.*) . = ALIGN(4); __ewram_end = .; } >ewram
  /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) }
}
