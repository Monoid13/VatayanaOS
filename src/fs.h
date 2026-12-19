/*
 * A simple file store. Files are kept in memory for speed and, if there's a
 * disk, every change is also saved to it, so files survive a restart.
 */
#ifndef FS_H
#define FS_H

#include <stddef.h>

#define FS_MAX_FILES 32
#define FS_NAME_SIZE 32                /* one name, like "notes.txt" */
#define FS_PATH_SIZE 128               /* a whole path, like "/notes/school/maths.txt" */
#define FS_MAX_SIZE  (16 * 1024 - 1)   /* each file has a 16 KB spot on the disk */

enum {
    FS_OK         =  0,
    FS_FULL       = -1,
    FS_BAD_NAME   = -2,
    FS_NO_MEMORY  = -3,
    FS_NOT_FOUND  = -4,
    FS_TOO_BIG    = -5,
    FS_DISK_ERROR = -6,
    FS_IS_FOLDER  = -7,
    FS_NOT_FOLDER = -8,
    FS_NOT_EMPTY  = -9,
    FS_EXISTS     = -10,
    FS_IN_USE     = -11,
};

/* What fs_init found. */
enum { FS_MEMORY_ONLY, FS_LOADED_FROM_DISK, FS_NEW_DISK };

/* Every name below can be a path: "/notes/a.txt" from the top, or "a.txt",
   "school/a.txt" and "../a.txt" from the current folder. */
int         fs_init(void);
int         fs_write(const char *name, const char *text);
int         fs_write_bytes(const char *name, const void *data, size_t size); /* any bytes, e.g. a program */
const char *fs_read(const char *name);
const char *fs_read_bytes(const char *name, size_t *size);
int         fs_delete(const char *name);
int         fs_list(const char *folder, void (*show)(const char *name, size_t size, int folder));
int         fs_make_folder(const char *path);
int         fs_is_folder(const char *path);
int         fs_change_folder(const char *path);
void        fs_current_path(char *out, size_t room);
int         fs_on_disk(void);

#endif
