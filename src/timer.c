#include "timer.h"
#include "interrupts.h"
#include "ports.h"
#include "tasks.h"

static volatile uint32_t ticks;

static void timer_tick(struct registers *regs)
{
    (void)regs;
    ticks++;
}

void timer_init(void)
{
    /* The clock chip counts down from this number 1,193,182 times a second. */
    uint32_t divisor = 1193182 / TIMER_HZ;
    outb(0x43, 0x36);                       /* "tick repeatedly" mode */
    outb(0x40, (uint8_t)(divisor & 0xFF));
    outb(0x40, (uint8_t)(divisor >> 8));
    irq_set_handler(0, timer_tick);
}

uint32_t timer_ticks(void)
{
    return ticks;
}

void timer_sleep(uint32_t milliseconds)
{
    uint32_t end = ticks + (milliseconds * TIMER_HZ + 999) / 1000;
    while (ticks < end) {
        if (tasks_running())
            task_sleep_until(end);      /* let other tasks run meanwhile */
        else
            __asm__ volatile ("hlt");   /* before tasks exist: nap until the next tick */
    }
}
