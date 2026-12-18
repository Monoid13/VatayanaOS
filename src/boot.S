/* The very first code that runs once the computer hands over control. */

/* A "name tag" that tells the boot loader (here QEMU) this is a kernel. */
.set MAGIC,    0x1BADB002
.set FLAGS,    0x3
.set CHECKSUM, -(MAGIC + FLAGS)

.section .multiboot, "a"
.align 4
.long MAGIC
.long FLAGS
.long CHECKSUM

/* A small scratch area (the "stack") that C code needs to run. */
.section .bss
.align 16
stack_bottom:
.skip 16384
stack_top:

.section .text
.global _start
.type _start, @function
_start:
    mov $stack_top, %esp   /* point at our scratch area */
    push %ebx              /* where the starter left info about the computer */
    push %eax              /* the starter's "it's really me" number */
    call kernel_main       /* jump into the C code */

    cli                    /* nothing left to do: stop the processor */
1:  hlt
    jmp 1b

.section .note.GNU-stack, "", @progbits
