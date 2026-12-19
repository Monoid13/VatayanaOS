/* The screen: 80 x 25 coloured letters. */
#ifndef SCREEN_H
#define SCREEN_H

#include <stdint.h>

enum {
    COLOUR_NORMAL  = 0x1F, /* white on blue */
    COLOUR_GOOD    = 0x1A, /* green on blue */
    COLOUR_HEADING = 0x1E, /* yellow on blue */
    COLOUR_ERROR   = 0x4F, /* white on red */
    COLOUR_CLOCK   = 0xE1, /* blue on yellow */
};

void screen_init(void);
void screen_clear(void);
void screen_set_colour(uint8_t colour);
void screen_putc(char c);
void screen_set_theme(uint8_t background); /* swap the blue background for another colour */
void screen_cursor_left(void);                                  /* move back without rubbing out */
void screen_write_at(int row, int col, const char *text, uint8_t colour); /* leaves the cursor alone */

#endif
