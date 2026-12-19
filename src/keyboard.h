/* The keyboard, plus a small waiting line of typed letters. */
#ifndef KEYBOARD_H
#define KEYBOARD_H

/* Arrow keys aren't letters, so we give them special codes of their own. */
enum {
    KEY_UP    = 0x11,
    KEY_DOWN  = 0x12,
    KEY_LEFT  = 0x13,
    KEY_RIGHT = 0x14,
    KEY_CTRL_C = 0x03, /* Ctrl+C: "stop that!" */
};

void keyboard_init(void);
void input_push(char c);   /* add a typed letter to the line (keyboard or serial port) */
char input_getchar(void);  /* wait for and take the next typed letter */
int  input_try_getchar(void); /* take the next typed letter, or -1 if there isn't one */
int  input_take_ctrl_c(void);  /* 1 if Ctrl+C was pressed (and remove it); other typing is left alone */

#endif
