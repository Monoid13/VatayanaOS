/*
 * The first stop for every interrupt. Each one saves the processor's work,
 * calls interrupt_dispatch() in C, then puts everything back and carries on.
 * If C hands back a different task's saved work, we carry on with that task
 * instead: that's how the OS switches between tasks.
 * 0-31 are the processor's own alarms (like "divide by zero").
 * 32-47 are hardware: 32 = clock, 33 = keyboard, 36 = serial port.
 * 48 is our own: a task saying "I'm done for now, let someone else go".
 * 128 is the door programs use to ask the OS for help (a "system call").
 */

.section .text

.irp n, 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,128
.global interrupt_stub_\n
interrupt_stub_\n:
    .if (\n == 8) || (\n == 10) || (\n == 11) || (\n == 12) || (\n == 13) || (\n == 14) || (\n == 17) || (\n == 21) || (\n == 29) || (\n == 30)
    /* the processor already pushed an error code for this one */
    .else
    push $0
    .endif
    push $\n
    jmp interrupt_common
.endr

interrupt_common:
    pusha
    push %ds
    push %es
    push %fs
    push %gs
    mov $0x10, %ax
    mov %ax, %ds
    mov %ax, %es
    mov %ax, %fs
    mov %ax, %gs
    cld
    push %esp              /* pass a pointer to the saved work to C */
    call interrupt_dispatch
    mov %eax, %esp         /* C hands back the saved work to resume: maybe another task's */
    pop %gs
    pop %fs
    pop %es
    pop %ds
    popa
    add $8, %esp           /* drop the number and error code */
    iret

.section .rodata
.global interrupt_stub_table
interrupt_stub_table:
.irp n, 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48
    .long interrupt_stub_\n
.endr

.section .note.GNU-stack, "", @progbits
