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
 */

#define LABEL            "PRACTICE-OS-FS1"
#define LIST_SECTOR      1
#define LIST_SECTORS     4
#define DATA_SECTOR      16
#define SECTORS_PER_FILE 32

struct file {
    char name[FS_NAME_SIZE];
    char *data;
    size_t size;
    int used;
};

/* One row of the file list, exactly as it's stored on the disk. */
struct disk_row {
    char name[FS_NAME_SIZE];
    uint32_t size;
    uint32_t used;
    uint8_t spare[24];
} __attribute__((packed));

static struct file files[FS_MAX_FILES];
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

/* --- Using files ----------------------------------------------------- */

static struct file *find(const char *name)
{
    for (int i = 0; i < FS_MAX_FILES; i++)
        if (files[i].used && strcmp(files[i].name, name) == 0)
            return &files[i];
    return NULL;
}

static int write_file(const char *name, const void *bytes, size_t size)
{
    size_t name_length = strlen(name);
    if (name_length == 0 || name_length >= FS_NAME_SIZE)
        return FS_BAD_NAME;

    if (size > FS_MAX_SIZE)
        return FS_TOO_BIG;
    char *data = kmalloc(size + 1);
    if (!data)
        return FS_NO_MEMORY;
    memcpy(data, bytes, size);
    data[size] = '\0'; /* so text files can be printed directly */

    struct file *f = find(name);
    if (!f) {
        for (int i = 0; i < FS_MAX_FILES && !f; i++)
            if (!files[i].used)
                f = &files[i];
        if (!f) {
            kfree(data);
            return FS_FULL;
        }
        strncpy_safe(f->name, name, FS_NAME_SIZE);
        f->used = 1;
    } else {
        kfree(f->data); /* replacing an existing file */
    }
    f->data = data;
    f->size = size;

    /* Save the file first, then the list, so the list never points at half a file. */
    if (on_disk && (save_file((int)(f - files)) < 0 || save_list() < 0))
        return FS_DISK_ERROR;
    return FS_OK;
}

int fs_write_bytes(const char *name, const void *data, size_t size)
{
    uint32_t flags = irq_save(); /* one task at a time */
    int result = write_file(name, data, size);
    irq_restore(flags);
    return result;
}

int fs_write(const char *name, const char *text)
{
    return fs_write_bytes(name, text, strlen(text));
}

const char *fs_read_bytes(const char *name, size_t *size)
{
    struct file *f = find(name);
    if (f && size)
        *size = f->size;
    return f ? f->data : NULL;
}

const char *fs_read(const char *name)
{
    return fs_read_bytes(name, NULL);
}

int fs_delete(const char *name)
{
    uint32_t flags = irq_save();
    struct file *f = find(name);
    int result = FS_NOT_FOUND;
    if (f) {
        kfree(f->data);
        f->used = 0;
        result = (on_disk && save_list() < 0) ? FS_DISK_ERROR : FS_OK;
    }
    irq_restore(flags);
    return result;
}

void fs_list(void (*show)(const char *name, size_t size))
{
    for (int i = 0; i < FS_MAX_FILES; i++)
        if (files[i].used)
            show(files[i].name, files[i].size);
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
            fs_write("readme.txt",
                     "Welcome to Practice OS! Files are saved to the disk, so they're still here after a restart.");
            return FS_NEW_DISK;
        }
    }
    fs_write("readme.txt",
             "Welcome to Practice OS! There's no disk, so files live in memory and disappear when you restart.");
    return FS_MEMORY_ONLY;
}
