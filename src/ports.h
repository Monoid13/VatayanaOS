/* Talking to hardware: every device has numbered "doors" (ports) we read and write. */
#ifndef PORTS_H
#define PORTS_H

#include <stdint.h>

static inline void outb(uint16_t port, uint8_t value)
{
    __asm__ volatile ("outb %0, %1" : : "a"(value), "Nd"(port));
}

static inline uint8_t inb(uint16_t port)
{
    uint8_t value;
    __asm__ volatile ("inb %1, %0" : "=a"(value) : "Nd"(port));
    return value;
}

/* A tiny pause, giving slow old chips time to catch up. */
static inline void io_wait(void)
{
    outb(0x80, 0);
}

#endif
