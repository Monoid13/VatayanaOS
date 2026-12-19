/* Tries to switch off interrupts, something only the OS may do. */
#include "lib.h"

int main(void)
{
    print("I'm going to try to switch off interrupts and take over the computer...\n");
    __asm__ volatile ("cli");  /* level 3 isn't allowed to: the processor refuses */
    print("I took over! This line should never be printed.\n");
    return 1;
}
