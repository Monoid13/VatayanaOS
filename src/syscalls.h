/*
 * System calls: the fixed list of things a program may ask the OS to do.
 * A program can't touch the screen, the disk or the clock itself. It puts a
 * request number in a register, knocks on the door ("int $0x80"), and the OS
 * checks the request and does it on the program's behalf.
 */
#ifndef SYSCALLS_H
#define SYSCALLS_H

#include <stdint.h>
#include "interrupts.h"

enum {
    SYS_EXIT  = 0, /* "I'm finished"                     (exit code)     */
    SYS_WRITE = 1, /* "print this text"                  (text, length)  */
    SYS_TICKS = 2, /* "how many clock ticks so far?"                     */
    SYS_SLEEP = 3, /* "wake me in this many milliseconds" (milliseconds) */
    SYS_ID    = 4, /* "what's my task number?"                           */
    SYS_DATE  = 5, /* "what's the date and time?"   (where to put it)    */
};

uint32_t syscall_handle(struct registers *regs);

#endif
