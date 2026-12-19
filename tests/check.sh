#!/bin/sh
# Boots the OS in the pretend computer, types commands into it through the
# serial port, and checks that each answer is what we expect.

KERNEL=build/kernel.elf
DISK=build/test-disk.img
QEMU="qemu-system-i386 -kernel $KERNEL -m 128M -display none -serial stdio \
      -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
      -drive file=$DISK,format=raw,if=ide,index=0 \
      -nic user,model=rtl8139"
failed=0

# Gives the next run a brand new, empty disk (the tests never touch your own disk.img).
fresh_disk() {
    dd if=/dev/zero of=$DISK bs=1024 count=1024 2>/dev/null
}

# Types each line, with a short pause, as if a person were typing.
# "\033[A" is the Up arrow key and "\033[D" is Left, as a terminal sends them.
type_lines() {
    sleep 3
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
fresh_disk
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
expect "deleted file is gone"   "Nothing called 'notes.txt'" "$OUT"
expect "uptime counts time"     "clock ticks"              "$OUT"
expect "mem shows memory"       "KB free"                  "$OUT"
expect "unknown command"        "Unknown command 'dance'"  "$OUT"
expect "shutdown says goodbye"  "safe to turn off"         "$OUT"

# --- Run 2: arrow keys, history and tasks taking turns ------------------
OUT=build/check-run2.txt
fresh_disk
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
fresh_disk
type_lines "crash" | timeout 10 $QEMU > "$OUT" 2>&1
expect "crash is caught safely" "Problem: Divide by zero"  "$OUT"

# --- Run 4: programs behind the safety walls -----------------------------
# "\003" is Ctrl+C.
OUT=build/check-run4.txt
fresh_disk
type_lines \
    "mem" \
    "programs" \
    "run hello" \
    "run countdown" \
    "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" \
    "run sneaky" \
    "run rude" \
    "run spinner &" \
    "echo still working" \
    "kill 1" \
    "run spinner" \
    "\003" \
    "mem" \
    "shutdown" \
    | timeout 40 $QEMU > "$OUT" 2>&1

expect "programs are listed"              "tries to read the OS's memory"          "$OUT"
expect "a program runs in restricted mode" "running in restricted mode"            "$OUT"
expect "a program finishes cleanly"       "(hello finished with exit code 0)"      "$OUT"
expect "a program can nap (system call)"  "Lift off!"                              "$OUT"
expect "can't read the OS's memory"       "It tried to use memory that isn't its own" "$OUT"
expect "can't do OS-only things"          "It tried to do something only the OS" "$OUT"
expect "the OS is fine afterwards"        "^still working"                         "$OUT"
expect "a greedy program can be killed"   "Stopped task 1"                         "$OUT"
expect "Ctrl+C stops a program"           "Stopped 'spinner'"                      "$OUT"
# Memory in use at the start and the end of this run should be exactly the same.
if [ "$(grep -a -o '[0-9]* bytes in use' "$OUT" | sort -u | wc -l)" = 1 ]; then
    echo "PASS: programs' memory is given back"
else
    echo "FAIL: programs' memory is given back"
    failed=1
fi
expect "programs are files on the disk"   "hello.app"                              "$OUT"

# --- Runs 5 and 6: files survive a restart -------------------------------
OUT=build/check-run5.txt
fresh_disk
type_lines \
    "disk" \
    "write keep.txt this was saved before the restart" \
    "write gone.txt this one gets deleted" \
    "rm gone.txt" \
    "shutdown" \
    | timeout 20 $QEMU > "$OUT" 2>&1
expect "a new disk is set up"         "Disk found: new and empty"       "$OUT"
expect "disk command describes it"    "Disk: 1024 KB"                   "$OUT"

OUT=build/check-run6.txt
type_lines \
    "ls" \
    "cat keep.txt" \
    "cat gone.txt" \
    "rm hello.app" \
    "shutdown" \
    | timeout 20 $QEMU > "$OUT" 2>&1
expect "the disk is read at start-up" "Disk found: files loaded from it" "$OUT"
expect "a saved file survives"        "^this was saved before the restart" "$OUT"
expect "a deleted file stays deleted" "Nothing called 'gone.txt'"        "$OUT"

# Run 6 deleted hello.app from the disk, so it should be gone now, until it's installed again.
OUT=build/check-run6b.txt
type_lines \
    "run hello" \
    "cat today.app" \
    "install" \
    "run hello" \
    "shutdown" \
    | timeout 20 $QEMU > "$OUT" 2>&1
expect "a deleted program can't run"  "No program called 'hello'"        "$OUT"
expect "cat won't print a program"    "'today.app' is a program, not text" "$OUT"
expect "install puts programs back"   "Installed 9 programs"             "$OUT"
expect "programs load from the disk"  "running in restricted mode"       "$OUT"

# --- Run 7: the real date and time ---------------------------------------
# The pretend clock chip is set to a known moment, so we know what to expect.
OUT=build/check-run7.txt
fresh_disk
type_lines \
    "date" \
    "run today" \
    "shutdown" \
    | timeout 20 $QEMU -rtc base=2030-07-04T12:34:56 > "$OUT" 2>&1
expect "date reads the clock chip"    "Thursday 4 July 2030, 12:3"        "$OUT"
expect "programs can ask for the date" "on day 185 of 365 in 2030"       "$OUT"

# --- Runs 8 and 9: programs that read typing and files --------------------
OUT=build/check-run8.txt
fresh_disk
type_lines \
    "run wc readme.txt" \
    "run guess 42" \
    "50" \
    "abc" \
    "42" \
    "cat guess-best.txt" \
    "run guess &" \
    "run guess" \
    "\003" \
    "echo after" \
    "shutdown" \
    | timeout 25 $QEMU > "$OUT" 2>&1
expect "a program reads a file"          "readme.txt: 1 line, 17 words"     "$OUT"
expect "a program reads typing"          "Too high."                        "$OUT"
expect "a program checks what you type"  "Please type a number"             "$OUT"
expect "a program can be won"            "Got it in 2 tries"                "$OUT"
expect "a program saves a file"          "^2[^0-9]*$"                            "$OUT"
expect "background can't read typing"    "I can only play in the foreground" "$OUT"
expect "Ctrl+C stops a reading program"  "Stopped 'guess'"                  "$OUT"
expect "typing works after Ctrl+C"       "^after"                           "$OUT"

OUT=build/check-run9.txt
type_lines \
    "run guess 7" \
    "q" \
    "shutdown" \
    | timeout 20 $QEMU > "$OUT" 2>&1
expect "a program's file survives"       "Best score so far: 2 tries"       "$OUT"

# --- Run 10: the text editor ---------------------------------------------
OUT=build/check-run10.txt
fresh_disk
type_lines \
    "run edit shopping.txt" \
    "a milk" "a bread" "a eggs" \
    "i 2 apples" \
    "c 4 free-range eggs" \
    "d 1" \
    "d 9" \
    "q" \
    "s" \
    "q" \
    "cat shopping.txt" \
    "run wc shopping.txt" \
    "run edit hello.app" \
    "shutdown" \
    | timeout 25 $QEMU > "$OUT" 2>&1
expect "the editor starts a new file"    "New file. Type h for help."       "$OUT"
expect "the editor checks line numbers"  "There's no line 9"                "$OUT"
expect "the editor warns before losing work" "changes that aren't saved"    "$OUT"
expect "the editor saves"                "Saved 3 lines to shopping.txt"    "$OUT"
expect "inserting and changing lines works" "^free-range eggs"              "$OUT"
expect "the saved file is right"         "shopping.txt: 3 lines, 4 words, 29 bytes" "$OUT"
expect "the editor won't open a program" "That's a program, not text"       "$OUT"

# --- Runs 11 and 12: Tab completion and themes ---------------------------
# "\t" is the Tab key.
OUT=build/check-run11.txt
fresh_disk
type_lines \
    "ech\t hi there" \
    "r\t" \
    "cat rea\t" \
    "run tod\t" \
    "theme purple" \
    "theme pink" \
    "shutdown" \
    | timeout 25 $QEMU > "$OUT" 2>&1
expect "Tab finishes a command"         "^hi there"                       "$OUT"
expect "Tab lists the choices"          "rm  run  reboot"                 "$OUT"
expect "Tab finishes a file name"       "Welcome to Practice OS"          "$OUT"
expect "Tab finishes a program name"    "of the year gone"                "$OUT"
expect "a theme can be chosen"          "Theme set to purple"             "$OUT"
expect "an unknown theme is refused"    "No theme called 'pink'"          "$OUT"

OUT=build/check-run12.txt
type_lines "cat theme.txt" "shutdown" | timeout 20 $QEMU > "$OUT" 2>&1
expect "the theme is remembered"        "^purple"                         "$OUT"

# --- Runs 13 and 14: folders ----------------------------------------------
OUT=build/check-run13.txt
fresh_disk
type_lines \
    "mkdir notes" \
    "mkdir notes" \
    "cd notes" \
    "pwd" \
    "mkdir school" \
    "write school/maths.txt two plus two is four" \
    "cd school" \
    "cat ../../readme.txt" \
    "run wc maths.txt" \
    "mkdir empty" \
    "cd empty" \
    "rm /notes/school/empty" \
    "cd /" \
    "ls notes" \
    "cat notes" \
    "cd readme.txt" \
    "shutdown" \
    | timeout 25 $QEMU > "$OUT" 2>&1
expect "mkdir makes a folder"            "Made the folder notes"               "$OUT"
expect "names can't be used twice"       "already something called 'notes'"   "$OUT"
expect "cd and pwd work"                 "^/notes[^>]*$"                      "$OUT"
expect "the prompt shows the folder"     "/notes/school> "                    "$OUT"
expect "paths with .. work"              "Welcome to Practice OS"             "$OUT"
expect "programs run from any folder"    "maths.txt: 1 line, 5 words"         "$OUT"
expect "a folder you're in can't go"     "You're in that folder"              "$OUT"
expect "ls shows folders"                "school/ *folder"                    "$OUT"
expect "cat refuses a folder"            "'notes' is a folder"                "$OUT"
expect "cd refuses a file"               "'readme.txt' isn't a folder"        "$OUT"

OUT=build/check-run14.txt
type_lines \
    "cat /notes/school/maths.txt" \
    "rm notes" \
    "rm notes/school/maths.txt" \
    "rm notes/school/empty" \
    "rm notes/school" \
    "rm notes" \
    "ls" \
    "shutdown" \
    | timeout 25 $QEMU > "$OUT" 2>&1
expect "folders survive a restart"       "^two plus two is four"              "$OUT"
expect "only empty folders can go"       "The folder 'notes' isn't empty"     "$OUT"
expect "empty folders can be deleted"    "^Deleted notes[^/]*$"               "$OUT"

# --- Run 15: networking through QEMU's pretend router ---------------------
OUT=build/check-run15.txt
fresh_disk
type_lines \
    "net" \
    "ping router 3" \
    "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" "sleep-a-bit" \
    "ping 10.0.2.99 1" \
    "sleep-a-bit" "sleep-a-bit" \
    "ping 10.0.2.15 1" \
    "shutdown" \
    | timeout 30 $QEMU > "$OUT" 2>&1
expect "the network card is found"      "Network card found (RTL8139)"      "$OUT"
expect "net shows the card address"     "Card address:  52:54:00:12:34:56"  "$OUT"
expect "the router answers pings"       "3 of 3 pings answered"             "$OUT"
expect "nobody there means no reply"    "No reply from 10.0.2.99"           "$OUT"
expect "pinging yourself works"         "Reply from 10.0.2.15"              "$OUT"

# --- Run 16: two copies of the OS, joined by a pretend cable --------------
# The second copy takes the address 10.0.2.16, and the first pings it.
OUT=build/check-run16.txt
OTHER=build/check-run16-other.txt
CABLE="rtl8139,netdev=cable"
(sleep 3; printf 'ip 10.0.2.16\r'; sleep 14; printf 'shutdown\r'; sleep 1) | \
    timeout 25 qemu-system-i386 -kernel $KERNEL -m 128M -display none -serial stdio \
        -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
        -netdev socket,id=cable,listen=:4321 -device $CABLE,mac=52:54:00:12:34:57 > "$OTHER" 2>&1 &
sleep 1
(sleep 6; printf 'ping 10.0.2.16 3\r'; sleep 6; printf 'shutdown\r'; sleep 1) | \
    timeout 20 qemu-system-i386 -kernel $KERNEL -m 128M -display none -serial stdio \
        -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
        -netdev socket,id=cable,connect=127.0.0.1:4321 -device $CABLE,mac=52:54:00:12:34:56 > "$OUT" 2>&1
wait
expect "the OS answers pings"           "3 of 3 pings answered"             "$OUT"
expect "the other copy changed address" "IP address is now 10.0.2.16"       "$OTHER"

# --- Run 17: web pages, from a tiny web server on this machine ------------
# QEMU's router (10.0.2.2) leads back to the machine QEMU runs on, so the OS
# can fetch pages from a web server started right here. No internet needed.
WWW=build/www
rm -rf $WWW && mkdir -p $WWW
printf '<html><head><title>Test &amp; Page</title><style>p{color:red}</style></head><body><h1>Hello from the web</h1><p>Fetched by Practice OS.</p><script>alert(1)</script></body></html>' > $WWW/index.html
i=0; while [ $i -lt 100 ]; do echo "line $i of a page big enough to need several TCP pieces"; i=$((i+1)); done > $WWW/big.txt
BIG_SIZE=$(wc -c < $WWW/big.txt)
busybox httpd -f -p 127.0.0.1:8080 -h $WWW &
SERVER=$!
sleep 1
OUT=build/check-run17.txt
fresh_disk
type_lines \
    "host 10.0.2.2" \
    "fetch 10.0.2.2:8080/" \
    "sleep-a-bit" "sleep-a-bit" \
    "fetch 10.0.2.2:8080/big.txt big.txt" \
    "sleep-a-bit" "sleep-a-bit" \
    "run wc big.txt" \
    "fetch 10.0.2.2:8080/missing.html" \
    "sleep-a-bit" "sleep-a-bit" \
    "fetch 10.0.2.2:9" \
    "sleep-a-bit" "sleep-a-bit" \
    "fetch https://example.com" \
    "shutdown" \
    | timeout 40 $QEMU > "$OUT" 2>&1
kill $SERVER 2>/dev/null
expect "an address needs no lookup"     "10.0.2.2 is at 10.0.2.2"            "$OUT"
expect "a web page is fetched"          "The server said: HTTP/1.[01] 200 OK" "$OUT"
expect "the page's title is shown"      "Title: Test & Page"                 "$OUT"
expect "the page is shown as text"      "^Hello from the web"                "$OUT"
expect "scripts aren't shown"           "^Fetched by Practice OS."           "$OUT"
expect "a big page arrives whole"       "big.txt: 100 lines, 1200 words, $BIG_SIZE bytes" "$OUT"
expect "a missing page is reported"     "The server said: HTTP/1.[01] 404"    "$OUT"
expect "a closed port is reported"      "no web server is listening"         "$OUT"
expect "https is explained"             "need encryption"                    "$OUT"
if grep -q "alert(1)\|color:red" "$OUT"; then
    echo "FAIL: scripts and styles are hidden"
    failed=1
else
    echo "PASS: scripts and styles are hidden"
fi

if [ "$failed" = 0 ]; then
    echo "All checks passed."
else
    echo "Some checks failed. See build/check-run*.txt for what the OS printed."
fi
exit $failed
