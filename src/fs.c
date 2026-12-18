#include "fs.h"
#include "memory.h"
#include "string.h"
#include "interrupts.h"

struct file {
    char name[FS_NAME_SIZE];
    char *data;
    size_t size;
    int used;
};

static struct file files[FS_MAX_FILES];

static struct file *find(const char *name)
{
    for (int i = 0; i < FS_MAX_FILES; i++)
        if (files[i].used && strcmp(files[i].name, name) == 0)
            return &files[i];
    return NULL;
}

static int write_file(const char *name, const char *text)
{
    size_t name_length = strlen(name);
    if (name_length == 0 || name_length >= FS_NAME_SIZE)
        return FS_BAD_NAME;

    size_t size = strlen(text);
    char *data = kmalloc(size + 1);
    if (!data)
        return FS_NO_MEMORY;
    memcpy(data, text, size + 1);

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
    return FS_OK;
}

int fs_write(const char *name, const char *text)
{
    uint32_t flags = irq_save(); /* one task at a time */
    int result = write_file(name, text);
    irq_restore(flags);
    return result;
}

const char *fs_read(const char *name)
{
    struct file *f = find(name);
    return f ? f->data : NULL;
}

int fs_delete(const char *name)
{
    uint32_t flags = irq_save();
    struct file *f = find(name);
    if (f) {
        kfree(f->data);
        f->used = 0;
    }
    irq_restore(flags);
    return f ? FS_OK : FS_NOT_FOUND;
}

void fs_list(void (*show)(const char *name, size_t size))
{
    for (int i = 0; i < FS_MAX_FILES; i++)
        if (files[i].used)
            show(files[i].name, files[i].size);
}

void fs_init(void)
{
    fs_write("readme.txt",
             "Welcome to Practice OS! Files live in memory, so they disappear when you restart.");
}
