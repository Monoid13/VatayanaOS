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
    SYS_READ_LINE  = 6, /* "wait for a line of typing"      (where, room)        */
    SYS_READ_FILE  = 7, /* "read this file"                 (name, where, room)  */
    SYS_WRITE_FILE = 8, /* "save this as a file"            (name, data, length) */
    SYS_ARGS       = 9, /* "what was typed after my name?"  (where, room)        */
};

uint32_t syscall_handle(struct registers *regs);

#endif
