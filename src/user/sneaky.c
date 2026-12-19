/* Tries to peek at the OS's memory. The safety wall should stop it. */
#include "lib.h"

int main(void)
{
    print("I'm going to try to read the OS's memory at 0x100000...\n");
    volatile int *os_memory = (volatile int *)0x100000;
    int stolen = *os_memory;   /* paging marks this "OS only": the processor refuses */
    print("I got in! This line should never be printed.\n");
    return stolen;
}
