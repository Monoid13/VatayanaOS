/* The map for programs: they all start at USER_BASE in their own private memory. */
ENTRY(_start)

SECTIONS
{
    . = 0x40000000;
    .text   : { *(.text.start) *(.text*) }
    .rodata : { *(.rodata*) }
    .data   : { *(.data*) }
    .bss    : { *(COMMON) *(.bss*) }

    /DISCARD/ : { *(.note*) *(.comment) *(.eh_frame*) }
}
