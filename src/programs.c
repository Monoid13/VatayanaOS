#include "programs.h"
#include "string.h"
#include "memory.h"
#include "fs.h"

/* Each program is built separately (src/user/), then packed into the OS file.
   The packing tool names its start and end _binary_<name>_bin_start/_end. */
#define PACKED(name) \
    extern const uint8_t _binary_##name##_bin_start[], _binary_##name##_bin_end[];

PACKED(hello)
PACKED(countdown)
PACKED(sneaky)
PACKED(rude)
PACKED(spinner)
PACKED(today)
PACKED(guess)
PACKED(wc)
PACKED(edit)

#define ENTRY(name, about) { #name, about, _binary_##name##_bin_start, _binary_##name##_bin_end }

const struct program programs[] = {
    ENTRY(hello,     "says hello from restricted mode"),
    ENTRY(countdown, "counts down from 5, napping in between"),
    ENTRY(sneaky,    "tries to read the OS's memory (gets stopped)"),
    ENTRY(rude,      "tries to switch off interrupts (gets stopped)"),
    ENTRY(spinner,   "hogs the processor forever (use &, then kill)"),
    ENTRY(today,     "asks the OS for the date, counts days left"),
    ENTRY(guess,     "guessing game, saves your best: guess [number]"),
    ENTRY(wc,        "counts lines and words in a file: wc <file>"),
    ENTRY(edit,      "a line-by-line text editor: edit <file>"),
};

const int program_count = sizeof(programs) / sizeof(programs[0]);

int program_file_check(const char *data, size_t size)
{
    const struct app_header *header = (const struct app_header *)data;
    return data && size >= sizeof(*header) && memcmp(header->label, APP_LABEL, 4) == 0
        && header->code_size == size - sizeof(*header);
}

/* Makes "hello.app" out of the packed hello program, and so on. */
int programs_install_all(void)
{
    int installed = 0;
    for (int i = 0; i < program_count; i++) {
        uint32_t code_size = (uint32_t)(programs[i].end - programs[i].start);
        size_t size = sizeof(struct app_header) + code_size;
        char *file = kmalloc(size);
        if (!file)
            break;

        struct app_header *header = (struct app_header *)file;
        memset(header, 0, sizeof(*header));
        memcpy(header->label, APP_LABEL, 4);
        header->code_size = code_size;
        strncpy_safe(header->about, programs[i].about, sizeof(header->about));
        memcpy(file + sizeof(*header), programs[i].start, code_size);

        char name[FS_NAME_SIZE + 1];
        name[0] = '/'; /* programs always go in the top folder */
        strncpy_safe(name + 1, programs[i].name, FS_NAME_SIZE - 4);
        size_t length = strlen(name);
        memcpy(name + length, ".app", 5);

        if (fs_write_bytes(name, file, size) == FS_OK)
            installed++;
        kfree(file);
    }
    return installed;
}
