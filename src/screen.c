#include "screen.h"
#include "ports.h"

/* The screen's letters live at this fixed spot in memory. Each one is a letter plus a colour. */
static volatile uint16_t *const SCREEN = (uint16_t *)0xB8000;
enum { WIDTH = 80, HEIGHT = 25 };

static int row, col;
static uint8_t colour = COLOUR_NORMAL;
static uint8_t theme = 0x1; /* the background colour: blue to start with */

/* The colours in screen.h are all "on blue". A theme swaps that blue for its own colour. */
static uint8_t themed(uint8_t c)
{
    return (c >> 4) == 0x1 ? (uint8_t)(theme << 4 | (c & 0x0F)) : c;
}

static uint16_t cell(char c)
{
    return (uint16_t)(unsigned char)c | (uint16_t)colour << 8;
}

/* Moves the blinking cursor to where the next letter will go. */
static void move_cursor(void)
{
    uint16_t pos = (uint16_t)(row * WIDTH + col);
    outb(0x3D4, 0x0F);
    outb(0x3D5, (uint8_t)(pos & 0xFF));
    outb(0x3D4, 0x0E);
    outb(0x3D5, (uint8_t)(pos >> 8));
}

/* When we run out of room, push every line up by one and clear the bottom line. */
static void scroll(void)
{
    for (int i = 0; i < WIDTH * (HEIGHT - 1); i++)
        SCREEN[i] = SCREEN[i + WIDTH];
    for (int i = WIDTH * (HEIGHT - 1); i < WIDTH * HEIGHT; i++)
        SCREEN[i] = cell(' ');
    row = HEIGHT - 1;
}

void screen_clear(void)
{
    for (int i = 0; i < WIDTH * HEIGHT; i++)
        SCREEN[i] = cell(' ');
    row = col = 0;
    move_cursor();
}

void screen_init(void)
{
    colour = themed(COLOUR_NORMAL);
    screen_clear();
}

void screen_set_theme(uint8_t background)
{
    /* Repaint everything that has the old background. */
    for (int i = 0; i < WIDTH * HEIGHT; i++) {
        uint16_t c = SCREEN[i];
        if (((c >> 12) & 0x0F) == theme)
            SCREEN[i] = (uint16_t)((c & 0x0FFF) | (uint16_t)background << 12);
    }
    if ((colour >> 4) == theme)
        colour = (uint8_t)(background << 4 | (colour & 0x0F));
    theme = background;
}

void screen_set_colour(uint8_t new_colour)
{
    colour = themed(new_colour);
}

void screen_cursor_left(void)
{
    if (col > 0) {
        col--;
    } else if (row > 0) {
        row--;
        col = WIDTH - 1;
    }
    move_cursor();
}

void screen_write_at(int at_row, int at_col, const char *text, uint8_t text_colour)
{
    for (int c = at_col; *text && c < WIDTH; c++, text++)
        SCREEN[at_row * WIDTH + c] = (uint16_t)(unsigned char)*text | (uint16_t)themed(text_colour) << 8;
}

void screen_putc(char c)
{
    switch (c) {
    case '\n':
        col = 0;
        row++;
        break;
    case '\r':
        col = 0;
        break;
    case '\t':
        col = (col + 4) & ~3;
        break;
    case '\b': /* step back and rub out the letter */
        if (col > 0) {
            col--;
        } else if (row > 0) {
            row--;
            col = WIDTH - 1;
        }
        SCREEN[row * WIDTH + col] = cell(' ');
        break;
    default:
        SCREEN[row * WIDTH + col] = cell(c);
        col++;
    }

    if (col >= WIDTH) {
        col = 0;
        row++;
    }
    if (row >= HEIGHT)
        scroll();
    move_cursor();
}
