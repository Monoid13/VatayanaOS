# Steps: how this OS was made

This guide covers every step of building Practice OS, from an empty folder to a computer that starts up and prints a message. It's written in plain language: each step says what to do and why.

At the end you'll have:

- a tiny operating system that starts the computer and prints a message
- a Docker "toolbox" so the build works the same on any computer
- QEMU, a pretend computer that runs the OS so nothing real can break

---

## Step 1: Install Docker

**What:** Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Mac or Windows) or Docker Engine (Linux).

**Why:** Building an OS needs special tools. Docker puts them all in one sealed box, so you don't have to install them on your own computer, and they're the same for everyone.

---

## Step 2: Make the toolbox (`Dockerfile`)

**What:** Create a file called `Dockerfile` that lists the tools to put in the box:

| Tool | What it does |
|---|---|
| `gcc-i686-linux-gnu` | Turns our C code into instructions the processor understands, for a classic 32-bit PC |
| `binutils-i686-linux-gnu` | Glues the pieces together into one finished OS file |
| `qemu-system-x86` | The pretend computer we run the OS on |
| `make` | Runs our recipes so we don't type long commands |

**Why:** One file describes the whole toolbox. Anyone can rebuild it exactly.

**Do it:** from the project folder, run:

```bash
docker build -t practice-os .
```

This downloads and installs the tools into a box named `practice-os`. It only needs to be done once.

---

## Step 3: Write the "first breath" code (`src/boot.S`)

**What:** A short file in assembly, the processor's own raw language. It does three things:

1. **Shows a name tag.** Three special numbers (called a *Multiboot header*) tell the starter program "this file is an OS, you can load it."
2. **Sets up a scratch area.** C code needs a bit of working memory, called the *stack*, before it can run. We reserve 16 KB for it.
3. **Hands over to C.** It jumps into `kernel_main`, our C code. If that ever finishes, it puts the processor to sleep.

**Why assembly?** At this moment nothing else is ready yet. C can't run until the scratch area exists, so these first few lines have to be written in the processor's own language.

---

## Step 4: Write the kernel (`src/kernel.c`)

**What:** The core of the OS, written in C. For now it only does one thing: say hello. It does that in two places:

- **On the screen.** On a PC the screen's text lives at a fixed place in memory (address `0xB8000`), 80 letters wide by 25 tall. Each letter has a colour next to it. To show text, we simply write letters into that memory. First we fill it with blue spaces to clear the screen, then we write the message.
- **Through the serial port.** This is an old-fashioned cable socket that sends one letter at a time. QEMU can pass those letters straight to your terminal, which makes it easy to see the output and check it automatically.

**Why no `printf`?** Normal programs borrow `printf` from the OS. We *are* the OS, so there's nobody to borrow from. We write our own small `print` instead.

---

## Step 5: Draw the map (`src/linker.ld`)

**What:** A short file telling the "glue" tool where each part of the OS goes in memory:

- Start at the **1 MB mark**, the usual place a PC loads an OS.
- Put the **name tag first**, so the starter program finds it straight away.
- Then the code, then fixed text (like our message), then changeable data, then the scratch area.

**Why:** A normal program gets told where to live by the OS. We have no OS underneath us, so we decide ourselves.

---

## Step 6: Write the recipes (`Makefile`)

**What:** A list of short commands so we don't have to type long ones:

| Command | What it does |
|---|---|
| `make` | Builds the OS into `build/kernel.elf` |
| `make run` | Starts the OS in the pretend computer and shows its messages in your terminal |
| `make run-screen` | Starts it and draws the real blue screen inside your terminal |
| `make check` | Starts it for 5 seconds and checks it said hello (an automatic test) |
| `make clean` | Deletes the build so you can start fresh |

The build uses a few special settings. In plain words, they mean:

- **`-ffreestanding` / `-nostdlib`:** "There's no OS underneath, don't expect one."
- **`-m32`:** "Make it for a classic 32-bit PC."
- **`-fno-stack-protector`, `-fno-pie`:** Turn off extras that need help from an OS we don't have yet.

---

## Step 7: Build and run it

Run everything *inside* the toolbox. The `-v "$PWD":/os` part lets the box see your project folder.

**See the messages in your terminal:**

```bash
docker run --rm -it -v "$PWD":/os practice-os make run
```

You should see:

```
Hello from Practice OS!
The computer started and my kernel is running.
```

To quit, press **Ctrl+A**, let go, then press **X**.

**See the real (blue) screen:**

```bash
docker run --rm -it -v "$PWD":/os practice-os make run-screen
```

To quit, press **Esc** then **2**, type `quit`, and press **Enter**.

**Run the automatic test:**

```bash
docker run --rm -v "$PWD":/os practice-os make check
```

It ends with `PASS: the OS booted and said hello`.

---

## Step 8: What actually happens when it starts

Here's the full journey, from "power on" to the message:

1. **QEMU switches on** a pretend PC.
2. **It loads our file** at the 1 MB mark and spots the name tag from Step 3.
3. **`boot.S` runs:** it sets up the scratch area and jumps to C.
4. **`kernel_main` runs:** it clears the screen to blue and prints the message on the screen and the serial port.
5. **The processor goes to sleep.** There's nothing else to do yet.

---

## Step 9: The loop for every new feature

Every new feature goes round the same loop:

1. **Write** a little code.
2. **Build** it: `make`.
3. **Test** it in the pretend computer: `make run` or `make check`.
4. **Does it work?** If not, fix it and go round again. If it does, move on.

---

## What's next

These follow the order on the flowchart. Each one is a new step to add:

1. **Scroll the screen** when text reaches the bottom.
2. **Listen:** react to key presses and a ticking clock (called *interrupts*).
3. **Share memory:** keep track of which memory is free and give each program its own space.
4. **Juggle programs:** switch between tasks so they seem to run at once.
5. **Build safety walls:** stop apps from touching the hardware directly.
6. **Add drivers, files and folders, and a command line** to type into.

---

## Files at a glance

```
Practice-OS-1/
├── Dockerfile      the toolbox (Step 2)
├── Makefile        the recipes (Step 6)
├── steps.md        this guide
└── src/
    ├── boot.S      first breath: name tag, scratch area, jump to C (Step 3)
    ├── kernel.c    the core: clears the screen and says hello (Step 4)
    └── linker.ld   the map of where everything goes (Step 5)
```
