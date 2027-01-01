@ Cartridge header + startup. The logo area is left blank on purpose (see README: gbafix fills it for original hardware).
    .section .crt0, "ax"
    .global _start
    .arm
_start:
    b reset
    .space 156, 0
    .space 16, 0                 @ title and code: tools/fixrom.py writes them, from game.txt
    .ascii "00"
    .byte 0x96, 0, 0
    .space 7, 0
    .byte 0, 0, 0, 0
    .word 0
reset:
    mov r0, #0x12
    msr cpsr_c, r0
    ldr sp, =0x03007FA0
    mov r0, #0x1F
    msr cpsr_c, r0
    ldr sp, =0x03007F00
    mov r1, #0x05000000          @ colour 0 black and every layer off: no white blink at power-on
    mov r0, #0
    strh r0, [r1]
    mov r1, #0x04000000
    strh r0, [r1]
    ldr r1, =0x04000204          @ WAITCNT: fast ROM + prefetch
    ldr r0, =0x4317
    strh r0, [r1]
    ldr r0, =__iwram_lma
    ldr r1, =__iwram_start
    ldr r2, =__iwram_end
1:  cmp r1, r2
    ldrlo r3, [r0], #4
    strlo r3, [r1], #4
    blo 1b
    ldr r1, =__bss_start
    ldr r2, =__bss_end
    mov r3, #0
2:  cmp r1, r2
    strlo r3, [r1], #4
    blo 2b
    ldr r1, =__ewram_start
    ldr r2, =__ewram_end
3:  cmp r1, r2
    strlo r3, [r1], #4
    blo 3b
    ldr r0, =irq_main
    ldr r1, =0x03007FFC
    str r0, [r1]
    ldr r0, =main
    mov lr, pc
    bx r0
4:  b 4b
    .pool
    .section .iwram.text, "ax"
    .global irq_main
    .arm
irq_main:
    mov r3, #0x04000000
    add r3, r3, #0x200
    ldr r2, [r3]
    and r1, r2, r2, lsr #16
    strh r1, [r3, #2]
    ldr r3, =0x03007FF8
    ldrh r2, [r3]
    orr r2, r2, r1
    strh r2, [r3]
    tst r1, #1
    bxeq lr
    mrs r2, spsr
    stmfd sp!, {r2, lr}
    msr cpsr_c, #0x1F
    stmfd sp!, {r4, lr}
    ldr r0, =vblank_isr
    mov lr, pc
    bx r0
    ldmfd sp!, {r4, lr}
    msr cpsr_c, #0x92
    ldmfd sp!, {r2, lr}
    msr spsr_cxsf, r2
    bx lr
    .pool
    .section .rodata
    .global assets
    .balign 4
assets:
    .incbin "assets.bin"
    .balign 4
