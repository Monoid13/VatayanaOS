#include <stdint.h>
#include "gdt.h"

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

static struct gdt_entry gdt[3];
static struct gdt_pointer gdt_ptr;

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
    /* Row 0 must be empty. Rows 1 and 2 say "code and data may use all 4 GB of memory". */
    set_entry(0, 0, 0, 0, 0);
    set_entry(1, 0, 0xFFFFFFFF, 0x9A, 0xCF); /* code (row 1 = selector 0x08) */
    set_entry(2, 0, 0xFFFFFFFF, 0x92, 0xCF); /* data (row 2 = selector 0x10) */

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
        : : "m"(gdt_ptr) : "eax", "memory");
}
