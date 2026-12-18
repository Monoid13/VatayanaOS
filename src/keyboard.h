/* The keyboard, plus a small waiting line of typed letters. */
#ifndef KEYBOARD_H
#define KEYBOARD_H

void keyboard_init(void);
void input_push(char c);   /* add a typed letter to the line (keyboard or serial port) */
char input_getchar(void);  /* wait for and take the next typed letter */

#endif
