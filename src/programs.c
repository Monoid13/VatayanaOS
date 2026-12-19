#include "programs.h"
#include "string.h"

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

#define ENTRY(name, about) { #name, about, _binary_##name##_bin_start, _binary_##name##_bin_end }

const struct program programs[] = {
    ENTRY(hello,     "says hello from restricted mode"),
    ENTRY(countdown, "counts down from 5, napping in between"),
    ENTRY(sneaky,    "tries to read the OS's memory (gets stopped)"),
    ENTRY(rude,      "tries to switch off interrupts (gets stopped)"),
    ENTRY(spinner,   "hogs the processor forever (try it with &, then kill it)"),
    ENTRY(today,     "asks the OS for the date, and counts the days left this year"),
};

const int program_count = sizeof(programs) / sizeof(programs[0]);

const struct program *program_find(const char *name)
{
    for (int i = 0; i < program_count; i++)
        if (strcmp(programs[i].name, name) == 0)
            return &programs[i];
    return 0;
}
