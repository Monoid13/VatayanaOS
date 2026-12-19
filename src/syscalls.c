#include "syscalls.h"
#include "console.h"
#include "timer.h"
#include "tasks.h"
#include "paging.h"
#include "rtc.h"
#include "fs.h"
#include "keyboard.h"
#include "string.h"
#include "programs.h"

/* Is this stretch really the program's own memory? Never trust a program. */
static int theirs(uint32_t address, uint32_t length)
{
    return address_space_can_use(task_current_directory(), address, length);
}

/* Copies a file name (or path) out of the program's memory, checking every byte as we go. */
static int copy_name(uint32_t address, char *name)
{
    for (int i = 0; i < FS_PATH_SIZE; i++) {
        if (!theirs(address + (uint32_t)i, 1))
            return -1;
        name[i] = ((const char *)address)[i];
        if (name[i] == '\0')
            return i > 0 ? 0 : -1;
    }
    return -1; /* too long */
}

/* Reads a line of typing into the program's memory, showing it as it's typed. */
static int read_line_for_program(char *buffer, uint32_t room, struct registers *regs, uint32_t *switch_to)
{
    uint32_t length = 0;
    for (;;) {
        char c = input_getchar(); /* other tasks run while we wait */
        if (c == KEY_CTRL_C) {
            kprintf("^C\nStopped '%s'.\n", task_current_name());
            *switch_to = task_exit_current(regs, -2); /* Ctrl+C ends the program */
            return -1;
        }
        if (c == '\n') {
            console_putc('\n');
            break;
        }
        if (c == '\b') {
            if (length > 0) {
                length--;
                console_putc('\b');
            }
        } else if (c >= ' ' && c <= '~' && length + 1 < room) {
            buffer[length++] = c;
            console_putc(c);
        }
    }
    buffer[length] = '\0';
    return (int)length;
}

/* The request number arrives in eax, its details in ebx, ecx and edx.
   The answer goes back in eax. */
uint32_t syscall_handle(struct registers *regs)
{
    switch (regs->eax) {
    case SYS_EXIT:
        return task_exit_current(regs, (int)regs->ebx); /* someone else gets the processor */

    case SYS_WRITE: {
        const char *text = (const char *)regs->ebx;
        uint32_t length = regs->ecx;
        /* Never trust a program: check the text really is in its own memory first. */
        if (!address_space_can_use(task_current_directory(), regs->ebx, length)) {
            regs->eax = (uint32_t)-1;
            break;
        }
        for (uint32_t i = 0; i < length; i++)
            console_putc(text[i]);
        regs->eax = length;
        break;
    }

    case SYS_TICKS:
        regs->eax = timer_ticks();
        break;

    case SYS_SLEEP:
        timer_sleep(regs->ebx); /* other tasks run meanwhile */
        regs->eax = 0;
        break;

    case SYS_DATE: {
        /* The program gives us a place in its memory to fill in. Check it's really theirs. */
        if (!address_space_can_use(task_current_directory(), regs->ebx, sizeof(struct date_time))) {
            regs->eax = (uint32_t)-1;
            break;
        }
        rtc_read((struct date_time *)regs->ebx);
        regs->eax = 0;
        break;
    }

    case SYS_READ_LINE: {
        /* Only the program you're looking at may read your typing, not one in the background. */
        if (!task_is_foreground() || regs->ecx == 0 || !theirs(regs->ebx, regs->ecx)) {
            regs->eax = (uint32_t)-1;
            break;
        }
        uint32_t switch_to = 0;
        int length = read_line_for_program((char *)regs->ebx, regs->ecx, regs, &switch_to);
        if (switch_to)
            return switch_to;
        regs->eax = (uint32_t)length;
        break;
    }

    case SYS_READ_FILE: {
        char name[FS_PATH_SIZE];
        size_t size;
        const char *data;
        if (copy_name(regs->ebx, name) < 0 || !theirs(regs->ecx, regs->edx)
            || !(data = fs_read_bytes(name, &size))) {
            regs->eax = (uint32_t)-1;
            break;
        }
        if (size > regs->edx)
            size = regs->edx;
        memcpy((void *)regs->ecx, data, size);
        regs->eax = (uint32_t)size;
        break;
    }

    case SYS_WRITE_FILE: {
        char name[FS_PATH_SIZE];
        size_t size;
        if (copy_name(regs->ebx, name) < 0 || !theirs(regs->ecx, regs->edx)) {
            regs->eax = (uint32_t)-1;
            break;
        }
        /* Programs may not replace other programs: that's how viruses spread. */
        const char *existing = fs_read_bytes(name, &size);
        if (existing && program_file_check(existing, size)) {
            regs->eax = (uint32_t)-1;
            break;
        }
        regs->eax = fs_write_bytes(name, (const void *)regs->ecx, regs->edx) == FS_OK ? 0 : (uint32_t)-1;
        break;
    }

    case SYS_ARGS: {
        const char *args = task_current_args();
        uint32_t length = (uint32_t)strlen(args);
        if (regs->ecx == 0 || !theirs(regs->ebx, regs->ecx)) {
            regs->eax = (uint32_t)-1;
            break;
        }
        if (length + 1 > regs->ecx)
            length = regs->ecx - 1;
        memcpy((void *)regs->ebx, args, length);
        ((char *)regs->ebx)[length] = '\0';
        regs->eax = length;
        break;
    }

    case SYS_ID:
        regs->eax = (uint32_t)task_current_id_number();
        break;

    default:
        regs->eax = (uint32_t)-1; /* not a request we know */
    }
    return (uint32_t)regs;
}
