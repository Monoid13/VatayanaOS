#include "serial.h"
#include "ports.h"
#include "interrupts.h"
#include "keyboard.h"

#define COM1 0x3F8

void serial_init(void)
{
    outb(COM1 + 1, 0x00); /* no alerts yet */
    outb(COM1 + 3, 0x80); /* about to set the speed */
    outb(COM1 + 0, 0x01); /* speed: 115200 letters-ish per second */
    outb(COM1 + 1, 0x00);
    outb(COM1 + 3, 0x03); /* 8 bits per letter, no extras */
    outb(COM1 + 2, 0xC7); /* use the port's small waiting room */
    outb(COM1 + 4, 0x0B); /* switch it on */
}

void serial_putc(char c)
{
    while ((inb(COM1 + 5) & 0x20) == 0)
        ; /* wait until the port is ready for the next letter */
    outb(COM1, (uint8_t)c);
}

/* Terminals send arrow keys as three letters: Esc, [, then A/B/C/D. */
static int escape_step;

static int arrow_key(char c)
{
    if (escape_step == 0 && c == 27) {
        escape_step = 1;
        return 1;
    }
    if (escape_step == 1) {
        escape_step = (c == '[') ? 2 : 0;
        return 1;
    }
    if (escape_step == 2) {
        escape_step = 0;
        switch (c) {
        case 'A': input_push(KEY_UP);    break;
        case 'B': input_push(KEY_DOWN);  break;
        case 'C': input_push(KEY_RIGHT); break;
        case 'D': input_push(KEY_LEFT);  break;
        }
        return 1;
    }
    return 0;
}

/* Runs whenever a letter arrives from the terminal. */
static void serial_received(struct registers *regs)
{
    (void)regs;
    while (inb(COM1 + 5) & 0x01) {
        char c = (char)inb(COM1);
        if (arrow_key(c))
            continue;
        if (c == '\r')
            c = '\n';      /* Enter */
        else if (c == 0x7F)
            c = '\b';      /* Backspace */
        input_push(c);
    }
}

void serial_enable_input(void)
{
    irq_set_handler(4, serial_received);
    outb(COM1 + 1, 0x01); /* alert us when a letter arrives */
}
