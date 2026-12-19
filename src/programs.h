/* The programs built into the OS, which you can start with "run". */
#ifndef PROGRAMS_H
#define PROGRAMS_H

#include <stdint.h>

struct program {
    const char *name;
    const char *about;
    const uint8_t *start;
    const uint8_t *end;
};

extern const struct program programs[];
extern const int program_count;

const struct program *program_find(const char *name);

#endif
