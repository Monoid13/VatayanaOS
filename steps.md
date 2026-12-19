# Steps: how this OS was made

This guide covers every step of building Practice OS, from an empty folder to a small working operating system you can type commands into. It's written in plain language: each step says what to do and why.

At the end you'll have an OS that:

- starts the computer and shows a blue screen
- lets you type on the keyboard, with a blinking cursor and scrolling
- keeps time with a ticking clock, and knows the real date and time
- hands out memory and takes it back
- saves files and folders to a (pretend) hard disk, so they survive a restart
- has a command line with 31 commands, arrow keys, history, Tab completion and colour themes
- runs several tasks at once, taking turns on the processor
- loads programs from files on the disk and runs them behind safety walls, each in its own private memory
- has programs that read your typing and files, like a guessing game that remembers your best score and a text editor
- has a network card driver, can ping other computers and answer their pings, look up names, and fetch real web pages from the internet
- catches crashes safely instead of going haywire

It runs on QEMU, a pretend computer, so nothing real can break. Docker holds all the tools.

The steps follow the order on the flowchart: **Stage 1** wakes the computer up, **Stage 2** builds the core, **Stage 3** adds the parts you use, **Stage 4** adds upgrades on top, and **Stage 5** makes it nicer to use.

---

## Stage 0: Get your tools

### Step 1: Install Docker

**What:** Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Mac or Windows) or Docker Engine (Linux).

**Why:** Building an OS needs special tools. Docker puts them all in one sealed box, so you don't have to install them on your own computer, and they're the same for everyone.

### Step 2: Make the toolbox (`Dockerfile`)

**What:** A file listing the tools to put in the box:

| Tool | What it does |
|---|---|
| `gcc-i686-linux-gnu` | Turns our C code into instructions for a classic 32-bit PC |
| `binutils-i686-linux-gnu` | Glues the pieces together into one finished OS file |
| `qemu-system-x86` | The pretend computer we run the OS on |
| `make` | Runs our recipes so we don't type long commands |
| `busybox` | Only for the tests: a tiny web server for the OS to fetch pages from (Step 29) |

**Do it** (once), from the project folder:

```bash
docker build -t practice-os .
```

### Step 3: Write the recipes (`Makefile`)

**What:** Short commands so we don't have to type long ones:

| Command | What it does |
|---|---|
| `make` | Builds the OS into `build/kernel.elf` |
| `make run` | Starts the OS; you type commands right in your terminal |
| `make run-screen` | Starts it and draws the real blue screen in your terminal |
| `make check` | Boots it, types commands into it, and checks every answer |
| `make clean` | Deletes the build so you can start fresh (your saved files are kept) |
| `make wipe-disk` | Deletes the pretend disk, and all your saved files with it |

The build uses a few special settings. In plain words, they mean:

- **`-ffreestanding` / `-nostdlib`:** "There's no OS underneath us, don't expect one."
- **`-m32`:** "Make it for a classic 32-bit PC."
- **`-fno-stack-protector`, `-fno-pie`:** turn off extras that need help from an OS we don't have yet.

The pretend computer gets 128 MB of memory, plus a special off switch so the OS can turn it off (see the `shutdown` command).

---

## Stage 1: Wake the computer up

### Step 4: Write the "first breath" code (`src/boot.S`)

**What:** A short file in assembly, the processor's own raw language. It:

1. **Shows a name tag.** Three special numbers (a *Multiboot header*) tell the starter program "this file is an OS, you can load it."
2. **Sets up a scratch area.** C code needs some working memory, called the *stack*, before it can run. We set aside 16 KB.
3. **Passes on what the starter told it.** The starter leaves a note about the computer, like how much memory it has. We hand that note to C.
4. **Hands over to C** by jumping into `kernel_main`.

**Why assembly?** At this moment C can't run yet. It needs the scratch area first.

### Step 5: Draw the map (`src/linker.ld`)

**What:** Tells the glue tool where each part of the OS goes in memory:

- Start at the **1 MB mark**, the usual place a PC loads an OS.
- Put the **name tag first**, so the starter finds it straight away.
- Then the code, fixed text, changeable data and the scratch area.
- Finally, mark the spot where the OS ends (`kernel_end`). Everything after it is free memory for the memory manager in Step 13.

### Step 6: Basic helpers (`src/string.c`, `src/ports.h`)

**What:**

- **`string.c`:** small tools for copying memory and comparing text (`memcpy`, `strcmp`, …). Normal programs borrow these from the OS, but we *are* the OS, so we write our own.
- **`ports.h`:** two tiny tools, `outb` and `inb`. Every device has numbered "doors" called *ports*. To talk to a device, you write a number to its door or read one from it.

### Step 7: Say hello: screen, serial port and printing

**Screen (`src/screen.c`):** on a PC the screen's text lives at a fixed place in memory (address `0xB8000`), 80 letters wide by 25 tall. Each letter has a colour next to it. To show text, we write letters into that memory. On top of that we added:

- **Scrolling:** when text reaches the bottom, every line moves up one to make room.
- **A blinking cursor** that follows your typing.
- **Backspace**, which steps back and rubs out a letter.

**Serial port (`src/serial.c`):** an old-fashioned cable socket that sends one letter at a time. QEMU connects it to your terminal, so you can read *and type* there. Letters typed in the terminal arrive through it too (Step 11).

**Printing (`src/console.c`):** `kprintf`, our own small `printf`, sends every letter to the screen and the serial port at the same time. It understands `%s` (text), `%d`/`%u` (numbers), `%x` (hex numbers) and `%c` (one letter).

---

## Stage 2: Build the core (the kernel)

### Step 8: The memory rules table (`src/gdt.c`)

**What:** The processor insists on a small table describing how memory may be used. It's called the *Global Descriptor Table*. Ours has three rows:

1. an empty row (required),
2. "code may use all 4 GB of memory",
3. "data may use all 4 GB of memory".

After loading the table, we tell the processor to start following the new rows.

**Why:** It's mostly paperwork, but the next step won't work without it.

### Step 9: The "who to call" table (`src/interrupts.c`, `src/interrupt_stubs.S`)

**What:** When something happens, like a key press or a tick of the clock, the processor drops what it's doing and looks in this table to find which piece of OS code to run. These events are called *interrupts*. The table is the *Interrupt Descriptor Table*.

- **Numbers 0–31** are the processor's own alarms, like "you tried to divide by zero".
- **Numbers 32–47** are hardware: 32 is the clock, 33 the keyboard, 36 the serial port.

`interrupt_stubs.S` is the first stop for every interrupt. It saves exactly what the processor was doing, calls our C code, then puts everything back so the processor can carry on as if nothing happened.

### Step 10: The interrupt messenger (`src/interrupts.c`)

**What:** A chip called the *PIC* collects signals from the keyboard, clock and other devices and passes them to the processor. Out of the box its messages use numbers 0–15, which clash with the processor's own alarms. We move them to 32–47. We also mute every line until we've set up a handler for it, and after each message we tell the chip "done, send the next one."

### Step 11: Listen to the keyboard (`src/keyboard.c`)

**What:** Each time you press or release a key, the keyboard sends a number (a *scan code*), not a letter. We:

1. Read the number from the keyboard's port.
2. Turn it into a letter using a lookup table. There's a second table for when **Shift** is held, and **Caps Lock** is handled too.
3. Put the letter in a small **waiting line** (a *buffer*), so nothing is lost if you type faster than the OS reads.

Letters typed in the terminal (from the serial port) join the same waiting line. That's why both ways of typing work.

### Step 12: The ticking clock (`src/timer.c`)

**What:** A clock chip (the *PIT*) can tap the processor on the shoulder at a steady rate. We set it to **100 times a second** and count the ticks. That count tells the OS how long it has been on (the `uptime` command), and it lets the OS wait for a set time (`timer_sleep`).

**Why it matters later:** this same tick is what lets an OS switch between programs.

### Step 13: The memory manager (`src/memory.c`)

**What:** Programs keep asking for memory and giving it back. The memory manager keeps track of it all:

- At start-up we ask the starter's note how much memory the computer has. Everything after the end of our own code becomes one big free block.
- **`kmalloc(size)`, "give me this many bytes":** walk the chain of blocks, find the first free one that's big enough, and cut off any leftover as a new free block.
- **`kfree(pointer)`, "I'm done with this":** mark the block free, and join it with free neighbours so memory doesn't end up in useless crumbs.

Each block starts with a small label saying how big it is and whether it's free.

### Step 14: The safety net (`src/interrupts.c`)

**What:** If the processor raises one of its alarms (numbers 0–31), the OS doesn't just go haywire. It turns the screen red, says what went wrong and where, and stops calmly. Try it with the `crash` command, which divides by zero on purpose.

---

## Stage 3: Make it useful

### Step 15: A file store (`src/fs.c`)

**What:** A simple place to keep text files. It holds up to 32 files, each with a name of up to 31 letters. File contents are stored using the memory manager from Step 13. It comes with one file, `readme.txt`.

**Note:** it lives in memory only, so files disappear when you restart. Saving to a real disk needs a disk driver, which is a later step.

### Step 16: The command line (`src/shell.c`)

**What:** The front door: a prompt (`>`) where you type commands. It reads a line (showing each letter as you type, handling Backspace), splits off the first word, and runs the matching command:

| Command | What it does |
|---|---|
| `help` | Shows all the commands |
| `clear` | Wipes the screen |
| `echo <text>` | Repeats your text back |
| `date` | Today's date and the time (Step 22) |
| `uptime` | How long the computer has been on |
| `mem` | How much memory is used and free |
| `ls [folder]` | Lists files and folders (Step 27) |
| `cat <file>` | Shows what's in a file |
| `write <file> <text>` | Saves text into a file |
| `rm <file>` | Deletes a file, or an empty folder (Step 27) |
| `mkdir <folder>` | Makes a folder (Step 27) |
| `cd <folder>` | Goes into a folder. `cd ..` goes back out, `cd /` goes to the top (Step 27) |
| `pwd` | Says which folder you're in (Step 27) |
| `disk` | Says whether there's a disk and how big it is (Step 21) |
| `history` | Lists the commands you've typed (Step 18) |
| `clock` | Starts or stops a clock in the corner showing the time of day, as a background task (Steps 19, 22) |
| `primes` | Counts prime numbers in the background (Step 19) |
| `ps` | Lists the tasks taking turns on the processor (Step 19) |
| `kill <id>` | Stops a task (Step 19) |
| `programs` | Lists the programs (`.app` files) you can run (Steps 20, 23) |
| `install` | Copies the built-in programs onto the disk again (Step 23) |
| `run <program> [...] [&]` | Runs a program behind the safety walls. Anything after the name is passed to the program (Step 24). Add `&` at the end to run it in the background; press **Ctrl+C** to stop it (Step 20) |
| `theme [name]` | Changes the screen's colours: blue, black, purple or brown. Remembered after a restart (Step 26) |
| `net` | About the network card: its address, the IP address, frames sent and received (Step 28) |
| `ping [address]` | Checks another computer answers. `ping router` pings QEMU's pretend router (Step 28) |
| `ip <address>` | Changes this computer's IP address (Step 28) |
| `host <name>` | Looks up a name's IP address, like `host example.com` (Step 29) |
| `fetch <address> [file]` | Gets a web page and shows it as text, or saves the original to a file (Step 29) |
| `crash` | Breaks something on purpose, to show the safety net |
| `reboot` | Restarts the computer |
| `shutdown` | Turns the computer off |

### Step 17: Switch it all on, in order (`src/kernel.c`)

**What:** `kernel_main` starts each part in the right order, printing `[ok]` as each one comes up:

1. Screen and serial port, so we can report progress
2. Memory rules table
3. Interrupts and the messenger chip
4. Clock
5. Keyboard, and typing from the terminal
6. Memory manager
7. Paging (Step 20)
8. Disk and file store: load saved files, or set up a new disk and copy the programs onto it (Steps 21, 23)
9. Network card (Step 28)
10. Task switcher (Step 19)
11. Interrupts **on**, so the hardware can now tap us on the shoulder
12. Start the command line

**Why this order?** Each part needs the ones before it. For example, the keyboard needs the "who to call" table, and the file store needs the memory manager.

---

## Stage 4: Upgrades

### Step 18: Arrow keys and command history (`src/keyboard.c`, `src/serial.c`, `src/shell.c`)

**What:** press **Up** to bring back an earlier command, **Down** to go forward again, and **Left**/**Right** to move along the line and fix a typo in the middle.

How it works:

1. **Spotting arrow keys.** Arrow keys aren't letters. The keyboard sends a special "extended" number (`0xE0`) first, then the key's number. A terminal sends three letters instead: Esc, `[`, then `A`, `B`, `C` or `D`. Both get turned into four special codes (`KEY_UP`, `KEY_DOWN`, `KEY_LEFT`, `KEY_RIGHT`) and join the same waiting line as normal letters.
2. **Remembering lines.** Each line you type is saved in a list of the last 16. Typing the same line twice in a row only saves it once. The `history` command shows the list.
3. **Editing in the middle.** The shell remembers where the cursor is in the line, not just how long the line is. When you type or delete in the middle, it shifts the rest of the line along, reprints it, and moves the cursor back to where you are. Moving left uses a new "step back *without* rubbing out" helper (`console_cursor_left`), because the normal Backspace rubs letters out.

### Step 19: Taking turns: running several tasks at once (`src/tasks.c`)

**What:** the processor can only really do one thing at a time. To run several jobs (*tasks*) "at once", the OS switches between them very quickly, so each one gets a turn.

**How a switch works:**

1. The clock taps the processor on the shoulder, 100 times a second (Step 12).
2. The interrupt code (Step 9) has already saved everything the current task was doing on that task's own stack.
3. The task switcher notes where that saved work is, picks the next task whose turn it is, and hands back *that* task's saved work instead.
4. The interrupt code restores it, so the next task carries on exactly where it left off. It never knows it was paused.

**Starting a new task:** each task gets its own 16 KB scratch area (stack) from the memory manager. We fake a "saved work" record at the top of it, as if the task had been interrupted just before it began. On its first turn, "restoring" that record starts the job.

**Not wasting turns:** a task with nothing to do shouldn't sit on the processor:

- **Asleep:** the clock task only needs to wake up every 0.1 seconds. In between, it's marked *asleep* with a wake-up time, and is skipped until then.
- **Waiting for typing:** the shell spends most of its time waiting for a key. It's marked *waiting for typing*, and a key press wakes it.
- **Giving a turn away:** a task that starts waiting hands the processor on straight away, using our own "I'm done for now" interrupt (number 48), instead of waiting for the next clock tick.
- **Idle:** if *nobody* has anything to do, a tiny hidden *idle* task rests the processor until the next interrupt. `ps` shows how long the processor has rested.

**Safe zones:** two tasks could try to change the same thing at the same moment, for example both asking the memory manager for a block. That could hand the same memory out twice. So the memory manager, file store and printing switch interrupts off for the brief moment they're changing things (`irq_save` and `irq_restore`). No switch can happen in the middle.

**Try it:**

```
> clock          a clock appears in the top-right corner and keeps ticking
> primes         counts primes up to 5 million in the background
> ps             see both tasks, what they're doing and how much time they've had
> cat primes.txt once it's done: "There are 348513 primes below 5000000..."
> kill 1         stops task 1 (the clock)
```

### Step 20: Safety walls: programs in restricted mode (`src/paging.c`, `src/gdt.c`, `src/syscalls.c`, `src/user/`)

**What:** until now, every piece of code had full control of the computer. One buggy line could wreck everything. Real operating systems keep *programs* behind walls, so a bad program can only hurt itself. We built four walls.

**Wall 1: a private view of memory (paging, `src/paging.c`).** Once paging is on, the processor looks up *every* address a program uses in a table called a *page directory* before using it. Memory is split into 4 KB *pages*, and each one can be marked present or missing, and "OS only" or "programs allowed".

- The OS's memory is listed, but marked **OS only**.
- Each program gets its **own** page directory, with its own pages at address `0x40000000` for its code and just below `0x40400000` for its scratch area.
- When a program gets its turn, the task switcher also switches page directories. One program can't even *see* another's memory, and both see their own code at the same address.

To make this work, the memory manager learned to hand out whole 4 KB pages lined up exactly on 4 KB boundaries (`page_alloc`), because that's what the processor requires.

**Wall 2: restricted mode (`src/gdt.c`).** The processor has privilege levels. The OS runs at level 0 (allowed everything) and programs run at level 3 (the most restricted). At level 3 the processor refuses:

- to touch memory marked "OS only",
- to switch interrupts off, or halt the computer,
- to talk to hardware through ports.

So the memory rules table gained two "program" rows (level 3). It also gained a *task state* record, which tells the processor where the OS's own scratch area is. When a program is interrupted, the processor switches to that area, so a program can never mess up the space the OS works in. Each program has its own, and the task switcher points the record at it whenever a program gets its turn.

**Wall 3: a front desk (system calls, `src/syscalls.c`).** If programs can't touch the screen or the clock, how do they do anything useful? They ask. A program puts a request number in a register and knocks on one special door, interrupt 128 (`int $0x80`). It's the only interrupt programs are allowed to use. The OS checks the request and does it for them:

| Number | Request |
|---|---|
| 0 | "I'm finished" (with an exit code) |
| 1 | "Print this text" |
| 2 | "How many clock ticks so far?" |
| 3 | "Wake me in this many milliseconds" |
| 4 | "What's my task number?" |
| 5 | "What's the date and time?" (added in Step 22) |
| 6–9 | Typing, files and arguments (added in Step 24) |

**Never trust a program:** before printing a program's text, the OS checks that every byte really is in that program's own memory (`address_space_can_use`). Otherwise a program could trick the OS into reading OS-only memory for it.

**Wall 4: stop only the troublemaker (`src/interrupts.c`).** When a program breaks a rule, the processor raises an alarm, just like the crash in Step 14. The difference is that the alarm says *who* was running. If it was a program (level 3), the OS prints a `[safety wall]` message, stops just that program, and carries on. Only a mistake in the OS itself still stops everything.

**The programs (`src/user/`).** Each program is a separate little C file, built on its own and placed at `0x40000000` (`src/user/user.ld`). They share a tiny toolkit, `src/user/lib.h`, that wraps the system calls as `print`, `sleep_ms` and so on. The `Makefile` turns each one into a plain block of bytes and packs it into the OS file. `run` copies the bytes into a fresh private memory and starts it at level 3.

| Program | What it does |
|---|---|
| `hello` | Says hello and its task number, all through system calls |
| `countdown` | Counts down from 5, napping between numbers |
| `sneaky` | Tries to read the OS's memory, and gets stopped |
| `rude` | Tries to switch off interrupts, and gets stopped |
| `spinner` | Hogs the processor forever. The clock still takes turns away from it, so you can keep typing |
| `today` | Asks the OS for the date (a system call, Step 22) and works out how much of the year is left |
| `guess` | A guessing game that reads your typing and saves your best score in a file (Step 24) |
| `wc <file>` | Counts the lines, words and bytes in a file (Step 24) |
| `edit <file>` | A line-by-line text editor (Step 25) |

**Try it:**

```
> programs
> run hello
> run countdown
> run sneaky        [safety wall] Program 'sneaky' was stopped...
> run rude          [safety wall] Program 'rude' was stopped...
> run spinner &     runs in the background; the OS stays responsive
> ps
> kill 1
> run spinner       then press Ctrl+C to stop it
```

### Step 21: Saving files to a disk (`src/disk.c`, `src/fs.c`)

**What:** until now, files lived in memory and vanished on restart. Now they're saved to a pretend hard disk: a 1 MB file called `disk.img` in your project folder. QEMU treats that file as the computer's hard disk.

**The disk driver (`src/disk.c`).** PC hard disks have used the same simple way of talking (*ATA*) for decades, and QEMU pretends to have one. A disk is split into *sectors*, numbered pieces of 512 bytes. To read one:

1. Wait until the disk isn't busy.
2. Write the sector's number into four ports (it's 28 bits long, so it's split up).
3. Send the "read" command.
4. Wait until the disk says "data ready", then read the 512 bytes, 2 at a time.

Writing is the same with the "write" command, plus a **flush** command at the end. Disks sometimes hold data back to save time, and flush makes them really save it. At start-up the driver asks the disk to describe itself (*identify*), which tells us whether there's a disk at all and how big it is.

The driver checks on the disk by asking it repeatedly (*polling*) rather than waiting for an interrupt. That's slower, but much simpler.

**The layout on the disk (`src/fs.c`).** We need to agree where things go:

| Sectors | What's there |
|---|---|
| 0 | A label, `PRACTICE-OS-FS1`, so we know the disk has been set up by us |
| 1–4 | The list of files: 32 rows, each holding a name, a size and "in use" |
| 16 onwards | The files themselves. File number N always has its own 16 KB spot, starting at sector 16 + N × 32 |

Fixed spots waste a little space, but they're very simple: a file never moves, and there's no map of free space to look after.

**Keeping it all in step.** The file store still keeps every file in memory, because that's fast. But every change is *also* saved straight away ("write-through"):

- `write` saves the file's sectors first, **then** the updated list. If the power went off in between, the list would still describe the old, complete file, never half of a new one.
- `rm` just updates the list.
- At start-up, if the disk has our label, every file in the list is loaded into memory. If it doesn't (a brand new disk), the OS sets it up: label, empty list, and a fresh `readme.txt`.
- With no disk at all, everything still works, in memory only.

**Try it:**

```
> write diary.txt today I built a disk driver
> shutdown
```

Start the OS again, then:

```
> cat diary.txt
today I built a disk driver
```

### Step 22: The real date and time (`src/rtc.c`)

**What:** the ticking clock from Step 12 only counts from the moment the OS started. But every PC also has a tiny battery-powered clock chip (the *real-time clock*, part of the *CMOS* chip) that keeps the date and time even while the computer is off. QEMU's pretend one shows the real time, in UTC.

**Reading it:** the chip is read one setting at a time. Write the setting's number to port `0x70`, then read its value from port `0x71`:

| Setting | Holds |
|---|---|
| 0 | seconds |
| 2 | minutes |
| 4 | hours |
| 7 | day of the month |
| 8 | month |
| 9 | year (last two digits) |

**Two catches:**

1. **It updates itself once a second.** Reading halfway through could mix old and new values, for example 12:59 with the hour already changed to 13. So we wait until it's not updating, read everything, then read it all again, and repeat until both readings match.
2. **Numbers may be stored as "BCD".** Each half of the byte holds one decimal digit, so the byte `0x59` means 59, not 89. Another setting (`0x0B`) says whether the chip uses BCD and a 12- or 24-hour clock, and we convert as needed.

The chip doesn't store the day of the week, so we work it out from the date with a short, well-known formula.

**Where it's used:**

- The new `date` command, for example `Saturday 19 December 2026, 01:17:29 UTC`.
- The corner `clock` now shows the time of day instead of how long the OS has been on.
- A new system call (number 5) lets programs ask for the date. The OS checks that the place the program wants it written really is the program's own memory. The `today` program uses it.

### Step 23: Programs are files on the disk (`src/programs.c`, `src/fs.c`, `src/shell.c`)

**What:** in Step 20 the programs were packed inside the OS, and `run` started them from there. A real OS loads programs from *files*. Now ours does too: programs are `.app` files on the disk. You can see them with `ls`, delete them with `rm`, and `run` loads them from the disk.

**Files can hold any bytes now.** Until now, files held text, and the end of the text was found by looking for a zero byte. Programs are full of zero bytes, so the file store now keeps each file's exact size instead (`fs_write_bytes`, `fs_read_bytes`).

**The `.app` file format.** Every program file starts with a small 64-byte *header*, then the program's code:

| Part | What it holds |
|---|---|
| `APP1` | A label, so the OS can tell a program from any other file |
| code size | How many bytes of code follow |
| description | What the program does, shown by `programs` |
| the code | Exactly what Step 20's `run` used to copy into the program's private memory |

**Getting programs onto the disk.** When the OS finds a brand new disk, it sets it up (Step 21) and copies every built-in program onto it as a `.app` file. If you delete one, `install` puts them all back.

**Running a program now means:**

1. `run hello` looks for the file `hello.app` (`run hello.app` works too).
2. It checks the header: the right label, and a code size that matches the file. A text file renamed to `.app` won't be run.
3. It starts the code after the header in restricted mode, as in Step 20.

`cat` checks the label as well, and won't spill a program's raw bytes onto the screen.

**Try it:**

```
> ls                 hello.app, countdown.app... are files now
> run hello
> rm hello.app
> run hello          No program called 'hello'
> install
> run hello          it's back
```

### Step 24: Programs that read typing and files (`src/syscalls.c`, `src/user/guess.c`, `src/user/wc.c`)

**What:** until now, programs could only print, nap and ask the time. Four new system calls let them do real work:

| Number | Request | Checks the OS makes first |
|---|---|---|
| 6 | "Wait for a line of typing" | The program must be in the **foreground**. The program you're looking at may read your typing; one running in the background (`&`) may not, or it could quietly steal what you type |
| 7 | "Read this file into my memory" | The file name, and the whole space it's copied into, must be the program's own memory |
| 8 | "Save this as a file" | As above, plus: a program may **not** replace a `.app` file. Programs quietly changing other programs is exactly how viruses spread |
| 9 | "What was typed after my name?" | The space it's copied into must be the program's own memory. For `run wc readme.txt`, the answer is `readme.txt` |

**Checking a file name, byte by byte.** A file name from a program is just an address in its memory. The OS copies it out one byte at a time, checking each byte really belongs to the program, and stops at the end of the name or after 32 bytes. Otherwise a program could hand over an address in the OS's memory and trick the OS into reading it.

**Typing and Ctrl+C.** While a program runs in the foreground, the shell waits and keeps watching for **Ctrl+C**. Before, it took *every* key to look for Ctrl+C, which would have stolen the program's typing. Now it picks out only a Ctrl+C and leaves the rest in the waiting line (`input_take_ctrl_c`). If the program itself is waiting for typing when you press Ctrl+C, the OS ends it there and then.

**Two programs to show it off:**

- **`guess`**: the OS picks a number from 1 to 100 (using the clock's tick count as a random number) and you guess it. It reads your typing, and keeps your best score in `guess-best.txt`, so the record survives a restart. `run guess 42` lets a friend pick the number instead.
- **`wc <file>`**: *word count*. It gets the file name from what you typed after `wc`, reads the file, and counts its lines, words and bytes.

**Try it:**

```
> run guess
I'm thinking of a number from 1 to 100. Type q to give up.
Your guess: 50
Too high.
...
> run wc readme.txt
readme.txt: 1 line, 17 words, 91 bytes
```

### Step 25: A text editor (`src/user/edit.c`)

**What:** `write` can only replace a whole file with one line. `edit` is a proper (if small) editor that changes a file line by line, in the style of the very first text editors, from before screens could show a whole page.

**How it works:** it's an ordinary program, using only the system calls from Step 24:

1. It gets the file name from what you typed after `edit` (system call 9).
2. It reads the file (system call 7) and splits it into a numbered list of lines in its own memory. A new file starts empty.
3. It reads your commands (system call 6) and changes the list.
4. It only writes the file back when you save (system call 8), joining the lines with line breaks.

| Command | What it does |
|---|---|
| `l` | Lists the lines, with their numbers |
| `a <text>` | Adds a line at the end |
| `i <n> <text>` | Inserts a line before line n |
| `c <n> <text>` | Changes line n |
| `d <n>` | Deletes line n |
| `s` | Saves |
| `q` | Quits. If there are unsaved changes, it warns you first; type `q` again to throw them away |

The OS's safety rules still apply. The editor refuses to open a program file, and even if it tried to save over one, system call 8 would refuse.

**Try it:**

```
> run edit shopping.txt
New file. Type h for help.
edit> a milk
edit> a bread
edit> i 1 apples
edit> l
 1  apples
 2  milk
 3  bread
edit> s
Saved 3 lines to shopping.txt.
edit> q
```

## Stage 5: Comfort

### Step 26: Tab completion and colour themes (`src/shell.c`, `src/screen.c`)

**Tab completion.** Press **Tab** and the shell finishes the word you're typing:

- The **first word** is finished as a command: `ec` + Tab gives `echo`.
- **Later words** are finished as file names: `cat rea` + Tab gives `cat readme.txt`.
- After **`run`**, words are finished as program names, without the `.app`: `run gu` + Tab gives `run guess`.

How it works: the shell collects every command (or file) that starts with what you've typed. If there's exactly one, it fills in the rest and adds a space. If there are several, it fills in as much as they all share. If that adds nothing, it lists the choices on a new line, then shows your prompt and line again so you can carry on typing.

**Colour themes.** `theme black` (or `blue`, `purple`, `brown`) changes the screen's background colour.

- Every colour the OS uses is defined as "something on blue" (`src/screen.h`). A theme simply swaps that blue for another colour, whenever a colour is used (`themed()` in `src/screen.c`).
- To switch straight away, the screen code also goes through all 2,000 letters on screen and repaints every one that has the old background.
- Colours that aren't on blue, like the red safety-wall label or the yellow clock, stay as they are.
- Your choice is saved in a file, `theme.txt`, and loaded when the shell starts. So, thanks to the disk from Step 21, the theme survives a restart.

### Step 27: Folders (`src/fs.c`, `src/shell.c`)

**What:** files can now be organised into folders, and folders inside folders:

```
> mkdir notes
> cd notes
/notes> mkdir school
/notes> write school/maths.txt two plus two is four
/notes> ls
  school/        folder
/notes> cat ../readme.txt
```

The prompt shows which folder you're in, except at the top.

**How folders are stored.** No new disk layout was needed:

- A folder is just a row in the same file list as before (Step 21), marked "folder", with no data.
- Every row now also notes which folder it's in: its *parent*.
- The top folder, `/`, isn't a row at all. It's simply where rows with no parent live.
- Both new pieces of information went into bytes of each row that were spare before. Older disks have zeros there, which reads as "a file in the top folder", so they still load as they are.

**Paths.** Anywhere a file name is used, you can now give a *path*, which says how to find it:

| Path | Means |
|---|---|
| `/notes/school/maths.txt` | Start at the top folder, go into `notes`, then `school` |
| `school/maths.txt` | Start from the folder you're in |
| `../readme.txt` | `..` means "the folder this one is in", so go up one first |
| `.` | The folder you're in |

The file store follows a path one part at a time (`walk` in `src/fs.c`). Every part except the last must be a folder.

**Rules that keep things tidy:**

- Two things in the same folder can't have the same name.
- A folder can only be deleted when it's empty, so nothing is lost by accident.
- You can't delete the folder you're in.

**Programs and folders.** Programs live in the top folder. `run` looks in the folder you're in first, then in the top folder, so `run hello` works from anywhere. Programs can use paths too: `run wc school/maths.txt`.

## Stage 6: Talking to other computers

### Step 28: Networking: a network card driver and ping (`src/pci.c`, `src/netcard.c`, `src/net.c`)

**What:** the OS can now talk over a network. It can check that another computer is there (`ping`), and it answers when another computer pings it.

```
> ping router
Pinging 10.0.2.2 4 times (Ctrl+C to stop)...
Reply from 10.0.2.2: number 1, took under 10 ms
...
4 of 4 pings answered.
```

QEMU gives the pretend computer a pretend network card and a small pretend network ("user networking"). On it, our computer is `10.0.2.15` and QEMU's pretend router is `10.0.2.2`.

**Part 1: finding the card (the PCI bus, `src/pci.c`).** Expansion cards plug into the *PCI bus*. Every card has a small settings area that says who made it and which model it is. The OS reads these through two ports (`0xCF8` and `0xCFC`) and checks every slot until it finds a card made by Realtek (`0x10EC`), model RTL8139 (`0x8139`). The settings also say where to talk to the card and which interrupt line it uses.

**Part 2: the driver (`src/netcard.c`).** The RTL8139 is a cheap, very common network card from the 1990s. It copies data to and from memory *by itself* (this is called *DMA*), so the driver mostly hands it addresses:

- **Receiving:** we give it one 8 KB "ring" of memory. It writes each message it receives (a *frame*) into the ring, one after another, wrapping round at the end. Then it taps the processor on the shoulder (an interrupt). The driver reads each frame, hands it on, and tells the card how far it has read.
- **Sending:** the card has 4 send slots, used in turn. The driver copies a frame into the next slot's memory and writes its length, which starts the sending.

Every card has its own built-in address, its *MAC address*, like `52:54:00:12:34:56`.

**Part 3: the layers (`src/net.c`).** Networks are built in layers, each one using the one below:

| Layer | What it does |
|---|---|
| **Ethernet** | Sends a frame to a card on the same network, by its card (MAC) address |
| **ARP** | Shouts "who has 10.0.2.2?" to everyone on the network; the owner answers with its card address. The OS remembers the answers in a small table, and answers the question itself when someone asks for *our* address |
| **IP** | Packets addressed by IP address. Addresses outside our own network (`10.0.2.x`) are sent to the router to pass along. Each packet carries a *checksum*, so damaged packets can be spotted |
| **ICMP** | Small control messages. "Ping" (type 8) means "are you there?", and the reply (type 0) sends back exactly the same data |

**Big-endian.** Networks send numbers with the biggest byte first; this processor stores them smallest byte first. So every number is swapped on its way in and out (`swap16` and `swap32`).

**Answering pings.** When a ping arrives for our address, the OS turns it round there and then: same data, marked as a reply, sent back to whoever asked.

**Try it with two computers.** The automatic test connects two copies of Practice OS with a pretend cable. One takes a different address (`ip 10.0.2.16`), and the other pings it and gets 3 answers. That's our OS answering pings from another copy of our OS.

### Step 29: Web pages: UDP, DNS, TCP and HTTP (`src/net.c`, `src/web.c`)

**What:** the OS can now look up names and fetch real web pages from the internet:

```
> fetch info.cern.ch
Fetching info.cern.ch...
The server said: HTTP/1.1 200 OK
Title: http://info.cern.ch

http://info.cern.ch - home of the first website
...
```

That's the world's very first website, fetched and shown by our own OS. Four more layers made it possible, each built on the one before.

**Layer 1: UDP (`src/net.c`).** UDP adds one thing to IP: *port numbers*, so a computer can hold many conversations at once (port 53 for name lookups, port 80 for the web, and so on). A UDP message is sent and forgotten. There's no promise it arrives, so whoever sends it asks again if no answer comes.

**Layer 2: DNS, turning names into addresses (`src/web.c`).** Computers find each other by IP address, but people use names. DNS is a worldwide phone book. To look up `example.com`, the OS sends one small UDP message to QEMU's pretend name server, `10.0.2.3`, which asks the real ones:

- a short header: an id number, so the answer can be matched up, and "1 question";
- the name, written as length-prefixed parts: `7 example 3 com 0`;
- "I want type 1": an IPv4 address.

The answer repeats the question, then lists the answers. To save space, names inside answers are often a *pointer* back to a name earlier in the message, so the OS knows how to step over both kinds. `host example.com` shows the result.

**Layer 3: TCP, a reliable connection (`src/net.c`).** IP packets can be lost, duplicated or arrive in the wrong order. TCP turns them into a dependable stream of bytes, more like a phone call than postcards:

- **The handshake.** We send *SYN* ("let's talk; I'll count my bytes from X"). They answer *SYN+ACK* ("OK; I'll count mine from Y, and I got your SYN"). We answer *ACK*. Now both sides know where the other is counting from.
- **Numbering every byte.** Each side keeps saying "I've got everything up to byte N" (*ACK*). Anything not acknowledged in time gets sent again. If bytes arrive out of order, ours simply says where it's up to, and the other side re-sends the rest.
- **Closing.** Each side sends *FIN* ("I'm done talking").
- **"No thanks."** If nothing is listening on that port, the other computer answers with *RST* (reset), and the OS says so.

Ours is a small version of TCP: one connection at a time, and it only accepts bytes in the right order. That's enough to fetch a page.

**Layer 4: HTTP, the language of the web (`src/web.c`).** HTTP is plain text. The OS opens a TCP connection to port 80 and sends:

```
GET /index.html HTTP/1.1
Host: example.com
Connection: close
(a blank line)
```

The server answers with a status line (`HTTP/1.1 200 OK`, or `404 Not Found`), some header lines, a blank line, then the page. Sometimes the page comes *chunked*: in pieces, each with its size (in hexadecimal) in front. The OS joins them back together.

**Reading the page.** Web pages are written in HTML: text with *tags* in angle brackets, like `<p>` for a paragraph. `fetch` turns it into plain text: it drops the tags (starting new lines where paragraphs and headings begin), skips `<script>` and `<style>` (code, not text), shows the `<title>` separately, and turns `&amp;` back into `&`. To keep the original instead, add a file name: `fetch example.com page.html`.

**What it can't do yet:** most websites now use *https*, which is encrypted. Encryption is a big job of its own, so `fetch` explains that instead of trying.

**Testing without the internet.** The automatic test starts a tiny web server (from `busybox`) on the machine QEMU runs on. QEMU's router address, `10.0.2.2`, leads back to that machine, so the OS fetches pages from it. One of those pages is 5.6 KB, which arrives as several TCP pieces, to check they're put back together correctly.

---

## Run it

**Type in your terminal** (the easiest way):

```bash
docker run --rm -it -v "$PWD":/os practice-os make run
```

**See the real blue screen and use the pretend keyboard:**

```bash
docker run --rm -it -v "$PWD":/os practice-os make run-screen
```

Then try:

```
> help
> write notes.txt my first file
> cat notes.txt
> ls
> mem
> clock
> primes
> ps
> run hello
> run sneaky
> shutdown
```

To leave, type `shutdown`. If it's stuck (for example after `crash`), press **Ctrl+A** then **X** in `make run`, or **Esc** then **2**, type `quit` and press **Enter** in `make run-screen`.

## Test it

```bash
docker run --rm -v "$PWD":/os practice-os make check
```

This starts the OS nineteen times and types commands into it like a person would, arrow keys and Ctrl+C included (`tests/check.sh`). It checks 98 things, from "it starts up" to "a background task finishes", "a program can't read the OS's memory", "a saved file survives a restart", "programs load from the disk", "a program saves a file", "the editor saves", "Tab finishes a file name", "the theme is remembered", "folders survive a restart", "the OS answers pings", "a big web page arrives whole", "the date is read correctly" and "a crash is caught safely", and ends with `All checks passed.` Each run gets its own fresh test disk, so the tests never touch your `disk.img`.

---

## The loop for every new feature

Every step above went round the same loop:

1. **Write** a little code.
2. **Build** it: `make`.
3. **Test** it: `make run` or `make check`.
4. **Does it work?** If not, fix it and go round again. If it does, move on.

---

## What's next

These are the steps still left on the flowchart:

1. **Graphics mode**: real pixels instead of letters, for shapes, windows and a mouse pointer.

---

## Files at a glance

```
Practice-OS-1/
├── Dockerfile              the toolbox (Step 2)
├── Makefile                the recipes (Step 3)
├── steps.md                this guide
├── disk.img                the pretend hard disk, made on first run (Step 21)
├── tests/
│   └── check.sh            boots the OS and checks its answers
└── src/
    ├── boot.S              first breath: name tag, scratch area, jump to C (Step 4)
    ├── linker.ld           the map of where everything goes (Step 5)
    ├── string.c / .h       copying memory and comparing text (Step 6)
    ├── ports.h             talking to hardware through ports (Step 6)
    ├── screen.c / .h       letters, colours, scrolling, cursor (Step 7)
    ├── serial.c / .h       the serial port, in and out (Step 7)
    ├── console.c / .h      kprintf: print to both at once (Step 7)
    ├── gdt.c / .h          the memory rules table, program rows, task state (Steps 8, 20)
    ├── interrupt_stubs.S   first stop for every interrupt, and where tasks switch (Steps 9, 19)
    ├── interrupts.c / .h   who-to-call table, messenger chip, safety net (Steps 9, 10, 14)
    ├── keyboard.c / .h     keys to letters, arrow keys, and the waiting line (Steps 11, 18)
    ├── timer.c / .h        the clock, 100 ticks a second (Step 12)
    ├── memory.c / .h       hands out and takes back memory, and whole pages (Steps 13, 20)
    ├── paging.c / .h       each program's private view of memory (Step 20)
    ├── syscalls.c / .h     the front desk: requests from programs (Step 20)
    ├── programs.c / .h     the built-in programs, and the .app file format (Steps 20, 23)
    ├── fs.c / .h           the file store, saved to the disk (Steps 15, 21)
    ├── disk.c / .h         the disk driver (Step 21)
    ├── rtc.c / .h          the battery-powered clock chip: date and time (Step 22)
    ├── pci.c / .h          finding cards on the PCI bus (Step 28)
    ├── netcard.c / .h      the RTL8139 network card driver (Step 28)
    ├── net.c / .h          Ethernet, ARP, IP, ping, UDP and TCP (Steps 28, 29)
    ├── web.c / .h          DNS, HTTP, and reading HTML as text (Step 29)
    ├── shell.c / .h        the command line, arrow keys and history (Steps 16, 18)
    ├── tasks.c / .h        tasks taking turns, including programs (Steps 19, 20)
    ├── kernel.c            switches everything on, in order (Step 17)
    └── user/               the programs (Step 20)
        ├── lib.h           their toolkit: system calls wrapped as print, sleep_ms...
        ├── user.ld         their map: start at 0x40000000
        └── hello.c, countdown.c, sneaky.c, rude.c, spinner.c, today.c, guess.c, wc.c, edit.c
```
