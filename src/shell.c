#include <stddef.h>
#include "shell.h"
#include "console.h"
#include "screen.h"
#include "keyboard.h"
#include "timer.h"
#include "memory.h"
#include "fs.h"
#include "ports.h"
#include "string.h"

#define LINE_SIZE 256

/* --- Reading what you type ------------------------------------------ */

static void read_line(char *line)
{
    size_t length = 0;
    for (;;) {
        char c = input_getchar();
        if (c == '\n') {
            console_putc('\n');
            break;
        }
        if (c == '\b') {
            if (length > 0) {
                length--;
                console_putc('\b');
            }
        } else if (c >= ' ' && c <= '~' && length < LINE_SIZE - 1) {
            line[length++] = c;
            console_putc(c); /* show the letter you typed */
        }
    }
    line[length] = '\0';
}

/* Splits off the first word: "write a.txt hi" -> "write", leaving "a.txt hi". */
static char *next_word(char **rest)
{
    char *s = *rest;
    while (*s == ' ')
        s++;
    char *word = s;
    while (*s && *s != ' ')
        s++;
    if (*s)
        *s++ = '\0';
    while (*s == ' ')
        s++;
    *rest = s;
    return word;
}

/* --- The commands ---------------------------------------------------- */

static void cmd_help(char *args)
{
    (void)args;
    console_set_colour(COLOUR_HEADING);
    kprintf("Commands you can type:\n");
    console_set_colour(COLOUR_NORMAL);
    kprintf("  help                 show this list\n");
    kprintf("  clear                wipe the screen\n");
    kprintf("  echo <text>          repeat your text back\n");
    kprintf("  uptime               how long the computer has been on\n");
    kprintf("  mem                  how much memory is used and free\n");
    kprintf("  ls                   list files\n");
    kprintf("  cat <file>           show what's in a file\n");
    kprintf("  write <file> <text>  save text into a file\n");
    kprintf("  rm <file>            delete a file\n");
    kprintf("  crash                break something on purpose, to see the safety net\n");
    kprintf("  reboot               restart the computer\n");
    kprintf("  shutdown             stop the computer\n");
}

static void cmd_clear(char *args)
{
    (void)args;
    screen_clear();
}

static void cmd_echo(char *args)
{
    kprintf("%s\n", args);
}

static void cmd_uptime(char *args)
{
    (void)args;
    uint32_t ticks = timer_ticks();
    uint32_t seconds = ticks / TIMER_HZ;
    kprintf("On for %u min %u sec (%u clock ticks)\n", seconds / 60, seconds % 60, ticks);
}

static void cmd_mem(char *args)
{
    (void)args;
    size_t total, used;
    unsigned int pieces;
    memory_stats(&total, &used, &pieces);
    kprintf("Memory: %u KB total, %u bytes in use, %u KB free (%u %s handed out)\n",
            (unsigned int)(total / 1024), (unsigned int)used,
            (unsigned int)((total - used) / 1024), pieces, pieces == 1 ? "piece" : "pieces");
}

static void show_file(const char *name, size_t size)
{
    kprintf("  %s  (%u bytes)\n", name, (unsigned int)size);
}

static void cmd_ls(char *args)
{
    (void)args;
    fs_list(show_file);
}

static void cmd_cat(char *args)
{
    char *name = next_word(&args);
    if (!*name) {
        kprintf("Which file? Try: cat readme.txt\n");
        return;
    }
    const char *text = fs_read(name);
    if (text)
        kprintf("%s\n", text);
    else
        kprintf("No file called '%s'. Type ls to see your files.\n", name);
}

static void cmd_write(char *args)
{
    char *name = next_word(&args);
    if (!*name || !*args) {
        kprintf("Try: write notes.txt my text here\n");
        return;
    }
    switch (fs_write(name, args)) {
    case FS_OK:        kprintf("Saved %s\n", name); break;
    case FS_FULL:      kprintf("No room for more files. Delete one with rm.\n"); break;
    case FS_BAD_NAME:  kprintf("That name is too long (up to %d letters).\n", FS_NAME_SIZE - 1); break;
    default:           kprintf("Out of memory.\n"); break;
    }
}

static void cmd_rm(char *args)
{
    char *name = next_word(&args);
    if (fs_delete(name) == FS_OK)
        kprintf("Deleted %s\n", name);
    else
        kprintf("No file called '%s'.\n", name);
}

static void cmd_crash(char *args)
{
    (void)args;
    kprintf("Dividing by zero...\n");
    timer_sleep(200);
    __asm__ volatile ("xor %%edx, %%edx\n\t"
                      "xor %%ecx, %%ecx\n\t"
                      "mov $1, %%eax\n\t"
                      "div %%ecx" : : : "eax", "ecx", "edx");
}

static void cmd_reboot(char *args)
{
    (void)args;
    kprintf("Restarting...\n");
    while (inb(0x64) & 0x02)
        ;
    outb(0x64, 0xFE); /* asks the keyboard chip to press the reset button */
}

static void cmd_shutdown(char *args)
{
    (void)args;
    kprintf("Goodbye! It's now safe to turn off the computer.\n");
    outb(0xF4, 0x00); /* in QEMU, this switches the pretend computer off */
    for (;;)
        __asm__ volatile ("cli; hlt");
}

struct command {
    const char *name;
    void (*run)(char *args);
};

static const struct command commands[] = {
    { "help",     cmd_help },
    { "clear",    cmd_clear },
    { "echo",     cmd_echo },
    { "uptime",   cmd_uptime },
    { "mem",      cmd_mem },
    { "ls",       cmd_ls },
    { "cat",      cmd_cat },
    { "write",    cmd_write },
    { "rm",       cmd_rm },
    { "crash",    cmd_crash },
    { "reboot",   cmd_reboot },
    { "shutdown", cmd_shutdown },
};

/* --- The main loop: show a prompt, read a line, run it, repeat ------ */

void shell_run(void)
{
    char line[LINE_SIZE];
    for (;;) {
        console_set_colour(COLOUR_GOOD);
        kprintf("> ");
        console_set_colour(COLOUR_NORMAL);

        read_line(line);
        char *args = line;
        char *name = next_word(&args);
        if (!*name)
            continue;

        size_t i;
        for (i = 0; i < sizeof(commands) / sizeof(commands[0]); i++) {
            if (strcmp(name, commands[i].name) == 0) {
                commands[i].run(args);
                break;
            }
        }
        if (i == sizeof(commands) / sizeof(commands[0]))
            kprintf("Unknown command '%s'. Type help to see what you can do.\n", name);
    }
}
