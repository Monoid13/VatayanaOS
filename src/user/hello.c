/* A friendly first program, running in restricted mode. */
#include "lib.h"

int main(void)
{
    print("Hello from a program! I'm task ");
    print_number(my_id());
    print(", running in restricted mode in my own private memory.\n");
    print("I can only reach the screen by asking the OS (a system call).\n");
    return 0;
}
