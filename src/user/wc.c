/* Word count: reads a file (system call 7) and counts its lines, words and bytes.
   Usage: run wc <file> */
#include "lib.h"

static char text[16384]; /* room for the biggest file the OS allows */

int main(void)
{
    char name[40];
    if (get_args(name, sizeof(name)) <= 0) {
        print("Which file? Try: run wc readme.txt\n");
        return 1;
    }

    int size = read_file(name, text, sizeof(text));
    if (size < 0) {
        print("No file called '");
        print(name);
        print("'.\n");
        return 1;
    }

    int lines = 0, words = 0, in_word = 0;
    for (int i = 0; i < size; i++) {
        char c = text[i];
        if (c == '\n')
            lines++;
        if (c == ' ' || c == '\n' || c == '\t') {
            in_word = 0;
        } else if (!in_word) {
            in_word = 1;
            words++;
        }
    }
    if (size > 0 && text[size - 1] != '\n')
        lines++; /* the last line doesn't end with a line break */

    print(name);
    print(": ");
    print_number(lines);
    print(lines == 1 ? " line, " : " lines, ");
    print_number(words);
    print(words == 1 ? " word, " : " words, ");
    print_number(size);
    print(size == 1 ? " byte\n" : " bytes\n");
    return 0;
}
