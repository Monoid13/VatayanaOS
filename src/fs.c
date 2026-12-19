#include "fs.h"
#include "disk.h"
#include "memory.h"
#include "string.h"
#include "interrupts.h"

/*
 * How files are laid out on the disk (each sector is 512 bytes):
 *
 *   sector 0        a label: "PRACTICE-OS-FS1", so we know the disk is ours
 *   sectors 1-4     the list of files: 32 rows of name, size and "in use"
 *   sectors 16+     the files themselves: file N gets its own 16 KB spot
 *                   (32 sectors), starting at sector 16 + N * 32
 *
 * Fixed spots waste a bit of space, but they keep things very simple: a file
 * never has to move, and there's no free-space map to look after.
 *
 * Folders are rows in the same list, marked "folder", with no data. Every row
 * also notes which folder it's in (its "parent"). The top folder, "/", isn't
 * a row at all: it's simply where rows with no parent live.
 */

#define LABEL            "PRACTICE-OS-FS1"
#define LIST_SECTOR      1
#define LIST_SECTORS     4
#define DATA_SECTOR      16
#define SECTORS_PER_FILE 32

#define TOP -1 /* the top folder, "/" */

struct file {
    char name[FS_NAME_SIZE];
    char *data;
    size_t size;
    int used;
    int folder;   /* 1 if this is a folder */
    int parent;   /* which row it's in, or TOP */
};

/* One row of the file list, exactly as it's stored on the disk. Older disks
   have zeros where "parent" and "folder" are, which reads as "a file in /". */
struct disk_row {
    char name[FS_NAME_SIZE];
    uint32_t size;
    uint32_t used;
    uint8_t parent;  /* the row it's in, plus 1. 0 means the top folder */
    uint8_t folder;
    uint8_t spare[22];
} __attribute__((packed));

static struct file files[FS_MAX_FILES];
static int current_folder = TOP;
static int on_disk;
static uint8_t sector[SECTOR_SIZE];

/* --- Saving to and loading from the disk ---------------------------- */

static int save_list(void)
{
    struct disk_row rows[FS_MAX_FILES];
    memset(rows, 0, sizeof(rows));
    for (int i = 0; i < FS_MAX_FILES; i++) {
        if (files[i].used) {
            strncpy_safe(rows[i].name, files[i].name, FS_NAME_SIZE);
            rows[i].size = (uint32_t)files[i].size;
            rows[i].used = 1;
            rows[i].parent = (uint8_t)(files[i].parent + 1);
            rows[i].folder = (uint8_t)files[i].folder;
        }
    }
    const uint8_t *bytes = (const uint8_t *)rows;
    for (int s = 0; s < LIST_SECTORS; s++)
        if (disk_write(LIST_SECTOR + s, bytes + s * SECTOR_SIZE) < 0)
            return -1;
    return disk_flush();
}

static int save_file(int slot)
{
    const struct file *f = &files[slot];
    uint32_t first = DATA_SECTOR + (uint32_t)slot * SECTORS_PER_FILE;
    for (size_t done = 0; done < f->size; done += SECTOR_SIZE) {
        size_t piece = f->size - done < SECTOR_SIZE ? f->size - done : SECTOR_SIZE;
        memset(sector, 0, SECTOR_SIZE);
        memcpy(sector, f->data + done, piece);
        if (disk_write(first + done / SECTOR_SIZE, sector) < 0)
            return -1;
    }
    return 0;
}

static int load_from_disk(void)
{
    struct disk_row rows[FS_MAX_FILES];
    uint8_t *bytes = (uint8_t *)rows;
    for (int s = 0; s < LIST_SECTORS; s++)
        if (disk_read(LIST_SECTOR + s, bytes + s * SECTOR_SIZE) < 0)
            return -1;

    for (int i = 0; i < FS_MAX_FILES; i++) {
        if (!rows[i].used || rows[i].size > FS_MAX_SIZE)
            continue;
        char *data = kmalloc(rows[i].size + 1);
        if (!data)
            return -1;
        uint32_t first = DATA_SECTOR + (uint32_t)i * SECTORS_PER_FILE;
        for (uint32_t done = 0; done < rows[i].size; done += SECTOR_SIZE) {
            if (disk_read(first + done / SECTOR_SIZE, sector) < 0)
                return -1;
            uint32_t piece = rows[i].size - done < SECTOR_SIZE ? rows[i].size - done : SECTOR_SIZE;
            memcpy(data + done, sector, piece);
        }
        data[rows[i].size] = '\0';
        rows[i].name[FS_NAME_SIZE - 1] = '\0';
        strncpy_safe(files[i].name, rows[i].name, FS_NAME_SIZE);
        files[i].data = data;
        files[i].size = rows[i].size;
        files[i].used = 1;
        files[i].folder = rows[i].folder ? 1 : 0;
        files[i].parent = rows[i].parent > 0 && rows[i].parent <= FS_MAX_FILES ? rows[i].parent - 1 : TOP;
    }
    /* A row whose parent isn't a folder (a damaged list) goes back to the top. */
    for (int i = 0; i < FS_MAX_FILES; i++) {
        int p = files[i].parent;
        if (files[i].used && p != TOP && (!files[p].used || !files[p].folder || p == i))
            files[i].parent = TOP;
    }
    return 0;
}

/* Puts a fresh label and an empty file list on the disk. */
static int format_disk(void)
{
    memset(sector, 0, SECTOR_SIZE);
    memcpy(sector, LABEL, sizeof(LABEL));
    if (disk_write(0, sector) < 0)
        return -1;
    return save_list();
}

/* --- Finding things by path ------------------------------------------ */

static int find_in(int folder, const char *name)
{
    for (int i = 0; i < FS_MAX_FILES; i++)
        if (files[i].used && files[i].parent == folder && strcmp(files[i].name, name) == 0)
            return i;
    return -2; /* not there */
}

static int parent_of(int folder)
{
    return folder == TOP ? TOP : files[folder].parent;
}

/*
 * Follows a path like "/notes/school/maths.txt" or "../todo.txt":
 *   - starting with "/" means "from the top folder", otherwise "from here";
 *   - "." means "this folder", and ".." means "the folder this one is in".
 * Every part but the last must be a folder. Gives back that folder, and the
 * last part's name in `last` (empty for a path like "/" or "notes/").
 */
static int walk(const char *path, int *folder, char *last)
{
    int here = path[0] == '/' ? TOP : current_folder;
    last[0] = '\0';
    while (*path) {
        while (*path == '/')
            path++;
        char part[FS_NAME_SIZE];
        size_t length = 0;
        while (*path && *path != '/') {
            if (length + 1 >= FS_NAME_SIZE)
                return FS_BAD_NAME;
            part[length++] = *path++;
        }
        part[length] = '\0';
        if (length == 0)
            break;
        while (*path == '/')
            path++;
        if (*path == '\0') {             /* the last part */
            strncpy_safe(last, part, FS_NAME_SIZE);
            break;
        }
        if (strcmp(part, ".") == 0)
            continue;
        if (strcmp(part, "..") == 0) {
            here = parent_of(here);
            continue;
        }
        int next = find_in(here, part);
        if (next < 0 || !files[next].folder)
            return FS_NOT_FOUND;
        here = next;
    }
    *folder = here;
    return FS_OK;
}

/* Finds what a path names: a row number, or TOP for the top folder. */
static int lookup(const char *path, int *found)
{
    int folder;
    char last[FS_NAME_SIZE];
    int result = walk(path, &folder, last);
    if (result != FS_OK)
        return result;
    if (last[0] == '\0' || strcmp(last, ".") == 0) {
        *found = folder;
    } else if (strcmp(last, "..") == 0) {
        *found = parent_of(folder);
    } else {
        *found = find_in(folder, last);
        if (*found < 0)
            return FS_NOT_FOUND;
    }
    return FS_OK;
}

static int is_folder(int row)
{
    return row == TOP || files[row].folder;
}

static int free_row(void)
{
    for (int i = 0; i < FS_MAX_FILES; i++)
        if (!files[i].used)
            return i;
    return -1;
}

static int good_name(const char *name)
{
    return name[0] && strcmp(name, ".") != 0 && strcmp(name, "..") != 0;
}

/* --- Using files and folders ----------------------------------------- */

static int write_file(const char *path, const void *bytes, size_t size)
{
    int folder;
    char name[FS_NAME_SIZE];
    int result = walk(path, &folder, name);
    if (result != FS_OK)
        return result;
    if (!good_name(name))
        return FS_BAD_NAME;
    if (size > FS_MAX_SIZE)
        return FS_TOO_BIG;

    int row = find_in(folder, name);
    if (row >= 0 && files[row].folder)
        return FS_IS_FOLDER;
    if (row < 0 && (row = free_row()) < 0)
        return FS_FULL;

    char *data = kmalloc(size + 1);
    if (!data)
        return FS_NO_MEMORY;
    memcpy(data, bytes, size);
    data[size] = '\0'; /* so text files can be printed directly */

    struct file *f = &files[row];
    if (f->used) {
        kfree(f->data); /* replacing an existing file */
    } else {
        strncpy_safe(f->name, name, FS_NAME_SIZE);
        f->used = 1;
        f->folder = 0;
        f->parent = folder;
    }
    f->data = data;
    f->size = size;

    /* Save the file first, then the list, so the list never points at half a file. */
    if (on_disk && (save_file(row) < 0 || save_list() < 0))
        return FS_DISK_ERROR;
    return FS_OK;
}

int fs_write_bytes(const char *path, const void *data, size_t size)
{
    uint32_t flags = irq_save(); /* one task at a time */
    int result = write_file(path, data, size);
    irq_restore(flags);
    return result;
}

int fs_write(const char *path, const char *text)
{
    return fs_write_bytes(path, text, strlen(text));
}

const char *fs_read_bytes(const char *path, size_t *size)
{
    int row;
    if (lookup(path, &row) != FS_OK || is_folder(row))
        return NULL;
    if (size)
        *size = files[row].size;
    return files[row].data;
}

const char *fs_read(const char *path)
{
    return fs_read_bytes(path, NULL);
}

int fs_delete(const char *path)
{
    uint32_t flags = irq_save();
    int row;
    int result = lookup(path, &row);
    if (result == FS_OK && row == TOP)
        result = FS_IN_USE;
    if (result == FS_OK && files[row].folder) {
        for (int i = 0; i < FS_MAX_FILES; i++)
            if (files[i].used && files[i].parent == row)
                result = FS_NOT_EMPTY;
        for (int f = current_folder; result == FS_OK && f != TOP; f = parent_of(f))
            if (f == row)
                result = FS_IN_USE; /* you're in it */
    }
    if (result == FS_OK) {
        kfree(files[row].data);
        files[row].data = NULL;
        files[row].used = 0;
        if (on_disk && save_list() < 0)
            result = FS_DISK_ERROR;
    }
    irq_restore(flags);
    return result;
}

int fs_make_folder(const char *path)
{
    uint32_t flags = irq_save();
    int folder, row = -1;
    char name[FS_NAME_SIZE];
    int result = walk(path, &folder, name);
    if (result == FS_OK && !good_name(name))
        result = FS_BAD_NAME;
    if (result == FS_OK && find_in(folder, name) >= 0)
        result = FS_EXISTS;
    if (result == FS_OK && (row = free_row()) < 0)
        result = FS_FULL;
    if (result == FS_OK) {
        struct file *f = &files[row];
        strncpy_safe(f->name, name, FS_NAME_SIZE);
        f->data = NULL;
        f->size = 0;
        f->folder = 1;
        f->parent = folder;
        f->used = 1;
        if (on_disk && save_list() < 0)
            result = FS_DISK_ERROR;
    }
    irq_restore(flags);
    return result;
}

int fs_is_folder(const char *path)
{
    int row;
    return lookup(path, &row) == FS_OK && is_folder(row);
}

int fs_change_folder(const char *path)
{
    int row;
    int result = lookup(path, &row);
    if (result != FS_OK)
        return result;
    if (!is_folder(row))
        return FS_NOT_FOLDER;
    current_folder = row;
    return FS_OK;
}

/* Builds the path of the current folder, like "/notes/school". */
void fs_current_path(char *out, size_t room)
{
    int chain[FS_MAX_FILES];
    int depth = 0;
    for (int f = current_folder; f != TOP && depth < FS_MAX_FILES; f = parent_of(f))
        chain[depth++] = f;
    size_t length = 0;
    if (depth == 0 && room > 1)
        out[length++] = '/';
    while (depth-- > 0) {
        const char *name = files[chain[depth]].name;
        if (length + 1 < room)
            out[length++] = '/';
        for (size_t i = 0; name[i] && length + 1 < room; i++)
            out[length++] = name[i];
    }
    out[length] = '\0';
}

int fs_list(const char *path, void (*show)(const char *name, size_t size, int folder))
{
    int row;
    int result = lookup(path && *path ? path : ".", &row);
    if (result != FS_OK)
        return result;
    if (!is_folder(row))
        return FS_NOT_FOLDER;
    /* Folders first, then files. */
    for (int pass = 1; pass >= 0; pass--)
        for (int i = 0; i < FS_MAX_FILES; i++)
            if (files[i].used && files[i].parent == row && files[i].folder == pass)
                show(files[i].name, files[i].size, files[i].folder);
    return FS_OK;
}

int fs_on_disk(void)
{
    return on_disk;
}

int fs_init(void)
{
    uint32_t needed = DATA_SECTOR + FS_MAX_FILES * SECTORS_PER_FILE;
    if (disk_init() && disk_sectors() >= needed) {
        if (disk_read(0, sector) == 0 && memcmp(sector, LABEL, sizeof(LABEL)) == 0
            && load_from_disk() == 0) {
            on_disk = 1;
            return FS_LOADED_FROM_DISK;
        }
        if (format_disk() == 0) {
            on_disk = 1;
            fs_write("/readme.txt",
                     "Welcome to Practice OS! Files are saved to the disk, so they're still here after a restart.");
            return FS_NEW_DISK;
        }
    }
    fs_write("/readme.txt",
             "Welcome to Practice OS! There's no disk, so files live in memory and disappear when you restart.");
    return FS_MEMORY_ONLY;
}
