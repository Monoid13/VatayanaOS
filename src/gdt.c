#include <stdint.h>
#include "gdt.h"
#include "string.h"

/* One row of the table. The processor wants the pieces in this odd, fixed order. */
struct gdt_entry {
    uint16_t limit_low;
    uint16_t base_low;
    uint8_t  base_middle;
    uint8_t  access;
    uint8_t  granularity;
    uint8_t  base_high;
} __attribute__((packed));

struct gdt_pointer {
    uint16_t size;
    uint32_t address;
} __attribute__((packed));

/*
 * The "task state" record. We only use two of its fields: when a program is
 * interrupted, the processor switches to the OS's own scratch area (stack),
 * and this record says where that is. A program never gets to use, or mess
 * up, the scratch area the OS works on.
 */
struct tss {
    uint32_t previous;
    uint32_t esp0;        /* the OS's scratch area for the running program */
    uint32_t ss0;         /* ...and which memory row it's in */
    uint32_t unused[22];
    uint16_t trap;
    uint16_t iomap_base;  /* set past the end: programs may not use hardware ports */
} __attribute__((packed));

static struct gdt_entry gdt[6];
static struct gdt_pointer gdt_ptr;
static struct tss tss;

static void set_entry(int i, uint32_t base, uint32_t limit, uint8_t access, uint8_t flags)
{
    gdt[i].base_low    = base & 0xFFFF;
    gdt[i].base_middle = (base >> 16) & 0xFF;
    gdt[i].base_high   = (base >> 24) & 0xFF;
    gdt[i].limit_low   = limit & 0xFFFF;
    gdt[i].granularity = (uint8_t)(((limit >> 16) & 0x0F) | (flags & 0xF0));
    gdt[i].access      = access;
}

void gdt_init(void)
{
    /*
     * Row 0 must be empty. The rest say who may use all 4 GB of memory, and how.
     * "OS" rows are level 0 (allowed everything); "program" rows are level 3
     * (the most restricted). Paging then decides which memory is actually theirs.
     */
    set_entry(0, 0, 0, 0, 0);
    set_entry(1, 0, 0xFFFFFFFF, 0x9A, 0xCF); /* OS code       (selector 0x08) */
    set_entry(2, 0, 0xFFFFFFFF, 0x92, 0xCF); /* OS data       (selector 0x10) */
    set_entry(3, 0, 0xFFFFFFFF, 0xFA, 0xCF); /* program code  (selector 0x18, used as 0x1B) */
    set_entry(4, 0, 0xFFFFFFFF, 0xF2, 0xCF); /* program data  (selector 0x20, used as 0x23) */

    memset(&tss, 0, sizeof(tss));
    tss.ss0 = GDT_KERNEL_DATA;
    tss.iomap_base = sizeof(tss);
    set_entry(5, (uint32_t)&tss, sizeof(tss) - 1, 0x89, 0x00); /* task state (selector 0x28) */

    gdt_ptr.size = sizeof(gdt) - 1;
    gdt_ptr.address = (uint32_t)&gdt;

    /* Load the table, then tell every segment register to use the new rows. */
    __asm__ volatile (
        "lgdt %0\n\t"
        "ljmp $0x08, $1f\n"
        "1:\n\t"
        "mov $0x10, %%ax\n\t"
        "mov %%ax, %%ds\n\t"
        "mov %%ax, %%es\n\t"
        "mov %%ax, %%fs\n\t"
        "mov %%ax, %%gs\n\t"
        "mov %%ax, %%ss\n\t"
        "mov $0x28, %%ax\n\t"
        "ltr %%ax\n\t"             /* load the task state record */
        : : "m"(gdt_ptr) : "eax", "memory");
}

void gdt_set_kernel_stack(uint32_t stack_top)
{
    tss.esp0 = stack_top;
}
