/* The real-time clock: a little battery-powered chip that keeps the date and time,
   even while the computer is off. */
#ifndef RTC_H
#define RTC_H

#include <stdint.h>

struct date_time {
    uint32_t year, month, day;      /* month 1-12, day 1-31 */
    uint32_t hour, minute, second;  /* 24-hour clock */
    uint32_t weekday;               /* 0 = Sunday ... 6 = Saturday */
};

void        rtc_read(struct date_time *now);
const char *rtc_weekday_name(uint32_t weekday);
const char *rtc_month_name(uint32_t month);

#endif
