/* Tasks: several jobs taking turns on the processor, so they seem to run at once. */
#ifndef TASKS_H
#define TASKS_H

#include <stdint.h>
#include "interrupts.h"

#define MAX_TASKS 8

enum task_state {
    TASK_UNUSED,
    TASK_READY,          /* waiting for its turn */
    TASK_RUNNING,        /* using the processor right now */
    TASK_SLEEPING,       /* napping until a set time */
    TASK_WAITING_INPUT,  /* waiting for someone to type */
    TASK_FINISHED,
};

struct task_info {
    int id;
    const char *name;
    enum task_state state;
    uint32_t ticks_used;  /* clock ticks it spent working */
};

void     tasks_init(void);                                             /* the shell becomes task 0 */
int      task_start(const char *name, void (*job)(void *), void *arg); /* returns its id, or -1 */
int      task_stop(int id);                                            /* 0 if stopped */
int      task_list(struct task_info *out, int max);
uint32_t tasks_idle_ticks(void);                                       /* ticks when no task had work */

/* For code that has to wait: hand the processor to someone else meanwhile. */
int      tasks_running(void);
void     task_sleep_until(uint32_t tick);
void     task_wait_for_input(void);   /* call with interrupts off; comes back with them still off */
void     tasks_wake_input_waiters(void);

/* Called from the interrupt code: pick who runs next. */
uint32_t tasks_switch(struct registers *regs, int clock_tick);

#endif
