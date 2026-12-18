@ Prepares the ARM9 for a restart. Does not return.

    .syntax unified
    .arm
    .text

    .equ CACHE_LINE_SIZE, 32
    .equ CACHE_WAY_SIZE, 1024
    .equ CACHE_WAY_STEP, 0x40000000
    .equ PROTECTION_AND_CACHES, 0x1005
    .equ STACK_SIZE, 512

    .global RestartGame
    .type RestartGame, %function
RestartGame:
    mrs     r0, CPSR
    orr     r0, r0, #0xC0
    msr     CPSR_c, r0

    @ Write the data cache back to memory before turning it off.
    mov     r1, #0
write_back_way:
    mov     r0, #0
write_back_line:
    orr     r2, r1, r0
    mcr     p15, 0, r2, c7, c14, 2
    add     r0, r0, #CACHE_LINE_SIZE
    cmp     r0, #CACHE_WAY_SIZE
    bne     write_back_line
    adds    r1, r1, #CACHE_WAY_STEP
    bne     write_back_way
    mcr     p15, 0, r1, c7, c10, 4

    mrc     p15, 0, r0, c1, c0, 0
    ldr     r2, =PROTECTION_AND_CACHES
    bic     r0, r0, r2
    mcr     p15, 0, r0, c1, c0, 0
    mcr     p15, 0, r1, c7, c5, 0
    mcr     p15, 0, r1, c7, c6, 0

    ldr     sp, =restart_stack_top
    b       ReloadGame
    .pool

    .bss
    .balign 8
    .space  STACK_SIZE
restart_stack_top:
