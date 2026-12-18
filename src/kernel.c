/* The kernel: the core of the OS. For now it just says hello. */

#include <stdint.h>

/* --- Talking to the screen ----------------------------------------- */

/* The screen's text lives at this fixed place in memory: 80 x 25 letters. */
static volatile uint16_t *const SCREEN = (uint16_t *)0xB8000;
enum { WIDTH = 80, HEIGHT = 25 };
enum { WHITE_ON_BLUE = 0x1F, GREEN_ON_BLUE = 0x1A };

static int row = 0, col = 0;

static void screen_clear(uint8_t colour)
{
    for (int i = 0; i < WIDTH * HEIGHT; i++)
        SCREEN[i] = (uint16_t)' ' | (uint16_t)colour << 8;
}

static void screen_print(const char *text, uint8_t colour)
{
    for (; *text; text++) {
        if (*text == '\n') {
            row++;
            col = 0;
            continue;
        }
        SCREEN[row * WIDTH + col] = (uint16_t)*text | (uint16_t)colour << 8;
        if (++col == WIDTH) {
            col = 0;
            row++;
        }
    }
}

/* --- Talking to the serial port (shows up in your terminal) -------- */

#define COM1 0x3F8

static inline void out_byte(uint16_t port, uint8_t value)
{
    __asm__ volatile ("outb %0, %1" : : "a"(value), "Nd"(port));
}

static inline uint8_t in_byte(uint16_t port)
{
    uint8_t value;
    __asm__ volatile ("inb %1, %0" : "=a"(value) : "Nd"(port));
    return value;
}

static void serial_print(const char *text)
{
    for (; *text; text++) {
        while ((in_byte(COM1 + 5) & 0x20) == 0)
            ; /* wait until the port is ready for the next letter */
        out_byte(COM1, (uint8_t)*text);
    }
}

/* --- Print to both at once ------------------------------------------ */

static void print(const char *text, uint8_t colour)
{
    screen_print(text, colour);
    serial_print(text);
}

/* --- Where the OS starts -------------------------------------------- */

void kernel_main(void)
{
    screen_clear(WHITE_ON_BLUE);
    print("Hello from Practice OS!\n", WHITE_ON_BLUE);
    print("The computer started and my kernel is running.\n", GREEN_ON_BLUE);
}
