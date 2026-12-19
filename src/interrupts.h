/* Interrupts: how hardware taps the processor on the shoulder ("a key was pressed!"). */
#ifndef INTERRUPTS_H
#define INTERRUPTS_H

#include <stdint.h>

/* What the processor was doing when it was interrupted, saved so it can carry on afterwards. */
struct registers {
    uint32_t gs, fs, es, ds;
    uint32_t edi, esi, ebp, esp, ebx, edx, ecx, eax;
    uint32_t number, error_code;
    uint32_t eip, cs, eflags;
    uint32_t user_esp, user_ss; /* only saved when a program (not the OS) was interrupted */
};

/* Interrupted code was a program, not the OS, if its code row is level 3. */
#define FROM_PROGRAM(regs) (((regs)->cs & 3) == 3)

#define SYSCALL_INTERRUPT 128 /* the one door programs may knock on: "int $0x80" */

typedef void (*irq_handler)(struct registers *regs);

void interrupts_init(void);                       /* set up the "who to call" table and the messenger chip */
void irq_set_handler(int irq, irq_handler handler);

static inline void interrupts_on(void)  { __asm__ volatile ("sti"); }
static inline void interrupts_off(void) { __asm__ volatile ("cli"); }

/* "Don't interrupt me" zones: used when two tasks might touch the same thing at once. */
static inline uint32_t irq_save(void)
{
    uint32_t flags;
    __asm__ volatile ("pushf; pop %0; cli" : "=r"(flags) : : "memory");
    return flags;
}

static inline void irq_restore(uint32_t flags)
{
    if (flags & 0x200) /* interrupts were on before, so switch them back on */
        __asm__ volatile ("sti" : : : "memory");
}

#endif
