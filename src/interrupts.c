#include "interrupts.h"
#include "ports.h"
#include "console.h"
#include "screen.h"
#include "tasks.h"
#include "syscalls.h"

/* --- The "who to call" table (Interrupt Descriptor Table) ---------- */

struct idt_entry {
    uint16_t offset_low;
    uint16_t selector;
    uint8_t  zero;
    uint8_t  flags;
    uint16_t offset_high;
} __attribute__((packed));

struct idt_pointer {
    uint16_t size;
    uint32_t address;
} __attribute__((packed));

static struct idt_entry idt[256];
static struct idt_pointer idt_ptr;
static irq_handler irq_handlers[16];

extern const uint32_t interrupt_stub_table[49];
extern void interrupt_stub_128(void);

static void set_gate(int i, uint32_t handler)
{
    idt[i].offset_low  = handler & 0xFFFF;
    idt[i].offset_high = (handler >> 16) & 0xFFFF;
    idt[i].selector    = 0x08; /* our code row in the memory rules table */
    idt[i].zero        = 0;
    idt[i].flags       = 0x8E; /* "present, kernel only, interrupt" */
}

/* --- The messenger chip (PIC) --------------------------------------- */

#define PIC1_CMD  0x20
#define PIC1_DATA 0x21
#define PIC2_CMD  0xA0
#define PIC2_DATA 0xA1

/* Out of the box, hardware messages clash with the processor's own alarms (0-31).
   We move them to 32-47. */
static void pic_remap(void)
{
    outb(PIC1_CMD, 0x11);  io_wait();  /* start setup */
    outb(PIC2_CMD, 0x11);  io_wait();
    outb(PIC1_DATA, 32);   io_wait();  /* first chip: messages 32-39 */
    outb(PIC2_DATA, 40);   io_wait();  /* second chip: messages 40-47 */
    outb(PIC1_DATA, 4);    io_wait();  /* the chips are wired together on line 2 */
    outb(PIC2_DATA, 2);    io_wait();
    outb(PIC1_DATA, 0x01); io_wait();  /* normal mode */
    outb(PIC2_DATA, 0x01); io_wait();
    outb(PIC1_DATA, 0xFF);             /* mute every line until a handler is set */
    outb(PIC2_DATA, 0xFF);
}

static void pic_unmute(int irq)
{
    if (irq >= 8) {
        outb(PIC2_DATA, inb(PIC2_DATA) & ~(1 << (irq - 8)));
        irq = 2; /* the second chip talks through line 2 of the first */
    }
    outb(PIC1_DATA, inb(PIC1_DATA) & ~(1 << irq));
}

void irq_set_handler(int irq, irq_handler handler)
{
    irq_handlers[irq] = handler;
    pic_unmute(irq);
}

void interrupts_init(void)
{
    pic_remap();
    for (int i = 0; i < 49; i++)
        set_gate(i, interrupt_stub_table[i]);
    set_gate(SYSCALL_INTERRUPT, (uint32_t)interrupt_stub_128);
    idt[SYSCALL_INTERRUPT].flags = 0xEE; /* like the others, but programs may use this one */
    idt_ptr.size = sizeof(idt) - 1;
    idt_ptr.address = (uint32_t)&idt;
    __asm__ volatile ("lidt %0" : : "m"(idt_ptr));
}

/* --- When something goes wrong -------------------------------------- */

static const char *const alarm_names[32] = {
    "Divide by zero", "Debug", "Non-maskable interrupt", "Breakpoint",
    "Overflow", "Out of bounds", "Invalid instruction", "No maths chip",
    "Double fault", "Coprocessor overrun", "Bad task state", "Missing segment",
    "Stack fault", "General protection fault", "Page fault", "Reserved",
    "Maths error", "Alignment check", "Machine check", "SIMD maths error",
    "Virtualisation error", "Control protection", "Reserved", "Reserved",
    "Reserved", "Reserved", "Reserved", "Reserved",
    "Hypervisor injection", "VMM communication", "Security error", "Reserved",
};

/*
 * A program broke a rule. This is the safety wall doing its job: only that
 * program is stopped, and the OS and every other task carry on.
 */
static uint32_t program_fault(struct registers *regs, const char *problem)
{
    uint32_t address;
    __asm__ volatile ("mov %%cr2, %0" : "=r"(address)); /* where a memory problem happened */

    console_set_colour(COLOUR_ERROR);
    kprintf("\n[safety wall] ");
    console_set_colour(COLOUR_NORMAL);
    kprintf("Program '%s' was stopped.\n", task_current_name());
    if (regs->number == 14)
        kprintf("It tried to use memory that isn't its own (address 0x%x).\n", address);
    else if (regs->number == 13)
        kprintf("It tried to do something only the OS is allowed to do.\n");
    else
        kprintf("Problem: %s (alarm %u).\n", problem, regs->number);
    kprintf("The OS and everything else are fine.\n");
    return task_exit_current(regs, -1);
}

static void panic(struct registers *regs)
{
    console_set_colour(COLOUR_ERROR);
    screen_clear();
    kprintf("\n  Something went wrong, so the OS has stopped to stay safe.\n\n");
    kprintf("  Problem: %s (alarm %u)\n", alarm_names[regs->number], regs->number);
    kprintf("  At code address: 0x%x\n\n", regs->eip);
    kprintf("  Restart the computer to try again.\n");
    for (;;)
        __asm__ volatile ("cli; hlt");
}

/* --- Every interrupt lands here ------------------------------------- */

uint32_t interrupt_dispatch(struct registers *regs)
{
    if (regs->number < 32 && FROM_PROGRAM(regs))
        return program_fault(regs, alarm_names[regs->number]); /* stop just that program */
    if (regs->number < 32)
        panic(regs); /* the OS itself went wrong: never comes back */
    if (regs->number == SYSCALL_INTERRUPT)
        return syscall_handle(regs);
    if (regs->number == 48)
        return tasks_switch(regs, 0); /* a task gave its turn away */

    int irq = (int)regs->number - 32;
    if (irq_handlers[irq])
        irq_handlers[irq](regs);

    /* Tell the messenger chip(s) we're done, so they send the next message. */
    if (irq >= 8)
        outb(PIC2_CMD, 0x20);
    outb(PIC1_CMD, 0x20);

    /* On every clock tick, give the next task a turn. */
    if (irq == 0)
        return tasks_switch(regs, 1);
    return (uint32_t)regs;
}
