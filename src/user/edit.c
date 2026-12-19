/*
 * A small line-by-line text editor, in the style of the very first editors.
 * Usage: run edit <file>
 *
 * It keeps the file as a list of lines in its own memory, changes them as
 * you ask, and only writes the file back when you save. Everything goes
 * through system calls: reading the file, reading your typing, saving.
 */
#include "lib.h"

#define MAX_LINES  200
#define LINE_ROOM  80
#define FILE_ROOM  16384

static char lines[MAX_LINES][LINE_ROOM];
static int line_count;
static char file[FILE_ROOM];
static char name[40];
static int changed;

static void copy_text(char *to, const char *from, int room)
{
    int i = 0;
    for (; from[i] && i + 1 < room; i++)
        to[i] = from[i];
    to[i] = '\0';
}

/* Splits the file's text into lines. */
static void load(void)
{
    int size = read_file(name, file, FILE_ROOM - 1);
    if (size < 0) {
        print("New file. Type h for help.\n");
        return;
    }
    file[size] = '\0';
    if (size >= 4 && file[0] == 'A' && file[1] == 'P' && file[2] == 'P' && file[3] == '1') {
        print("That's a program, not text, so it can't be edited.\n");
        exit_program(1);
    }
    int column = 0;
    for (int i = 0; i < size && line_count < MAX_LINES; i++) {
        if (file[i] == '\n') {
            lines[line_count][column] = '\0';
            line_count++;
            column = 0;
        } else if (column + 1 < LINE_ROOM) {
            lines[line_count][column++] = file[i];
        }
    }
    if (column > 0 && line_count < MAX_LINES) {
        lines[line_count][column] = '\0';
        line_count++;
    }
    print_number(line_count);
    print(line_count == 1 ? " line loaded. Type h for help.\n" : " lines loaded. Type h for help.\n");
}

/* Joins the lines back into one text, with a line break after each, and saves it. */
static void save(void)
{
    int size = 0;
    for (int i = 0; i < line_count; i++) {
        for (int j = 0; lines[i][j] && size < FILE_ROOM - 1; j++)
            file[size++] = lines[i][j];
        if (size < FILE_ROOM - 1)
            file[size++] = '\n';
    }
    if (write_file(name, file, size) == 0) {
        print("Saved ");
        print_number(line_count);
        print(line_count == 1 ? " line to " : " lines to ");
        print(name);
        print(".\n");
        changed = 0;
    } else {
        print("Couldn't save. (Programs aren't allowed to change .app files.)\n");
    }
}

static void list(void)
{
    if (line_count == 0)
        print("(the file is empty)\n");
    for (int i = 0; i < line_count; i++) {
        if (i + 1 < 10)
            print(" ");
        print_number(i + 1);
        print("  ");
        print(lines[i]);
        print("\n");
    }
}

static void help(void)
{
    print("  l              list the lines, with their numbers\n");
    print("  a <text>       add a line at the end\n");
    print("  i <n> <text>   insert a line before line n\n");
    print("  c <n> <text>   change line n\n");
    print("  d <n>          delete line n\n");
    print("  s              save\n");
    print("  q              quit (type q twice to quit without saving)\n");
}

/* Reads "<n> <text>" from a command: the line number and the text after it. */
static int line_number(char *rest, char **text)
{
    int n = 0, digits = 0;
    while (*rest == ' ')
        rest++;
    for (; *rest >= '0' && *rest <= '9'; rest++, digits++)
        n = n * 10 + (*rest - '0');
    if (*rest == ' ')
        rest++;
    *text = rest;
    return digits ? n : -1;
}

static int check_number(int n, int allow_end)
{
    int last = allow_end ? line_count + 1 : line_count;
    if (n < 1 || n > last) {
        print("There's no line ");
        if (n >= 0)
            print_number(n);
        print(". Type l to see the line numbers.\n");
        return 0;
    }
    return 1;
}

int main(void)
{
    if (get_args(name, sizeof(name)) <= 0) {
        print("Which file? Try: run edit notes.txt\n");
        return 1;
    }
    load();

    char command[LINE_ROOM + 8];
    int quit_warned = 0;
    for (;;) {
        print("edit> ");
        if (read_line(command, sizeof(command)) < 0) {
            print("The editor only works in the foreground.\n");
            return 1;
        }
        char *text;
        int n;
        char what = command[0];
        char *rest = command[0] ? command + 1 : command;
        if (what != 'q')
            quit_warned = 0;

        if (what == 'h') {
            help();
        } else if (what == 'l') {
            list();
        } else if (what == 'a') {
            if (line_count >= MAX_LINES) {
                print("The file is full.\n");
                continue;
            }
            if (*rest == ' ')
                rest++;
            copy_text(lines[line_count++], rest, LINE_ROOM);
            changed = 1;
        } else if (what == 'i') {
            n = line_number(rest, &text);
            if (!check_number(n, 1))
                continue;
            if (line_count >= MAX_LINES) {
                print("The file is full.\n");
                continue;
            }
            for (int i = line_count; i >= n; i--)
                copy_text(lines[i], lines[i - 1], LINE_ROOM);
            copy_text(lines[n - 1], text, LINE_ROOM);
            line_count++;
            changed = 1;
        } else if (what == 'c') {
            n = line_number(rest, &text);
            if (!check_number(n, 0))
                continue;
            copy_text(lines[n - 1], text, LINE_ROOM);
            changed = 1;
        } else if (what == 'd') {
            n = line_number(rest, &text);
            if (!check_number(n, 0))
                continue;
            for (int i = n - 1; i + 1 < line_count; i++)
                copy_text(lines[i], lines[i + 1], LINE_ROOM);
            line_count--;
            changed = 1;
        } else if (what == 's') {
            save();
        } else if (what == 'q') {
            if (changed && !quit_warned) {
                print("You have changes that aren't saved. Type s to save, or q again to throw them away.\n");
                quit_warned = 1;
                continue;
            }
            return 0;
        } else if (what != '\0') {
            print("I don't know that one. Type h for help.\n");
        }
    }
}
