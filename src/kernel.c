/* The kernel: the core of the OS. This is where everything gets switched on, in order. */

#include <stdint.h>
#include "console.h"
#include "screen.h"
#include "serial.h"
#include "gdt.h"
#include "interrupts.h"
#include "timer.h"
#include "keyboard.h"
#include "memory.h"
#include "fs.h"
#include "shell.h"
#include "tasks.h"
#include "paging.h"
#include "programs.h"
#include "net.h"

#define MULTIBOOT_MAGIC 0x2BADB002

/* What the starter program tells us about the computer. We only need the memory sizes. */
struct multiboot_info {
    uint32_t flags;
    uint32_t mem_lower; /* KB below 1 MB */
    uint32_t mem_upper; /* KB above 1 MB */
};

extern char kernel_end[]; /* set by linker.ld: where our own code and data stop */

static void step(const char *what)
{
    console_set_colour(COLOUR_GOOD);
    kprintf("  [ok] ");
    console_set_colour(COLOUR_NORMAL);
    kprintf("%s\n", what);
}

void kernel_main(uint32_t magic, struct multiboot_info *info)
{
    serial_init();
    screen_init();

    console_set_colour(COLOUR_HEADING);
    kprintf("Practice OS is starting up...\n\n");
    console_set_colour(COLOUR_NORMAL);
    step("Screen and serial port");

    gdt_init();
    step("Memory rules table");

    interrupts_init();
    step("Interrupts (the \"who to call\" table)");

    timer_init();
    step("Clock, ticking 100 times a second");

    keyboard_init();
    serial_enable_input();
    step("Keyboard");

    /* Use all memory above our own code for the memory manager. */
    uint32_t memory_top = 0x100000 + 15 * 1024 * 1024; /* a safe guess: 16 MB */
    if (magic == MULTIBOOT_MAGIC && (info->flags & 0x1))
        memory_top = 0x100000 + info->mem_upper * 1024;
    memory_init((uint32_t)kernel_end, memory_top);
    kprintf("  ");
    console_set_colour(COLOUR_GOOD);
    kprintf("[ok] ");
    console_set_colour(COLOUR_NORMAL);
    kprintf("Memory manager (%u MB found)\n", (memory_top >> 20));

    paging_init(memory_top);
    step("Paging (each program gets its own private memory)");

    switch (fs_init()) {
    case FS_LOADED_FROM_DISK:
        step("Disk found: files loaded from it");
        break;
    case FS_NEW_DISK:
        step("Disk found: new and empty, so it was set up");
        programs_install_all();
        step("Programs copied onto the disk as .app files");
        break;
    default:
        step("No disk: files will live in memory only");
        programs_install_all();
        break;
    }

    if (net_init())
        step("Network card found (RTL8139): address 10.0.2.15");
    else
        step("No network card");

    tasks_init();
    step("Task switcher (programs take turns 100 times a second)");
    step("Safety walls: programs run in restricted mode");

    interrupts_on();

    console_set_colour(COLOUR_HEADING);
    kprintf("\nHello from Practice OS! Type help to see what you can do.\n\n");
    console_set_colour(COLOUR_NORMAL);

    shell_run();
}
