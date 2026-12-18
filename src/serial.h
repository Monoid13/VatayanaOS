/* The serial port: an old cable socket. QEMU connects it to your terminal. */
#ifndef SERIAL_H
#define SERIAL_H

void serial_init(void);           /* get the port ready to send */
void serial_enable_input(void);   /* start listening for letters typed in the terminal */
void serial_putc(char c);

#endif
