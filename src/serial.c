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

/* Runs whenever a letter arrives from the terminal. */
static void serial_received(struct registers *regs)
{
    (void)regs;
    while (inb(COM1 + 5) & 0x01) {
        char c = (char)inb(COM1);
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
