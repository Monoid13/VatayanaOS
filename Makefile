# Recipes for building and running the OS.

CROSS  ?= i686-linux-gnu-
CC     := $(CROSS)gcc
LD     := $(CROSS)ld
QEMU   ?= qemu-system-i386

CFLAGS  := -m32 -std=gnu11 -ffreestanding -fno-pic -fno-pie \
           -fno-stack-protector -fno-builtin -nostdlib -O2 -Wall -Wextra -MMD
LDFLAGS := -m elf_i386 -T src/linker.ld -nostdlib -static -z noexecstack

OBJCOPY := $(CROSS)objcopy

KERNEL  := build/kernel.elf
SOURCES := $(wildcard src/*.c src/*.S)
OBJECTS := $(patsubst src/%,build/%.o,$(basename $(SOURCES)))

# Programs that run in restricted mode. Each is built on its own, turned into
# a plain block of bytes (.bin), then packed into the OS file (.bin.o).
PROGRAMS := hello countdown sneaky rude spinner today guess wc edit
PACKED   := $(PROGRAMS:%=build/user/%.bin.o)
OBJECTS  += $(PACKED)

# The pretend hard disk: a 1 MB file in the project folder. Files saved in the
# OS end up in here, so they're still there next time. "make clean" leaves it
# alone; "make wipe-disk" deletes it, and a fresh one is made on the next run.
DISK := disk.img

# The pretend computer: 128 MB of memory, the disk, plus a switch the OS can flip to turn it off.
QEMU_FLAGS := -kernel $(KERNEL) -m 128M -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
              -drive file=$(DISK),format=raw,if=ide,index=0 \
              -nic user,model=rtl8139

.PHONY: all run run-screen check clean wipe-disk

all: $(KERNEL)

build/%.o: src/%.S | build
	$(CC) $(CFLAGS) -c $< -o $@

build/%.o: src/%.c | build
	$(CC) $(CFLAGS) -c $< -o $@

$(KERNEL): $(OBJECTS) src/linker.ld
	$(LD) $(LDFLAGS) $(OBJECTS) -o $@

build:
	mkdir -p build

build/user:
	mkdir -p build/user

build/user/%.o: src/user/%.c src/user/lib.h | build/user
	$(CC) $(CFLAGS) -c $< -o $@

build/user/%.elf: build/user/%.o src/user/user.ld
	$(LD) -m elf_i386 -T src/user/user.ld -nostdlib -static $< -o $@

build/user/%.bin: build/user/%.elf
	$(OBJCOPY) -O binary $< $@

build/user/%.bin.o: build/user/%.bin
	cd build/user && $(OBJCOPY) -I binary -O elf32-i386 -B i386 \
	    --rename-section .data=.rodata,alloc,load,readonly,data,contents $*.bin $*.bin.o

.PRECIOUS: build/user/%.o build/user/%.elf build/user/%.bin

# Type commands right in your terminal. Leave with the shutdown command, or Ctrl+A then X.
run: $(KERNEL) $(DISK)
	-$(QEMU) $(QEMU_FLAGS) -nographic

# Draws the real blue screen inside your terminal and uses the pretend keyboard.
# Leave with the shutdown command, or Esc then 2, type quit, press Enter.
run-screen: $(KERNEL) $(DISK)
	-$(QEMU) $(QEMU_FLAGS) -display curses

$(DISK):
	dd if=/dev/zero of=$(DISK) bs=1024 count=1024 2>/dev/null

wipe-disk:
	rm -f $(DISK)

# Boots the OS, types commands into it, and checks the answers.
check: $(KERNEL)
	sh tests/check.sh

clean:
	rm -rf build

-include $(OBJECTS:.o=.d)
