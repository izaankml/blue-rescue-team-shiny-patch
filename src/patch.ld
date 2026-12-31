/* The patch is loaded at startup into memory taken from the start of the game's free memory.
   Its large buffers live in the original game's roster block, which the game no longer uses
   once the roster has moved into the patch's memory. That block lies in the main program's
   zeroed memory (0x020EBCC0 to 0x02141960), so it starts empty at every boot. */
MEMORY
{
    PATCH (rwx) : ORIGIN = 0x021C3000, LENGTH = 112K
    OLD_ROSTER (rw) : ORIGIN = 0x02135560, LENGTH = 0x6990
}

patch_reserve_end = ORIGIN(PATCH) + LENGTH(PATCH);

SECTIONS
{
    .text : { *(.text*) *(.rodata*) *(.data*) . = ALIGN(4); } > PATCH
    .bss : { patch_bss_start = .; *(.bss*) *(COMMON) . = ALIGN(4); patch_bss_end = .; } > PATCH
    .old_roster (NOLOAD) : { *(.old_roster*) } > OLD_ROSTER
    /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) }
}
