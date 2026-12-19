#include "tasks.h"
#include "memory.h"
#include "string.h"
#include "timer.h"
#include "paging.h"
#include "gdt.h"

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
 *
 * Programs are tasks too, with two differences: they run in restricted mode
 * (level 3), and each has its own private view of memory (page directory).
 * Giving a program its turn means switching to its page directory as well.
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
    uint32_t *directory;  /* programs only: their private view of memory */
    int exit_code;
    char args[64];        /* programs only: what was typed after the name, e.g. "readme.txt" */
};

static struct task tasks[MAX_TASKS + 1];
static uint32_t *loaded_directory;
static int current;
static int foreground = -1;
static int switching_on;
static uint32_t idle_ticks;

static int free_slot(void);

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
    tasks[id].directory = 0;
    tasks[id].exit_code = 0;

    /*
     * Fake a "saved work" record at the top of the new stack, as if the task
     * had been interrupted just before it started. When it gets its first
     * turn, the interrupt code "restores" this and the job begins.
     */
    uint32_t *top = (uint32_t *)(stack + STACK_SIZE);
    *--top = (uint32_t)arg;            /* the job's argument */
    *--top = (uint32_t)task_finished;  /* where to go when the job returns */

    /* An OS task's record has no user_esp/user_ss at the end, so it's 8 bytes shorter. */
    struct registers *regs = (struct registers *)((uint8_t *)top - (sizeof(struct registers) - 8));
    memset(regs, 0, sizeof(*regs) - 8);
    regs->gs = regs->fs = regs->es = regs->ds = GDT_KERNEL_DATA; /* OS data row */
    regs->cs = GDT_KERNEL_CODE;                                  /* OS code row */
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
    loaded_directory = paging_kernel_directory();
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
            if (tasks[i].directory)
                address_space_destroy(tasks[i].directory);
            tasks[i].directory = 0;
            tasks[i].state = TASK_UNUSED;
        }
    }
}

void tasks_tidy_up(void)
{
    uint32_t flags = irq_save();
    tidy_up();
    irq_restore(flags);
}

int task_start(const char *name, void (*job)(void *), void *arg)
{
    uint32_t flags = irq_save();
    tidy_up();
    int id = free_slot();
    if (id >= 0 && prepare(id, name, job, arg) < 0)
        id = -1;
    irq_restore(flags);
    return id;
}

static int free_slot(void)
{
    for (int i = 1; i < MAX_TASKS; i++)
        if (tasks[i].state == TASK_UNUSED)
            return i;
    return -1;
}

/*
 * Starting a program:
 *   1. Make it a private view of memory.
 *   2. Give it pages at USER_BASE and copy the program in.
 *   3. Give it pages for its own scratch area, just below USER_STACK_TOP.
 *   4. Give it a separate OS scratch area, which the OS uses whenever the
 *      program is interrupted, so the program can never mess that up.
 *   5. Fake a "saved work" record that, when "restored", drops into
 *      restricted mode and starts the program at USER_BASE.
 */
int task_start_program(const char *name, const uint8_t *image, uint32_t size, const char *args)
{
    if (size > USER_CODE_SIZE)
        return -1;

    uint32_t flags = irq_save();
    tidy_up();
    int id = free_slot();
    if (id < 0) {
        irq_restore(flags);
        return -1;
    }

    uint32_t *directory = address_space_create();
    uint8_t *stack = kmalloc(STACK_SIZE);
    int ok = directory && stack;

    for (uint32_t offset = 0; ok && offset < USER_CODE_SIZE; offset += PAGE_SIZE) {
        uint8_t *page = address_space_add_page(directory, USER_BASE + offset);
        if (!page)
            ok = 0;
        for (uint32_t i = 0; page && i < PAGE_SIZE && offset + i < size; i++)
            page[i] = image[offset + i];
    }
    for (uint32_t a = USER_STACK_TOP - USER_STACK_SIZE; ok && a < USER_STACK_TOP; a += PAGE_SIZE)
        if (!address_space_add_page(directory, a))
            ok = 0;

    if (!ok) {
        if (directory)
            address_space_destroy(directory);
        kfree(stack);
        irq_restore(flags);
        return -1;
    }

    struct registers *regs = (struct registers *)(stack + STACK_SIZE - sizeof(struct registers));
    memset(regs, 0, sizeof(*regs));
    regs->gs = regs->fs = regs->es = regs->ds = GDT_USER_DATA;
    regs->user_ss = GDT_USER_DATA;
    regs->cs = GDT_USER_CODE;
    regs->eip = USER_BASE;          /* programs start at the very beginning */
    regs->user_esp = USER_STACK_TOP;
    regs->eflags = 0x202;           /* interrupts on */

    tasks[id].stack = stack;
    tasks[id].directory = directory;
    tasks[id].saved = (uint32_t)regs;
    tasks[id].ticks_used = 0;
    tasks[id].exit_code = 0;
    strncpy_safe(tasks[id].name, name, sizeof(tasks[id].name));
    strncpy_safe(tasks[id].args, args ? args : "", sizeof(tasks[id].args));
    tasks[id].state = TASK_READY;

    irq_restore(flags);
    return id;
}

const char *task_current_args(void)
{
    return tasks[current].args;
}

void task_set_foreground(int id)
{
    foreground = id;
}

int task_is_foreground(void)
{
    return current == foreground;
}

uint32_t task_exit_current(struct registers *regs, int exit_code)
{
    tasks[current].exit_code = exit_code;
    tasks[current].state = TASK_FINISHED;
    return tasks_switch(regs, 0);
}

int task_state_of(int id, int *exit_code)
{
    if (id < 0 || id >= MAX_TASKS)
        return TASK_UNUSED;
    if (exit_code)
        *exit_code = tasks[id].exit_code;
    return tasks[id].state;
}

int task_current_id_number(void)
{
    return current;
}

const char *task_current_name(void)
{
    return tasks[current].name;
}

uint32_t *task_current_directory(void)
{
    return tasks[current].directory ? tasks[current].directory : paging_kernel_directory();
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

    /* A program gets its own view of memory, and its own OS scratch area. */
    uint32_t *directory = task_current_directory();
    if (directory != loaded_directory) {
        paging_switch(directory);
        loaded_directory = directory;
    }
    if (tasks[current].directory)
        gdt_set_kernel_stack((uint32_t)tasks[current].stack + STACK_SIZE);

    return tasks[current].saved;
}
