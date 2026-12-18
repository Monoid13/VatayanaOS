# Recipes for building and running the OS.

CROSS  ?= i686-linux-gnu-
CC     := $(CROSS)gcc
LD     := $(CROSS)ld
QEMU   ?= qemu-system-i386

CFLAGS  := -m32 -std=gnu11 -ffreestanding -fno-pic -fno-pie \
           -fno-stack-protector -fno-builtin -nostdlib -O2 -Wall -Wextra
LDFLAGS := -m elf_i386 -T src/linker.ld -nostdlib -static

KERNEL  := build/kernel.elf
OBJECTS := build/boot.o build/kernel.o

.PHONY: all run run-screen check clean

all: $(KERNEL)

build/%.o: src/%.S | build
	$(CC) $(CFLAGS) -c $< -o $@

build/%.o: src/%.c | build
	$(CC) $(CFLAGS) -c $< -o $@

$(KERNEL): $(OBJECTS) src/linker.ld
	$(LD) $(LDFLAGS) $(OBJECTS) -o $@

build:
	mkdir -p build

# Messages appear in your terminal. Quit: press Ctrl+A, then X.
run: $(KERNEL)
	$(QEMU) -kernel $(KERNEL) -nographic

# Draws the real screen inside your terminal. Quit: press Esc then 2, type quit, press Enter.
run-screen: $(KERNEL)
	$(QEMU) -kernel $(KERNEL) -display curses

# Boots the OS for a few seconds and checks that it says hello.
check: $(KERNEL)
	timeout 5 $(QEMU) -kernel $(KERNEL) -display none -serial stdio \
	    | tee build/output.txt; \
	grep -q "Hello from Practice OS" build/output.txt && echo "PASS: the OS booted and said hello"

clean:
	rm -rf build
