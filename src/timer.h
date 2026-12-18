/* The clock: ticks 100 times a second so the OS knows how much time has passed. */
#ifndef TIMER_H
#define TIMER_H

#include <stdint.h>

#define TIMER_HZ 100

void     timer_init(void);
uint32_t timer_ticks(void);
void     timer_sleep(uint32_t milliseconds);

#endif
