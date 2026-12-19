/*
 * The tiny toolkit every program uses. Programs run in restricted mode, so
 * the only way they can do anything useful is to ask the OS with a system
 * call: put the request number in eax, the details in ebx/ecx, and knock
 * on the door with "int $0x80".
 */
#ifndef USER_LIB_H
#define USER_LIB_H

#include <stdint.h>

static inline int syscall3(int number, int a, int b, int c)
{
    int result;
    __asm__ volatile ("int $0x80" : "=a"(result) : "a"(number), "b"(a), "c"(b), "d"(c) : "memory");
    return result;
}

static inline int syscall(int number, int a, int b)
{
    return syscall3(number, a, b, 0);
}

static inline void exit_program(int code)         { syscall(0, code, 0); for (;;) ; }
static inline int  ticks(void)             { return syscall(2, 0, 0); }
static inline void sleep_ms(int ms)        { syscall(3, ms, 0); }
static inline int  my_id(void)             { return syscall(4, 0, 0); }

/* The same layout the OS uses (src/rtc.h). */
struct date_time {
    uint32_t year, month, day, hour, minute, second, weekday;
};
static inline int  get_date(struct date_time *now) { return syscall(5, (int)now, 0); }

/* Waits for a line of typing. Returns its length, or -1 if not allowed (in the background). */
static inline int read_line(char *buffer, int room)  { return syscall(6, (int)buffer, room); }

/* Reads a file into buffer. Returns how many bytes, or -1 if there's no such file. */
static inline int read_file(const char *name, char *buffer, int room)
{
    return syscall3(7, (int)name, (int)buffer, room);
}

/* Saves data as a file. Returns 0 if it worked. */
static inline int write_file(const char *name, const char *data, int length)
{
    return syscall3(8, (int)name, (int)data, length);
}

/* What was typed after the program's name, e.g. "readme.txt" in "run wc readme.txt". */
static inline int get_args(char *buffer, int room) { return syscall(9, (int)buffer, room); }

/* Turns "42" into 42. Returns -1 if it isn't a number. */
static inline int parse_number(const char *text)
{
    int value = 0, digits = 0;
    while (*text == ' ')
        text++;
    for (; *text >= '0' && *text <= '9'; text++, digits++)
        value = value * 10 + (*text - '0');
    while (*text == ' ')
        text++;
    return (digits == 0 || digits > 6 || *text != '\0') ? -1 : value;
}

static inline void print(const char *text)
{
    int length = 0;
    while (text[length])
        length++;
    syscall(1, (int)text, length);
}

static inline void print_number(int value)
{
    char digits[12];
    int i = 11;
    int negative = value < 0;
    unsigned int v = negative ? 0u - (unsigned int)value : (unsigned int)value;
    digits[i] = '\0';
    do {
        digits[--i] = (char)('0' + v % 10);
        v /= 10;
    } while (v);
    if (negative)
        digits[--i] = '-';
    print(&digits[i]);
}

/* Prints a number as two digits, like 07. */
static inline void print_two_digits(int value)
{
    char text[3] = { (char)('0' + value / 10 % 10), (char)('0' + value % 10), '\0' };
    print(text);
}

int main(void);

/* Where every program starts: run main, then tell the OS we're finished. */
__attribute__((section(".text.start"), used))
void _start(void)
{
    exit_program(main());
}

#endif
