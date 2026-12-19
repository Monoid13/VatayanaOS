/*
 * Programs. They're built separately (src/user/) and packed into the OS, but
 * the OS copies them onto the disk as ".app" files, and "run" loads them
 * from there, just like a real OS loads programs from files.
 */
#ifndef PROGRAMS_H
#define PROGRAMS_H

#include <stddef.h>
#include <stdint.h>

struct program {
    const char *name;
    const char *about;
    const uint8_t *start;
    const uint8_t *end;
};

extern const struct program programs[];
extern const int program_count;

/* The start of every .app file: a label, the code's size, and a description. */
#define APP_LABEL "APP1"
struct app_header {
    char label[4];
    uint32_t code_size;
    char about[56];
} __attribute__((packed));

int programs_install_all(void);   /* copies every packed program to a .app file; returns how many */
int program_file_check(const char *data, size_t size); /* 1 if this looks like a .app file */

#endif
