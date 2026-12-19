#include "keyboard.h"
#include "interrupts.h"
#include "ports.h"
#include "tasks.h"

/* --- The waiting line of typed letters ------------------------------ */

#define INPUT_SIZE 256
static volatile char input[INPUT_SIZE];
static volatile unsigned int input_head, input_tail;

void input_push(char c)
{
    unsigned int next = (input_head + 1) % INPUT_SIZE;
    if (next != input_tail) { /* if the line is full, the letter is dropped */
        input[input_head] = c;
        input_head = next;
        tasks_wake_input_waiters();
    }
}

char input_getchar(void)
{
    uint32_t flags = irq_save();
    while (input_head == input_tail) {
        if (tasks_running())
            task_wait_for_input();             /* let other tasks run until someone types */
        else
            __asm__ volatile ("sti; hlt; cli"); /* before tasks exist: just nap */
    }
    char c = input[input_tail];
    input_tail = (input_tail + 1) % INPUT_SIZE;
    irq_restore(flags);
    return c;
}

int input_try_getchar(void)
{
    uint32_t flags = irq_save();
    int c = -1;
    if (input_head != input_tail) {
        c = (unsigned char)input[input_tail];
        input_tail = (input_tail + 1) % INPUT_SIZE;
    }
    irq_restore(flags);
    return c;
}

int input_take_ctrl_c(void)
{
    uint32_t flags = irq_save();
    int found = 0;
    for (unsigned int i = input_tail; i != input_head; i = (i + 1) % INPUT_SIZE) {
        if (input[i] == KEY_CTRL_C) {
            /* close the gap by moving everything after it back by one */
            for (unsigned int j = i; (j + 1) % INPUT_SIZE != input_head; j = (j + 1) % INPUT_SIZE)
                input[j] = input[(j + 1) % INPUT_SIZE];
            input_head = (input_head + INPUT_SIZE - 1) % INPUT_SIZE;
            found = 1;
            break;
        }
    }
    irq_restore(flags);
    return found;
}

/* --- The keyboard ---------------------------------------------------- */

/* The keyboard sends a number for each key, not a letter. These tables turn numbers into letters. */
static const char normal_keys[128] = {
    0, 27, '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', '\b',
    '\t', 'q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p', '[', ']', '\n',
    0, 'a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', ';', '\'', '`',
    0, '\\', 'z', 'x', 'c', 'v', 'b', 'n', 'm', ',', '.', '/', 0,
    '*', 0, ' ',
};

static const char shift_keys[128] = {
    0, 27, '!', '@', '#', '$', '%', '^', '&', '*', '(', ')', '_', '+', '\b',
    '\t', 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '{', '}', '\n',
    0, 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ':', '"', '~',
    0, '|', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', '<', '>', '?', 0,
    '*', 0, ' ',
};

enum {
    KEY_LEFT_SHIFT  = 0x2A,
    KEY_RIGHT_SHIFT = 0x36,
    KEY_CAPS_LOCK   = 0x3A,
    KEY_CTRL        = 0x1D,
    KEY_RELEASED    = 0x80, /* added to a key's number when it is let go */
    KEY_EXTENDED    = 0xE0, /* sent before the arrow keys and a few others */
};

static int shift_held, ctrl_held, caps_lock, extended;

static void key_event(struct registers *regs)
{
    (void)regs;
    uint8_t code = inb(0x60);

    if (code == KEY_EXTENDED) {
        extended = 1; /* the real key number comes next */
        return;
    }
    if (extended) {
        extended = 0;
        if (code == KEY_CTRL || code == (KEY_CTRL | KEY_RELEASED)) {
            ctrl_held = !(code & KEY_RELEASED); /* the right-hand Ctrl key */
            return;
        }
        switch (code) {
        case 0x48: input_push(KEY_UP);    break;
        case 0x50: input_push(KEY_DOWN);  break;
        case 0x4B: input_push(KEY_LEFT);  break;
        case 0x4D: input_push(KEY_RIGHT); break;
        }
        return;
    }

    if (code == KEY_CTRL || code == (KEY_CTRL | KEY_RELEASED)) {
        ctrl_held = !(code & KEY_RELEASED);
        return;
    }
    if (ctrl_held && code == 0x2E) { /* Ctrl + C */
        input_push(KEY_CTRL_C);
        return;
    }

    if (code == KEY_LEFT_SHIFT || code == KEY_RIGHT_SHIFT) {
        shift_held = 1;
    } else if (code == (KEY_LEFT_SHIFT | KEY_RELEASED) || code == (KEY_RIGHT_SHIFT | KEY_RELEASED)) {
        shift_held = 0;
    } else if (code == KEY_CAPS_LOCK) {
        caps_lock = !caps_lock;
    } else if (!(code & KEY_RELEASED)) {
        char c = shift_held ? shift_keys[code] : normal_keys[code];
        if (caps_lock && c >= 'a' && c <= 'z')
            c -= 32;
        else if (caps_lock && c >= 'A' && c <= 'Z')
            c += 32;
        if (c)
            input_push(c);
    }
}

void keyboard_init(void)
{
    while (inb(0x64) & 0x01)
        inb(0x60); /* throw away anything left over from start-up */
    irq_set_handler(1, key_event);
}
