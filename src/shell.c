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
#include "tasks.h"
#include "programs.h"
#include "disk.h"
#include "rtc.h"
#include "net.h"
#include "netcard.h"
#include "web.h"

#define LINE_SIZE 256

/* --- Command history: the last few lines you typed ------------------ */

#define HISTORY_SIZE 16

static char history[HISTORY_SIZE][LINE_SIZE];
static int history_count; /* how many lines have ever been saved */

static void history_add(const char *line)
{
    if (!*line)
        return;
    if (history_count > 0 && strcmp(history[(history_count - 1) % HISTORY_SIZE], line) == 0)
        return; /* don't save the same line twice in a row */
    strncpy_safe(history[history_count % HISTORY_SIZE], line, LINE_SIZE);
    history_count++;
}

static void print_prompt(void)
{
    char here[FS_PATH_SIZE];
    fs_current_path(here, sizeof(here));
    console_set_colour(COLOUR_GOOD);
    if (strcmp(here, "/") == 0)
        kprintf("> ");
    else
        kprintf("%s> ", here); /* show which folder you're in */
    console_set_colour(COLOUR_NORMAL);
}

static void complete(char *line, size_t *length, size_t *cursor); /* Tab: further down */

/* --- Reading what you type, with arrow keys -------------------------- */

/* Reprints the line from position `from` to the end, rubs out `extra`
   leftover letters after it, then puts the cursor back at `cursor`. */
static void redraw(const char *line, size_t length, size_t from, size_t cursor, size_t extra)
{
    for (size_t i = from; i < length; i++)
        console_putc(line[i]);
    for (size_t i = 0; i < extra; i++)
        console_putc(' ');
    for (size_t i = length + extra; i > cursor; i--)
        console_cursor_left();
}

/* Swaps the whole line on screen for `text` (used by Up and Down). */
static void replace_line(char *line, size_t *length, size_t *cursor, const char *text)
{
    size_t old_length = *length;
    while (*cursor > 0) {
        console_cursor_left();
        (*cursor)--;
    }
    strncpy_safe(line, text, LINE_SIZE);
    *length = strlen(line);
    *cursor = *length;
    redraw(line, *length, 0, *cursor, old_length > *length ? old_length - *length : 0);
}

static void read_line(char *line)
{
    size_t length = 0, cursor = 0;
    int browsing = history_count; /* which history line Up/Down is showing */
    line[0] = '\0';

    for (;;) {
        char c = input_getchar();

        if (c == '\n') {
            console_putc('\n');
            break;
        } else if (c == '\t') {
            line[length] = '\0';
            complete(line, &length, &cursor);
        } else if (c == KEY_LEFT) {
            if (cursor > 0) {
                cursor--;
                console_cursor_left();
            }
        } else if (c == KEY_RIGHT) {
            if (cursor < length)
                console_putc(line[cursor++]);
        } else if (c == KEY_UP) {
            int oldest = history_count > HISTORY_SIZE ? history_count - HISTORY_SIZE : 0;
            if (browsing > oldest) {
                browsing--;
                replace_line(line, &length, &cursor, history[browsing % HISTORY_SIZE]);
            }
        } else if (c == KEY_DOWN) {
            if (browsing < history_count) {
                browsing++;
                replace_line(line, &length, &cursor,
                             browsing == history_count ? "" : history[browsing % HISTORY_SIZE]);
            }
        } else if (c == '\b') {
            if (cursor > 0) {
                memmove(line + cursor - 1, line + cursor, length - cursor);
                cursor--;
                length--;
                console_cursor_left();
                redraw(line, length, cursor, cursor, 1);
            }
        } else if (c >= ' ' && c <= '~' && length < LINE_SIZE - 1) {
            memmove(line + cursor + 1, line + cursor, length - cursor);
            line[cursor] = c;
            length++;
            redraw(line, length, cursor, cursor + 1, 0); /* show it, and anything after it */
            cursor++;
        }
        line[length] = '\0';
    }
    line[length] = '\0';
    history_add(line);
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
    kprintf("Commands you can type (Up/Down bring back earlier ones, Tab finishes a word):\n");
    console_set_colour(COLOUR_NORMAL);
    kprintf("  help                 show this list\n");
    kprintf("  clear                wipe the screen\n");
    kprintf("  echo <text>          repeat your text back\n");
    kprintf("  date                 today's date and the time\n");
    kprintf("  uptime               how long the computer has been on\n");
    kprintf("  mem                  how much memory is used and free\n");
    kprintf("  ls [folder]          list files and folders\n");
    kprintf("  cat <file>           show what's in a file\n");
    kprintf("  write <file> <text>  save text into a file\n");
    kprintf("  rm <file>            delete a file (or an empty folder)\n");
    kprintf("  mkdir <folder>       make a folder\n");
    kprintf("  cd <folder>          go into a folder (cd .. goes back out, cd / to the top)\n");
    kprintf("  pwd                  which folder you're in\n");
    kprintf("  disk                 about the disk where files are saved\n");
    kprintf("  history              list the commands you've typed\n");
    kprintf("  clock                start or stop a clock in the corner (a background task)\n");
    kprintf("  primes               count prime numbers in the background\n");
    kprintf("  ps                   list the tasks taking turns on the processor\n");
    kprintf("  kill <id>            stop a task\n");
    kprintf("  programs             list the programs (.app files) you can run\n");
    kprintf("  install              copy the built-in programs onto the disk again\n");
    kprintf("  run <program> [...]  run a program in restricted mode. Add & at the end to run\n");
    kprintf("                       it in the background. Ctrl+C stops it.\n");
    kprintf("  theme [name]         change the screen's colours\n");
    kprintf("  net                  about the network card\n");
    kprintf("  ping [address]       check another computer answers (try: ping router)\n");
    kprintf("  ip <address>         change this computer's IP address\n");
    kprintf("  host <name>          look up a name's IP address (try: host example.com)\n");
    kprintf("  fetch <address> [file]  get a web page, and show it or save it\n");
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

static void cmd_date(char *args)
{
    (void)args;
    struct date_time now;
    rtc_read(&now);
    kprintf("%s %u %s %u, %u%u:%u%u:%u%u UTC\n", rtc_weekday_name(now.weekday), now.day,
            rtc_month_name(now.month), now.year, now.hour / 10, now.hour % 10,
            now.minute / 10, now.minute % 10, now.second / 10, now.second % 10);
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

static int listed;

static void show_file(const char *name, size_t size, int folder)
{
    listed++;
    kprintf("  %s%s", name, folder ? "/" : "");
    for (int pad = (int)strlen(name) + folder; pad < 15; pad++)
        console_putc(' ');
    if (folder)
        kprintf("folder\n");
    else
        kprintf("%u bytes\n", (unsigned int)size);
}

/* Says what went wrong, for any of the file store's answers. */
static void say_problem(int result, const char *path)
{
    switch (result) {
    case FS_NOT_FOUND:  kprintf("Nothing called '%s'. Type ls to see what's here.\n", path); break;
    case FS_BAD_NAME:   kprintf("'%s' isn't a usable name (up to %d letters per part).\n", path, FS_NAME_SIZE - 1); break;
    case FS_FULL:       kprintf("No room for more files or folders. Delete one with rm.\n"); break;
    case FS_TOO_BIG:    kprintf("That's too big for one file.\n"); break;
    case FS_IS_FOLDER:  kprintf("'%s' is a folder.\n", path); break;
    case FS_NOT_FOLDER: kprintf("'%s' isn't a folder.\n", path); break;
    case FS_NOT_EMPTY:  kprintf("The folder '%s' isn't empty. Delete what's in it first.\n", path); break;
    case FS_EXISTS:     kprintf("There's already something called '%s'.\n", path); break;
    case FS_IN_USE:     kprintf("You're in that folder. Use cd to leave it first.\n"); break;
    case FS_DISK_ERROR: kprintf("Done in memory, but the disk didn't accept the change.\n"); break;
    default:            kprintf("Out of memory.\n"); break;
    }
}

static void cmd_ls(char *args)
{
    char *path = next_word(&args);
    listed = 0;
    int result = fs_list(path, show_file);
    if (result != FS_OK)
        say_problem(result, path);
    else if (listed == 0)
        kprintf("  (empty)\n");
}

static void cmd_mkdir(char *args)
{
    char *path = next_word(&args);
    if (!*path) {
        kprintf("Try: mkdir notes\n");
        return;
    }
    int result = fs_make_folder(path);
    if (result == FS_OK)
        kprintf("Made the folder %s. Go into it with: cd %s\n", path, path);
    else
        say_problem(result, path);
}

static void cmd_cd(char *args)
{
    char *path = next_word(&args);
    int result = fs_change_folder(*path ? path : "/");
    if (result != FS_OK)
        say_problem(result, path);
}

static void cmd_pwd(char *args)
{
    (void)args;
    char here[FS_PATH_SIZE];
    fs_current_path(here, sizeof(here));
    kprintf("%s\n", here);
}

static void cmd_cat(char *args)
{
    char *name = next_word(&args);
    if (!*name) {
        kprintf("Which file? Try: cat readme.txt\n");
        return;
    }
    size_t size;
    const char *text = fs_read_bytes(name, &size);
    if (!text) {
        say_problem(fs_is_folder(name) ? FS_IS_FOLDER : FS_NOT_FOUND, name);
        return;
    }
    if (program_file_check(text, size))
        kprintf("'%s' is a program, not text. Try: run %s\n", name, name);
    else
        kprintf(size > 0 && text[size - 1] == '\n' ? "%s" : "%s\n", text);
}

static void cmd_write(char *args)
{
    char *name = next_word(&args);
    if (!*name || !*args) {
        kprintf("Try: write notes.txt my text here\n");
        return;
    }
    int result = fs_write(name, args);
    if (result == FS_OK)
        kprintf("Saved %s\n", name);
    else
        say_problem(result, name);
}

static void cmd_rm(char *args)
{
    char *name = next_word(&args);
    if (!*name) {
        kprintf("Which file or folder? Try: rm notes.txt\n");
        return;
    }
    int result = fs_delete(name);
    if (result == FS_OK)
        kprintf("Deleted %s\n", name);
    else
        say_problem(result, name);
}

static void cmd_disk(char *args)
{
    (void)args;
    if (!disk_present()) {
        kprintf("No disk found, so files live in memory and vanish when you restart.\n");
        return;
    }
    uint32_t kb = disk_sectors() / 2;
    kprintf("Disk: %u KB (%u sectors of 512 bytes).\n", kb, disk_sectors());
    kprintf(fs_on_disk() ? "Files are saved to it as you change them, so they survive a restart.\n"
                         : "It's too small to hold files, so files live in memory only.\n");
}

static void cmd_history(char *args)
{
    (void)args;
    int oldest = history_count > HISTORY_SIZE ? history_count - HISTORY_SIZE : 0;
    for (int i = oldest; i < history_count; i++)
        kprintf("  %d  %s\n", i + 1, history[i % HISTORY_SIZE]);
}

/* --- Background tasks ------------------------------------------------ */

static void two_digits(char *out, unsigned int n)
{
    out[0] = (char)('0' + n / 10 % 10);
    out[1] = (char)('0' + n % 10);
}

static volatile int clock_task = -1;

/* Draws the time of day, like " 14:05:09 UTC", in the top-right corner, 10 times a second. */
static void clock_job(void *arg)
{
    (void)arg;
    char text[] = " 00:00:00 UTC";
    struct date_time now;
    for (;;) {
        rtc_read(&now);
        two_digits(text + 1, now.hour);
        two_digits(text + 4, now.minute);
        two_digits(text + 7, now.second);
        screen_write_at(0, 80 - 13, text, COLOUR_CLOCK);
        timer_sleep(100);
    }
}

static void cmd_clock(char *args)
{
    (void)args;
    if (clock_task >= 0 && task_stop(clock_task) == 0) {
        clock_task = -1;
        screen_write_at(0, 80 - 13, "             ", COLOUR_NORMAL);
        kprintf("Clock stopped.\n");
        return;
    }
    clock_task = task_start("clock", clock_job, 0);
    if (clock_task < 0)
        kprintf("Couldn't start the clock: too many tasks.\n");
    else
        kprintf("Clock started as task %d. It keeps ticking while you type.\n"
                "Type clock again to stop it.\n", clock_task);
}

#define PRIMES_LIMIT 5000000

/* Counts the prime numbers below PRIMES_LIMIT the slow way, then saves the answer to a file. */
static void primes_job(void *arg)
{
    (void)arg;
    unsigned int count = 0, last = 0;
    for (unsigned int n = 2; n < PRIMES_LIMIT; n++) {
        int prime = 1;
        for (unsigned int d = 2; d * d <= n; d++) {
            if (n % d == 0) {
                prime = 0;
                break;
            }
        }
        if (prime) {
            count++;
            last = n;
        }
    }

    /* Build the answer as text, e.g. "There are 348513 primes below 5000000. The biggest is 4999999." */
    char text[96];
    char *p = text;
    const char *parts[] = { "There are ", " primes below ", ". The biggest is ", "." };
    unsigned int numbers[] = { count, PRIMES_LIMIT, last };
    for (int i = 0; i < 4; i++) {
        for (const char *s = parts[i]; *s; s++)
            *p++ = *s;
        if (i < 3) {
            char digits[12];
            int n = 0;
            unsigned int v = numbers[i];
            do { digits[n++] = (char)('0' + v % 10); v /= 10; } while (v);
            while (n--)
                *p++ = digits[n];
        }
    }
    *p = '\0';
    fs_write("/primes.txt", text);
}

static void cmd_primes(char *args)
{
    (void)args;
    int id = task_start("primes", primes_job, 0);
    if (id < 0)
        kprintf("Couldn't start: too many tasks.\n");
    else
        kprintf("Started task %d counting primes in the background. Keep typing!\n"
                "Type ps to watch it work, then cat primes.txt when it's finished.\n", id);
}

static void cmd_ps(char *args)
{
    (void)args;
    static const char *const states[] = {
        "", "waiting its turn", "running now", "asleep", "waiting for typing", "finished",
    };
    struct task_info list[MAX_TASKS];
    int count = task_list(list, MAX_TASKS);
    kprintf("  ID  NAME     STATE              TIME USED\n");
    for (int i = 0; i < count; i++) {
        kprintf("  %d   %s", list[i].id, list[i].name);
        for (int pad = (int)strlen(list[i].name); pad < 9; pad++)
            console_putc(' ');
        kprintf("%s", states[list[i].state]);
        for (int pad = (int)strlen(states[list[i].state]); pad < 19; pad++)
            console_putc(' ');
        kprintf("%u.%u%u sec\n", list[i].ticks_used / TIMER_HZ,
                list[i].ticks_used / 10 % 10, list[i].ticks_used % 10);
    }
    uint32_t idle = tasks_idle_ticks();
    kprintf("  Processor resting (nothing to do): %u.%u%u sec\n",
            idle / TIMER_HZ, idle / 10 % 10, idle % 10);
}

static void cmd_kill(char *args)
{
    char *word = next_word(&args);
    int id = 0, valid = *word != '\0';
    for (char *c = word; *c; c++) {
        if (*c < '0' || *c > '9')
            valid = 0;
        id = id * 10 + (*c - '0');
    }
    if (!valid) {
        kprintf("Which task? Type ps to see their IDs, then e.g. kill 1\n");
        return;
    }
    if (id == 0) {
        kprintf("Task 0 is the shell you're typing in, so it can't be stopped.\n");
        return;
    }
    if (task_stop(id) == 0) {
        if (id == clock_task) {
            clock_task = -1;
            screen_write_at(0, 80 - 13, "             ", COLOUR_NORMAL);
        }
        kprintf("Stopped task %d.\n", id);
    } else {
        kprintf("There's no task %d to stop.\n", id);
    }
}

/* --- Programs in restricted mode ------------------------------------ */

static int programs_found;

static void show_program(const char *name, size_t size, int folder)
{
    char path[FS_NAME_SIZE + 1];
    if (folder)
        return;
    path[0] = '/';
    strncpy_safe(path + 1, name, FS_NAME_SIZE);
    const char *data = fs_read_bytes(path, &size);
    if (!program_file_check(data, size))
        return;
    const struct app_header *header = (const struct app_header *)data;
    kprintf("  %s", name);
    for (int pad = (int)strlen(name); pad < 15; pad++)
        console_putc(' ');
    kprintf("%s\n", header->about);
    programs_found++;
}

static void cmd_programs(char *args)
{
    (void)args;
    programs_found = 0;
    fs_list("/", show_program); /* programs live in the top folder */
    if (programs_found == 0)
        kprintf("No programs on the disk. Type install to put them there.\n");
}

static void cmd_install(char *args)
{
    (void)args;
    int count = programs_install_all();
    kprintf("Installed %d programs as .app files%s. Type programs to see them.\n",
            count, fs_on_disk() ? " on the disk" : " (in memory: there's no disk)");
}

static void cmd_run(char *args)
{
    char *name = next_word(&args);

    /* A "&" at the very end means "in the background". Everything else is for the program. */
    size_t args_length = strlen(args);
    while (args_length > 0 && args[args_length - 1] == ' ')
        args[--args_length] = '\0';
    int background = args_length > 0 && args[args_length - 1] == '&';
    if (background) {
        args[--args_length] = '\0';
        while (args_length > 0 && args[args_length - 1] == ' ')
            args[--args_length] = '\0';
    }

    /* "run hello" means the file hello.app. */
    char file[FS_PATH_SIZE];
    strncpy_safe(file, name, FS_PATH_SIZE - 5);
    size_t length = strlen(file);
    if (length < 4 || strcmp(file + length - 4, ".app") != 0) {
        if (length + 4 >= FS_PATH_SIZE) {
            kprintf("That name is too long.\n");
            return;
        }
        memcpy(file + length, ".app", 5);
    } else {
        name[length - 4] = '\0'; /* the task is just called "hello" */
    }

    /* Load the program from its file, and check it really is one. */
    /* Look in the current folder first, then in the top folder, where programs live. */
    size_t size;
    const char *data = fs_read_bytes(file, &size);
    if (!data && file[0] != '/') {
        char top[FS_PATH_SIZE + 1];
        top[0] = '/';
        strncpy_safe(top + 1, file, FS_PATH_SIZE);
        data = fs_read_bytes(top, &size);
    }
    if (!data) {
        kprintf("No program called '%s'. Type programs to see them.\n", name);
        return;
    }
    if (!program_file_check(data, size)) {
        kprintf("'%s' isn't a program.\n", file);
        return;
    }
    const struct app_header *header = (const struct app_header *)data;

    /* The task is called by the last part of the path: "/games/guess" is "guess". */
    const char *short_name = name;
    for (const char *c = name; *c; c++)
        if (*c == '/')
            short_name = c + 1;
    int id = task_start_program(short_name, (const uint8_t *)(header + 1), header->code_size, args);
    if (id < 0) {
        kprintf("Couldn't start '%s': too many tasks, or not enough memory.\n", name);
        return;
    }
    if (background) {
        kprintf("Started '%s' as task %d in the background. Type ps to see it.\n", name, id);
        return;
    }

    /* Wait for it to finish, napping so it (and everyone else) gets the processor.
       It's in the foreground, so it may read your typing. Ctrl+C stops it early. */
    int exit_code = 0;
    task_set_foreground(id);
    while (task_state_of(id, &exit_code) != TASK_FINISHED) {
        if (input_take_ctrl_c() && task_stop(id) == 0) {
            kprintf("^C\nStopped '%s'.\n", name);
            task_set_foreground(-1);
            return;
        }
        timer_sleep(20);
    }
    task_set_foreground(-1);
    if (task_state_of(id, &exit_code) == TASK_FINISHED && exit_code >= 0)
        kprintf("(%s finished with exit code %d)\n", name, exit_code);
}

/* --- Colour themes ---------------------------------------------------- */

struct theme {
    const char *name;
    uint8_t background;
};

static const struct theme themes[] = {
    { "blue",   0x1 },
    { "black",  0x0 },
    { "purple", 0x5 },
    { "brown",  0x6 },
};

static int apply_theme(const char *name)
{
    for (size_t i = 0; i < sizeof(themes) / sizeof(themes[0]); i++) {
        if (strcmp(themes[i].name, name) == 0) {
            screen_set_theme(themes[i].background);
            return 1;
        }
    }
    return 0;
}

/* At start-up: use the theme saved last time, if there is one. */
static void load_theme(void)
{
    const char *saved = fs_read("/theme.txt");
    if (saved)
        apply_theme(saved);
}

static void cmd_theme(char *args)
{
    char *name = next_word(&args);
    if (!*name) {
        kprintf("Themes:");
        for (size_t i = 0; i < sizeof(themes) / sizeof(themes[0]); i++)
            kprintf(" %s", themes[i].name);
        kprintf("\nTry: theme black\n");
        return;
    }
    if (!apply_theme(name)) {
        kprintf("No theme called '%s'. Type theme to see them.\n", name);
        return;
    }
    fs_write("/theme.txt", name);
    kprintf("Theme set to %s. It's saved, so it'll still be %s after a restart.\n", name, name);
}

/* --- Networking ------------------------------------------------------- */

static void cmd_net(char *args)
{
    (void)args;
    if (!netcard_present()) {
        kprintf("No network card found.\n");
        return;
    }
    uint8_t mac[6];
    char ip[16], gateway[16];
    uint32_t sent, received;
    netcard_mac(mac);
    net_format_ip(net_my_ip(), ip);
    net_format_ip(net_gateway(), gateway);
    net_counts(&sent, &received);
    kprintf("Network card:  RTL8139\n");
    kprintf("Card address:  ");
    for (int i = 0; i < 6; i++)
        kprintf("%s%s%x", i ? ":" : "", mac[i] < 16 ? "0" : "", mac[i]);
    kprintf("\nIP address:    %s\n", ip);
    kprintf("Router:        %s\n", gateway);
    kprintf("Frames sent:   %u, received: %u\n", sent, received);
}

static void cmd_ip(char *args)
{
    char *text = next_word(&args);
    ip_address ip;
    if (!net_parse_ip(text, &ip)) {
        kprintf("Try: ip 10.0.2.16\n");
        return;
    }
    net_set_my_ip(ip);
    kprintf("This computer's IP address is now %s.\n", text);
}

static void cmd_ping(char *args)
{
    char *text = next_word(&args);
    char *count_text = next_word(&args);
    ip_address to;
    if (strcmp(text, "router") == 0 || !*text) {
        to = net_gateway();
    } else if (!net_parse_ip(text, &to)) {
        kprintf("Try: ping 10.0.2.2  (or: ping router)\n");
        return;
    }
    int count = 4;
    if (*count_text) {
        count = 0;
        for (char *c = count_text; *c >= '0' && *c <= '9'; c++)
            count = count * 10 + (*c - '0');
        if (count < 1 || count > 100)
            count = 4;
    }
    if (!netcard_present()) {
        kprintf("No network card found.\n");
        return;
    }

    char name[16];
    net_format_ip(to, name);
    if (count == 1)
        kprintf("Pinging %s once...\n", name);
    else
        kprintf("Pinging %s %d times (Ctrl+C to stop)...\n", name, count);
    int answered = 0;
    for (int i = 1; i <= count; i++) {
        int ms = net_ping(to, (uint16_t)i, 1000);
        if (ms >= 0) {
            answered++;
            if (ms == 0)
                kprintf("Reply from %s: number %d, took under 10 ms\n", name, i);
            else
                kprintf("Reply from %s: number %d, took %d ms\n", name, i, ms);
        } else {
            kprintf("No reply from %s (number %d)\n", name, i);
        }
        if (input_take_ctrl_c())
            break;
        if (i < count)
            timer_sleep(500);
    }
    kprintf("%d of %d pings answered.\n", answered, count);
}

static void cmd_host(char *args)
{
    char *name = next_word(&args);
    if (!*name) {
        kprintf("Try: host example.com\n");
        return;
    }
    ip_address ip;
    int result = dns_lookup(name, &ip);
    char text[16];
    if (result == 0) {
        net_format_ip(ip, text);
        kprintf("%s is at %s\n", name, text);
    } else if (result == -2) {
        kprintf("There's no such name as %s.\n", name);
    } else {
        kprintf("The name server didn't answer. (Is this computer on the internet?)\n");
    }
}

static char page[16384];

/* fetch <address> [file]: shows a web page, or saves it to a file. */
static void cmd_fetch(char *args)
{
    char *url = next_word(&args);
    char *save_as = next_word(&args);
    if (!*url) {
        kprintf("Try: fetch example.com   or: fetch example.com page.html\n");
        return;
    }
    if (!netcard_present()) {
        kprintf("No network card found.\n");
        return;
    }
    kprintf("Fetching %s...\n", url);
    char problem[100];
    int size = http_get(url, page, sizeof(page), problem, sizeof(problem));
    if (size < 0) {
        kprintf("%s\n", problem);
        return;
    }

    /* The first line says how it went, like "HTTP/1.0 200 OK". The page starts after a blank line. */
    char *line_end = page;
    while (*line_end && *line_end != '\r' && *line_end != '\n')
        line_end++;
    char saved = *line_end;
    *line_end = '\0';
    kprintf("The server said: %s\n", page);
    *line_end = saved;

    char *body;
    int body_size = http_body(page, size, &body);

    if (*save_as) {
        int result = fs_write_bytes(save_as, body, (size_t)body_size);
        if (result == FS_OK)
            kprintf("Saved the page (%d bytes) as %s.\n", body_size, save_as);
        else
            say_problem(result, save_as);
        return;
    }
    /* Show it as readable text. */
    char title[80];
    int text_size = html_to_text(body, body_size, title, sizeof(title));
    if (title[0])
        kprintf("Title: %s\n\n", title);
    kprintf("%s\n", body);
    kprintf("(%d bytes of page; add a file name to save the original, e.g. fetch %s page.html)\n",
            body_size, url);
    (void)text_size;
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
    { "date",     cmd_date },
    { "uptime",   cmd_uptime },
    { "mem",      cmd_mem },
    { "ls",       cmd_ls },
    { "cat",      cmd_cat },
    { "write",    cmd_write },
    { "rm",       cmd_rm },
    { "mkdir",    cmd_mkdir },
    { "cd",       cmd_cd },
    { "pwd",      cmd_pwd },
    { "disk",     cmd_disk },
    { "history",  cmd_history },
    { "clock",    cmd_clock },
    { "primes",   cmd_primes },
    { "ps",       cmd_ps },
    { "kill",     cmd_kill },
    { "programs", cmd_programs },
    { "run",      cmd_run },
    { "install",  cmd_install },
    { "theme",    cmd_theme },
    { "net",      cmd_net },
    { "ip",       cmd_ip },
    { "ping",     cmd_ping },
    { "host",     cmd_host },
    { "fetch",    cmd_fetch },
    { "crash",    cmd_crash },
    { "reboot",   cmd_reboot },
    { "shutdown", cmd_shutdown },
};

/* --- The main loop: show a prompt, read a line, run it, repeat ------ */

/* --- Tab completion --------------------------------------------------- */

/*
 * Press Tab to finish what you're typing. The first word is finished as a
 * command; anything after it as a file name (or, after "run", a program).
 * If there's only one match, it's filled in. If there are several, they're
 * listed, and as much as they all share is filled in.
 */

#define MAX_MATCHES 40
static char matches[MAX_MATCHES][FS_NAME_SIZE];
static int match_count;
static const char *match_start;
static int match_programs; /* after "run": match "hello" for hello.app */

static void add_match(const char *candidate)
{
    size_t typed = strlen(match_start);
    for (size_t i = 0; i < typed; i++)
        if (candidate[i] != match_start[i])
            return;
    if (match_count < MAX_MATCHES)
        strncpy_safe(matches[match_count++], candidate, FS_NAME_SIZE);
}

static void match_file(const char *name, size_t size, int folder)
{
    (void)size;
    (void)folder;
    if (!match_programs) {
        add_match(name);
        return;
    }
    char short_name[FS_NAME_SIZE];
    strncpy_safe(short_name, name, FS_NAME_SIZE);
    size_t length = strlen(short_name);
    if (length > 4 && strcmp(short_name + length - 4, ".app") == 0) {
        short_name[length - 4] = '\0';
        add_match(short_name);
    }
}

static void complete(char *line, size_t *length, size_t *cursor)
{
    /* Move to the end of the line first: we finish the last word. */
    while (*cursor < *length)
        console_putc(line[(*cursor)++]);

    size_t word = *length;
    while (word > 0 && line[word - 1] != ' ')
        word--;
    match_start = line + word;
    match_count = 0;

    size_t first = 0;
    while (first < *length && line[first] == ' ')
        first++;
    if (first == word) {
        for (size_t i = 0; i < sizeof(commands) / sizeof(commands[0]); i++)
            add_match(commands[i].name);
    } else {
        match_programs = memcmp(line + first, "run ", 4) == 0;
        fs_list(match_programs ? "/" : ".", match_file);
    }
    if (match_count == 0)
        return;

    /* How much do all the matches share? */
    size_t shared = strlen(matches[0]);
    for (int m = 1; m < match_count; m++) {
        size_t i = 0;
        while (i < shared && matches[m][i] == matches[0][i])
            i++;
        shared = i;
    }

    if (match_count > 1 && shared == strlen(match_start)) {
        /* Nothing more to fill in: show the choices, then the line again. */
        console_putc('\n');
        for (int m = 0; m < match_count; m++)
            kprintf("%s  ", matches[m]);
        console_putc('\n');
        print_prompt();
        kprintf("%s", line);
        return;
    }

    for (size_t i = strlen(match_start); i < shared && *length < LINE_SIZE - 2; i++) {
        line[(*length)++] = matches[0][i];
        console_putc(matches[0][i]);
    }
    if (match_count == 1 && *length < LINE_SIZE - 2) {
        line[(*length)++] = ' ';
        console_putc(' ');
    }
    line[*length] = '\0';
    *cursor = *length;
}

void shell_run(void)
{
    char line[LINE_SIZE];
    load_theme();
    for (;;) {
        tasks_tidy_up(); /* hand back the memory of any task that has finished */
        print_prompt();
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
