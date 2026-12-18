#include "tasks.h"
#include "memory.h"
#include "string.h"
#include "timer.h"

/*
 * How taking turns works:
 *   1. The clock interrupts whatever is running, 100 times a second.
 *   2. The interrupt code has already saved everything that task was doing.
 *   3. We note where that saved work is, pick the next task that's ready,
 *      and hand back *its* saved work instead.
 *   4. The interrupt code restores that, so the next task carries on
 *      exactly where it left off.
 *
 * A task that has nothing to do (waiting for typing, or napping until a set
 * time) doesn't wait for the clock: it gives its turn away straight away
 * (see task_yield). If nobody has anything to do, a tiny "idle" task rests
 * the processor until the next interrupt.
 */

#define STACK_SIZE 16384
#define IDLE MAX_TASKS          /* the idle task lives in the extra, hidden slot */
#define YIELD_INTERRUPT 48      /* our own "I'm done for now" interrupt number */

struct task {
    enum task_state state;
    char name[16];
    uint32_t saved;       /* where this task's saved work is, while it waits its turn */
    uint8_t *stack;       /* its own scratch area */
    uint32_t ticks_used;
    uint32_t wake_at;     /* for sleeping tasks: the clock tick to wake up at */
};

static struct task tasks[MAX_TASKS + 1];
static int current;
static int switching_on;
static uint32_t idle_ticks;

/* Hands the processor to the next task now, without waiting for the clock. */
static void task_yield(void)
{
    __asm__ volatile ("int $48" : : : "memory");
}

/* Where a task ends up when its job function finishes. */
static void task_finished(void)
{
    interrupts_off();
    tasks[current].state = TASK_FINISHED;
    task_yield(); /* never comes back */
    for (;;)
        __asm__ volatile ("hlt");
}

static void idle_job(void *arg)
{
    (void)arg;
    for (;;)
        __asm__ volatile ("sti; hlt"); /* rest until the next interrupt */
}

/* Sets up a new task's scratch area so that, on its first turn, it starts `job`. */
static int prepare(int id, const char *name, void (*job)(void *), void *arg)
{
    uint8_t *stack = kmalloc(STACK_SIZE);
    if (!stack)
        return -1;

    /*
     * Fake a "saved work" record at the top of the new stack, as if the task
     * had been interrupted just before it started. When it gets its first
     * turn, the interrupt code "restores" this and the job begins.
     */
    uint32_t *top = (uint32_t *)(stack + STACK_SIZE);
    *--top = (uint32_t)arg;            /* the job's argument */
    *--top = (uint32_t)task_finished;  /* where to go when the job returns */

    struct registers *regs = (struct registers *)((uint8_t *)top - sizeof(struct registers));
    memset(regs, 0, sizeof(*regs));
    regs->gs = regs->fs = regs->es = regs->ds = 0x10; /* data row of the memory rules table */
    regs->cs = 0x08;                                   /* code row */
    regs->eip = (uint32_t)job;                         /* start here */
    regs->eflags = 0x202;                              /* interrupts on */

    tasks[id].stack = stack;
    tasks[id].saved = (uint32_t)regs;
    tasks[id].ticks_used = 0;
    strncpy_safe(tasks[id].name, name, sizeof(tasks[id].name));
    tasks[id].state = TASK_READY;
    return 0;
}

void tasks_init(void)
{
    /* Whatever is running now (the shell) becomes task 0. It already has a stack. */
    tasks[0].state = TASK_RUNNING;
    strncpy_safe(tasks[0].name, "shell", sizeof(tasks[0].name));
    current = 0;
    prepare(IDLE, "idle", idle_job, 0);
    switching_on = 1;
}

int tasks_running(void)
{
    return switching_on;
}

/* Give back the scratch areas of finished tasks (never our own). */
static void tidy_up(void)
{
    for (int i = 1; i < MAX_TASKS; i++) {
        if (tasks[i].state == TASK_FINISHED && i != current) {
            kfree(tasks[i].stack);
            tasks[i].stack = 0;
            tasks[i].state = TASK_UNUSED;
        }
    }
}

int task_start(const char *name, void (*job)(void *), void *arg)
{
    uint32_t flags = irq_save();
    tidy_up();
    int id = -1;
    for (int i = 1; i < MAX_TASKS && id < 0; i++)
        if (tasks[i].state == TASK_UNUSED)
            id = i;
    if (id >= 0 && prepare(id, name, job, arg) < 0)
        id = -1;
    irq_restore(flags);
    return id;
}

int task_stop(int id)
{
    if (id <= 0 || id >= MAX_TASKS || id == current)
        return -1; /* the shell can't be stopped, and nor can whoever is asking */
    uint32_t flags = irq_save();
    enum task_state s = tasks[id].state;
    int ok = s == TASK_READY || s == TASK_SLEEPING || s == TASK_WAITING_INPUT;
    if (ok)
        tasks[id].state = TASK_FINISHED;
    irq_restore(flags);
    return ok ? 0 : -1;
}

int task_list(struct task_info *out, int max)
{
    uint32_t flags = irq_save();
    tidy_up();
    int count = 0;
    for (int i = 0; i < MAX_TASKS && count < max; i++) {
        if (tasks[i].state == TASK_UNUSED)
            continue;
        out[count].id = i;
        out[count].name = tasks[i].name;
        out[count].state = tasks[i].state;
        out[count].ticks_used = tasks[i].ticks_used;
        count++;
    }
    irq_restore(flags);
    return count;
}

uint32_t tasks_idle_ticks(void)
{
    return idle_ticks;
}

void task_sleep_until(uint32_t tick)
{
    uint32_t flags = irq_save();
    tasks[current].wake_at = tick;
    tasks[current].state = TASK_SLEEPING;
    task_yield();
    irq_restore(flags);
}

void task_wait_for_input(void)
{
    tasks[current].state = TASK_WAITING_INPUT;
    task_yield();
}

void tasks_wake_input_waiters(void)
{
    for (int i = 0; i < MAX_TASKS; i++)
        if (tasks[i].state == TASK_WAITING_INPUT)
            tasks[i].state = TASK_READY;
}

uint32_t tasks_switch(struct registers *regs, int clock_tick)
{
    if (!switching_on)
        return (uint32_t)regs;

    struct task *now = &tasks[current];
    now->saved = (uint32_t)regs;
    if (now->state == TASK_RUNNING)
        now->state = TASK_READY;

    if (clock_tick) {
        if (current == IDLE)
            idle_ticks++;          /* nobody had anything to do */
        else
            now->ticks_used++;

        uint32_t ticks = timer_ticks();
        for (int i = 0; i < MAX_TASKS; i++)
            if (tasks[i].state == TASK_SLEEPING && ticks >= tasks[i].wake_at)
                tasks[i].state = TASK_READY;
    }

    /* Take turns: the next ready task after this one, going round in a circle. */
    int start = current == IDLE ? 0 : current + 1;
    int next = IDLE;
    for (int step = 0; step < MAX_TASKS; step++) {
        int i = (start + step) % MAX_TASKS;
        if (tasks[i].state == TASK_READY) {
            next = i;
            break;
        }
    }

    current = next;
    if (current != IDLE)
        tasks[current].state = TASK_RUNNING;
    return tasks[current].saved;
}
