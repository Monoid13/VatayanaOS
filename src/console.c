#include <stdarg.h>
#include "console.h"
#include "screen.h"
#include "serial.h"
#include "interrupts.h"

void console_cursor_left(void)
{
    uint32_t flags = irq_save();
    screen_cursor_left();
    serial_putc('\b');
    irq_restore(flags);
}

void console_putc(char c)
{
    uint32_t flags = irq_save();
    screen_putc(c);
    if (c == '\n') {
        serial_putc('\r');
        serial_putc('\n');
    } else if (c == '\b') {
        serial_putc('\b');  /* back, */
        serial_putc(' ');   /* rub out, */
        serial_putc('\b');  /* back again */
    } else {
        serial_putc(c);
    }
    irq_restore(flags);
}

void console_write(const char *text)
{
    while (*text)
        console_putc(*text++);
}

void console_set_colour(uint8_t colour)
{
    screen_set_colour(colour);
}

static void print_number(unsigned int value, unsigned int base)
{
    char digits[12];
    int i = 0;
    do {
        unsigned int d = value % base;
        digits[i++] = (char)(d < 10 ? '0' + d : 'a' + d - 10);
        value /= base;
    } while (value);
    while (i--)
        console_putc(digits[i]);
}

/* A small home-made printf. Understands %s %c %d %u %x and %%. */
void kprintf(const char *format, ...)
{
    va_list args;
    va_start(args, format);

    for (const char *p = format; *p; p++) {
        if (*p != '%') {
            console_putc(*p);
            continue;
        }
        switch (*++p) {
        case 's': {
            const char *s = va_arg(args, const char *);
            console_write(s ? s : "(null)");
            break;
        }
        case 'c':
            console_putc((char)va_arg(args, int));
            break;
        case 'd': {
            int v = va_arg(args, int);
            if (v < 0) {
                console_putc('-');
                print_number(0u - (unsigned int)v, 10);
            } else {
                print_number((unsigned int)v, 10);
            }
            break;
        }
        case 'u':
            print_number(va_arg(args, unsigned int), 10);
            break;
        case 'x':
            print_number(va_arg(args, unsigned int), 16);
            break;
        case '%':
            console_putc('%');
            break;
        case '\0':
            p--;
            break;
        default:
            console_putc('%');
            console_putc(*p);
        }
    }
    va_end(args);
}
