/* Counts down, napping between numbers, while other tasks keep running. */
#include "lib.h"

int main(void)
{
    for (int i = 5; i > 0; i--) {
        print_number(i);
        print("...\n");
        sleep_ms(500);
    }
    print("Lift off!\n");
    return 0;
}
