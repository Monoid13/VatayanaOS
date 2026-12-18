# Recipes for building and running the OS.

CROSS  ?= i686-linux-gnu-
CC     := $(CROSS)gcc
LD     := $(CROSS)ld
QEMU   ?= qemu-system-i386

CFLAGS  := -m32 -std=gnu11 -ffreestanding -fno-pic -fno-pie \
           -fno-stack-protector -fno-builtin -nostdlib -O2 -Wall -Wextra -MMD
LDFLAGS := -m elf_i386 -T src/linker.ld -nostdlib -static

KERNEL  := build/kernel.elf
SOURCES := $(wildcard src/*.c src/*.S)
OBJECTS := $(patsubst src/%,build/%.o,$(basename $(SOURCES)))

# The pretend computer: 128 MB of memory, plus a switch the OS can flip to turn it off.
QEMU_FLAGS := -kernel $(KERNEL) -m 128M -device isa-debug-exit,iobase=0xf4,iosize=0x04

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

# Type commands right in your terminal. Leave with the shutdown command, or Ctrl+A then X.
run: $(KERNEL)
	-$(QEMU) $(QEMU_FLAGS) -nographic

# Draws the real blue screen inside your terminal and uses the pretend keyboard.
# Leave with the shutdown command, or Esc then 2, type quit, press Enter.
run-screen: $(KERNEL)
	-$(QEMU) $(QEMU_FLAGS) -display curses

# Boots the OS, types commands into it, and checks the answers.
check: $(KERNEL)
	sh tests/check.sh

clean:
	rm -rf build

-include $(OBJECTS:.o=.d)
