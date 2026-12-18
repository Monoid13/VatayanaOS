/* Tells the linker how to lay the OS out in memory. */
ENTRY(_start)

SECTIONS
{
    . = 1M;   /* load the OS at the 1 MB mark, the usual spot */

    .text   BLOCK(4K) : ALIGN(4K) { *(.multiboot) *(.text*) }
    .rodata BLOCK(4K) : ALIGN(4K) { *(.rodata*) }
    .data   BLOCK(4K) : ALIGN(4K) { *(.data*) }
    .bss    BLOCK(4K) : ALIGN(4K) { *(COMMON) *(.bss*) }

    kernel_end = .;   /* everything after this is free memory */

    /DISCARD/ : { *(.note*) *(.comment) *(.eh_frame*) }
}
