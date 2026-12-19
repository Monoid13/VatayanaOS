/*
 * The tiny toolkit every program uses. Programs run in restricted mode, so
 * the only way they can do anything useful is to ask the OS with a system
 * call: put the request number in eax, the details in ebx/ecx, and knock
 * on the door with "int $0x80".
 */
#ifndef USER_LIB_H
#define USER_LIB_H

#include <stdint.h>

static inline int syscall(int number, int a, int b)
{
    int result;
    __asm__ volatile ("int $0x80" : "=a"(result) : "a"(number), "b"(a), "c"(b) : "memory");
    return result;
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
