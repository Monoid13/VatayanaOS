/* Asks the OS for the date, then works out how much of the year has gone by. */
#include "lib.h"

static int is_leap(int year)
{
    return (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
}

int main(void)
{
    static const int days_in_month[12] = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };
    struct date_time now;
    if (get_date(&now) != 0) {
        print("The OS wouldn't tell me the date.\n");
        return 1;
    }

    int day_of_year = (int)now.day;
    for (int m = 1; m < (int)now.month; m++)
        day_of_year += days_in_month[m - 1] + (m == 2 && is_leap((int)now.year));
    int days_in_year = is_leap((int)now.year) ? 366 : 365;

    print("The OS says it's ");
    print_two_digits((int)now.hour);
    print(":");
    print_two_digits((int)now.minute);
    print(" on day ");
    print_number(day_of_year);
    print(" of ");
    print_number(days_in_year);
    print(" in ");
    print_number((int)now.year);
    print(".\nThat's ");
    print_number(day_of_year * 100 / days_in_year);
    print("% of the year gone, and ");
    print_number(days_in_year - day_of_year);
    print(" days to go.\n");
    return 0;
}
