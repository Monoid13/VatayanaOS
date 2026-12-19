#include "syscalls.h"
#include "console.h"
#include "timer.h"
#include "tasks.h"
#include "paging.h"
#include "rtc.h"

/* The request number arrives in eax, its details in ebx and ecx.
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

    case SYS_ID:
        regs->eax = (uint32_t)task_current_id_number();
        break;

    default:
        regs->eax = (uint32_t)-1; /* not a request we know */
    }
    return (uint32_t)regs;
}
