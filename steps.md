# Steps: how this OS was made

This guide covers every step of building Practice OS, from an empty folder to a small working operating system you can type commands into. It's written in plain language: each step says what to do and why.

At the end you'll have an OS that:

- starts the computer and shows a blue screen
- lets you type on the keyboard, with a blinking cursor and scrolling
- keeps time with a ticking clock
- hands out memory and takes it back
- saves simple text files (in memory)
- has a command line with 12 commands
- catches crashes safely instead of going haywire

It runs on QEMU, a pretend computer, so nothing real can break. Docker holds all the tools.

The steps follow the order on the flowchart: **Stage 1** wakes the computer up, **Stage 2** builds the core, **Stage 3** adds the parts you use.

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
| `make clean` | Deletes the build so you can start fresh |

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
| `uptime` | How long the computer has been on |
| `mem` | How much memory is used and free |
| `ls` | Lists files |
| `cat <file>` | Shows what's in a file |
| `write <file> <text>` | Saves text into a file |
| `rm <file>` | Deletes a file |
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
7. File store
8. Interrupts **on**, so the hardware can now tap us on the shoulder
9. Start the command line

**Why this order?** Each part needs the ones before it. For example, the keyboard needs the "who to call" table, and the file store needs the memory manager.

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
> uptime
> shutdown
```

To leave, type `shutdown`. If it's stuck (for example after `crash`), press **Ctrl+A** then **X** in `make run`, or **Esc** then **2**, type `quit` and press **Enter** in `make run-screen`.

## Test it

```bash
docker run --rm -v "$PWD":/os practice-os make check
```

This starts the OS twice and types commands into it like a person would (`tests/check.sh`). It checks 14 things, from "it starts up" to "a crash is caught safely", and ends with `All checks passed.`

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

1. **Juggle programs:** use the clock tick to switch between several tasks so they seem to run at once.
2. **Safety walls:** run apps in a restricted mode so they can't touch the hardware or the kernel's memory directly (*user mode* and *paging*).
3. **A disk driver:** so files can be saved to a (pretend) disk and survive a restart.
4. **Load and run real programs** from files.

---

## Files at a glance

```
Practice-OS-1/
├── Dockerfile              the toolbox (Step 2)
├── Makefile                the recipes (Step 3)
├── steps.md                this guide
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
    ├── gdt.c / .h          the memory rules table (Step 8)
    ├── interrupt_stubs.S   first stop for every interrupt (Step 9)
    ├── interrupts.c / .h   who-to-call table, messenger chip, safety net (Steps 9, 10, 14)
    ├── keyboard.c / .h     keys to letters, and the waiting line (Step 11)
    ├── timer.c / .h        the clock, 100 ticks a second (Step 12)
    ├── memory.c / .h       hands out and takes back memory (Step 13)
    ├── fs.c / .h           the in-memory file store (Step 15)
    ├── shell.c / .h        the command line (Step 16)
    └── kernel.c            switches everything on, in order (Step 17)
```
