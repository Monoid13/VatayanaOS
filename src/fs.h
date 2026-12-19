/*
 * A simple file store. Files are kept in memory for speed and, if there's a
 * disk, every change is also saved to it, so files survive a restart.
 */
#ifndef FS_H
#define FS_H

#include <stddef.h>

#define FS_MAX_FILES 32
#define FS_NAME_SIZE 32
#define FS_MAX_SIZE  (16 * 1024 - 1)   /* each file has a 16 KB spot on the disk */

enum {
    FS_OK         =  0,
    FS_FULL       = -1,
    FS_BAD_NAME   = -2,
    FS_NO_MEMORY  = -3,
    FS_NOT_FOUND  = -4,
    FS_TOO_BIG    = -5,
    FS_DISK_ERROR = -6,
};

/* What fs_init found. */
enum { FS_MEMORY_ONLY, FS_LOADED_FROM_DISK, FS_NEW_DISK };

int         fs_init(void);
int         fs_write(const char *name, const char *text);
int         fs_write_bytes(const char *name, const void *data, size_t size); /* any bytes, e.g. a program */
const char *fs_read(const char *name);
const char *fs_read_bytes(const char *name, size_t *size);
int         fs_delete(const char *name);
void        fs_list(void (*show)(const char *name, size_t size));
int         fs_on_disk(void);

#endif
