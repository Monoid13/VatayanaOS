#include "rtc.h"
#include "ports.h"
#include "interrupts.h"

/*
 * The clock chip (part of the "CMOS" chip) is read one setting at a time:
 * write the setting's number to port 0x70, then read its value from 0x71.
 *
 *   0 seconds   2 minutes   4 hours   7 day   8 month   9 year (two digits)
 *
 * Two catches:
 *  - The chip updates itself once a second. Reading halfway through an
 *    update could give, say, 12:59 with the wrong hour. So we wait until it
 *    isn't updating, and read everything twice until both readings match.
 *  - Many chips store numbers as "BCD": each half of the byte is one decimal
 *    digit, so 0x59 means 59, not 89. Setting 0x0B says which way it's stored.
 */

#define CMOS_SELECT 0x70
#define CMOS_VALUE  0x71

static uint8_t read_setting(uint8_t number)
{
    outb(CMOS_SELECT, number);
    return inb(CMOS_VALUE);
}

static int updating(void)
{
    return read_setting(0x0A) & 0x80;
}

static uint32_t from_bcd(uint8_t value)
{
    return (uint32_t)(value >> 4) * 10 + (value & 0x0F);
}

/* Which day of the week a date falls on (0 = Sunday). A well-known short formula. */
static uint32_t day_of_week(uint32_t year, uint32_t month, uint32_t day)
{
    static const uint32_t offsets[12] = { 0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4 };
    if (month < 3)
        year--;
    return (year + year / 4 - year / 100 + year / 400 + offsets[month - 1] + day) % 7;
}

void rtc_read(struct date_time *now)
{
    uint8_t first[6], second[6];
    static const uint8_t settings[6] = { 0x00, 0x02, 0x04, 0x07, 0x08, 0x09 };

    uint32_t flags = irq_save(); /* nobody else may use the chip's ports meanwhile */
    do {
        while (updating())
            ;
        for (int i = 0; i < 6; i++)
            first[i] = read_setting(settings[i]);
        while (updating())
            ;
        for (int i = 0; i < 6; i++)
            second[i] = read_setting(settings[i]);
    } while (first[0] != second[0] || first[1] != second[1] || first[2] != second[2] ||
             first[3] != second[3] || first[4] != second[4] || first[5] != second[5]);
    uint8_t format = read_setting(0x0B);
    irq_restore(flags);

    int binary = format & 0x04;
    int twenty_four_hour = format & 0x02;
    uint8_t hour_byte = second[2];
    int pm = hour_byte & 0x80;  /* on a 12-hour clock, the top bit means PM */
    hour_byte &= 0x7F;

    now->second = binary ? second[0] : from_bcd(second[0]);
    now->minute = binary ? second[1] : from_bcd(second[1]);
    now->hour   = binary ? hour_byte : from_bcd(hour_byte);
    now->day    = binary ? second[3] : from_bcd(second[3]);
    now->month  = binary ? second[4] : from_bcd(second[4]);
    now->year   = 2000 + (binary ? second[5] : from_bcd(second[5]));

    if (!twenty_four_hour) {
        now->hour %= 12;
        if (pm)
            now->hour += 12;
    }
    if (now->month < 1 || now->month > 12)
        now->month = 1;
    now->weekday = day_of_week(now->year, now->month, now->day);
}

const char *rtc_weekday_name(uint32_t weekday)
{
    static const char *const names[7] = {
        "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
    };
    return names[weekday % 7];
}

const char *rtc_month_name(uint32_t month)
{
    static const char *const names[12] = {
        "January", "February", "March", "April", "May", "June", "July",
        "August", "September", "October", "November", "December",
    };
    return names[(month - 1) % 12];
}
