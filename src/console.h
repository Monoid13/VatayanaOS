/* Printing: sends text to the screen and the serial port at the same time. */
#ifndef CONSOLE_H
#define CONSOLE_H

#include <stdint.h>

void console_putc(char c);
void console_cursor_left(void);
void console_write(const char *text);
void console_set_colour(uint8_t colour);
void kprintf(const char *format, ...);

#endif
