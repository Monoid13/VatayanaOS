#!/bin/sh
# Boots the OS in the pretend computer, types commands into it through the
# serial port, and checks that each answer is what we expect.

KERNEL=build/kernel.elf
QEMU="qemu-system-i386 -kernel $KERNEL -m 128M -display none -serial stdio \
      -device isa-debug-exit,iobase=0xf4,iosize=0x04"
failed=0

# Types each line, with a short pause, as if a person were typing.
# "\033[A" is the Up arrow key and "\033[D" is Left, as a terminal sends them.
type_lines() {
    sleep 2
    for line in "$@"; do
        printf "$line\r"
        sleep 0.5
    done
    sleep 2
}

expect() {
    if grep -q "$2" "$3"; then
        echo "PASS: $1"
    else
        echo "FAIL: $1 (expected to see: $2)"
        failed=1
    fi
}

# --- Run 1: everyday commands -------------------------------------------
OUT=build/check-run1.txt
type_lines \
    "help" \
    "echo testing 1 2 3" \
    "write notes.txt hello world" \
    "cat notes.txt" \
    "ls" \
    "rm notes.txt" \
    "cat notes.txt" \
    "uptime" \
    "mem" \
    "dance" \
    "shutdown" \
    | timeout 20 $QEMU > "$OUT" 2>&1

expect "starts up"              "Hello from Practice OS"   "$OUT"
expect "finds memory"           "Memory manager ([0-9]* MB found"   "$OUT"
expect "help lists commands"    "Commands you can type"    "$OUT"
expect "echo repeats text"      "^testing 1 2 3"           "$OUT"
expect "write saves a file"     "Saved notes.txt"          "$OUT"
expect "cat shows the file"     "^hello world"             "$OUT"
expect "ls lists files"         "readme.txt"               "$OUT"
expect "rm deletes a file"      "Deleted notes.txt"        "$OUT"
expect "deleted file is gone"   "No file called 'notes.txt'" "$OUT"
expect "uptime counts time"     "clock ticks"              "$OUT"
expect "mem shows memory"       "KB free"                  "$OUT"
expect "unknown command"        "Unknown command 'dance'"  "$OUT"
expect "shutdown says goodbye"  "safe to turn off"         "$OUT"

# --- Run 2: arrow keys, history and tasks taking turns ------------------
OUT=build/check-run2.txt
type_lines \
    "echo again" \
    "\033[A" \
    "echo ac\033[Db" \
    "history" \
    "clock" \
    "primes" \
    "ps" \
    "kill 0" \
    "clock" \
    "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" \
    "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" \
    "cat primes.txt" \
    "shutdown" \
    | timeout 40 $QEMU > "$OUT" 2>&1

if [ "$(grep -c '^again' "$OUT")" -ge 2 ]; then
    echo "PASS: Up arrow repeats the last command"
else
    echo "FAIL: Up arrow repeats the last command"
    failed=1
fi
expect "Left arrow edits a line"   "^abc"                         "$OUT"
expect "history lists commands"    "2  echo abc"                  "$OUT"
expect "clock starts as a task"    "Clock started as task 1"      "$OUT"
expect "primes starts as a task"   "Started task 2"               "$OUT"
expect "ps lists the tasks"        "2   primes"                   "$OUT"
expect "the shell can't be killed" "it can't be stopped"          "$OUT"
expect "clock stops"               "Clock stopped"                "$OUT"
expect "background task finishes"  "There are 348513 primes"      "$OUT"

# --- Run 3: the safety net ----------------------------------------------
OUT=build/check-run3.txt
type_lines "crash" | timeout 10 $QEMU > "$OUT" 2>&1
expect "crash is caught safely" "Problem: Divide by zero"  "$OUT"

if [ "$failed" = 0 ]; then
    echo "All checks passed."
else
    echo "Some checks failed. See build/check-run*.txt for what the OS printed."
fi
exit $failed
