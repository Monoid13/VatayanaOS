/* Keeps busy forever, to show that one greedy program can't freeze the OS. */
#include "lib.h"

int main(void)
{
    print("Spinning forever, never giving up the processor. You can still type!\n");
    for (;;)
        ;
    return 0;
}
