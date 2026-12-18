/* A simple file store kept in memory. Files vanish when the computer turns off. */
#ifndef FS_H
#define FS_H

#include <stddef.h>

#define FS_MAX_FILES 32
#define FS_NAME_SIZE 32

enum {
    FS_OK        =  0,
    FS_FULL      = -1,
    FS_BAD_NAME  = -2,
    FS_NO_MEMORY = -3,
    FS_NOT_FOUND = -4,
};

void        fs_init(void);
int         fs_write(const char *name, const char *text);
const char *fs_read(const char *name);
int         fs_delete(const char *name);
void        fs_list(void (*show)(const char *name, size_t size));

#endif
