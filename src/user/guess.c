/*
 * A guessing game. It reads your typing (system call 6) and remembers your
 * best score in a file (system calls 7 and 8), so the record survives a restart.
 * Usage: run guess        (the OS picks a number)
 *        run guess 42     (a friend picks it)
 */
#include "lib.h"

#define BEST_FILE "guess-best.txt"

int main(void)
{
    char line[32];
    char saved[16];

    int best = -1;
    int length = read_file(BEST_FILE, saved, sizeof(saved) - 1);
    if (length > 0) {
        saved[length] = '\0';
        best = parse_number(saved);
    }

    /* A friend can pick the number: "run guess 42". Otherwise the clock's tick
       count makes a good enough random number. */
    char args[16];
    int secret = -1;
    if (get_args(args, sizeof(args)) > 0)
        secret = parse_number(args);
    if (secret < 1 || secret > 100)
        secret = ticks() % 100 + 1;

    print("I'm thinking of a number from 1 to 100. Type q to give up.\n");
    if (best > 0) {
        print("Best score so far: ");
        print_number(best);
        print(" tries.\n");
    }

    for (int tries = 1;; tries++) {
        print("Your guess: ");
        if (read_line(line, sizeof(line)) < 0) {
            print("I can only play in the foreground (run guess, without &).\n");
            return 1;
        }
        if (line[0] == 'q') {
            print("It was ");
            print_number(secret);
            print(". Better luck next time!\n");
            return 0;
        }

        int guess = parse_number(line);
        if (guess < 1 || guess > 100) {
            print("Please type a number from 1 to 100.\n");
            tries--;
        } else if (guess < secret) {
            print("Too low.\n");
        } else if (guess > secret) {
            print("Too high.\n");
        } else {
            print("Got it in ");
            print_number(tries);
            print(tries == 1 ? " try!\n" : " tries!\n");
            if (best < 0 || tries < best) {
                /* Turn the score into text and save it. */
                char text[12];
                int n = 0;
                char digits[12];
                int v = tries;
                do { digits[n++] = (char)('0' + v % 10); v /= 10; } while (v);
                for (int i = 0; i < n; i++)
                    text[i] = digits[n - 1 - i];
                if (write_file(BEST_FILE, text, n) == 0)
                    print("That's a new best score! Saved in " BEST_FILE ".\n");
            }
            return 0;
        }
    }
}
