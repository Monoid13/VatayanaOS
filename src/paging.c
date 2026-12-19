#include "paging.h"
#include "memory.h"

/*
 * A page directory has 1024 rows. Each row covers 4 MB of addresses.
 *
 *  - The OS's rows use "big pages": one row maps a whole 4 MB stretch to the
 *    same place in real memory. They're marked "OS only", so programs can't
 *    touch them.
 *  - A program's row (at USER_BASE) points to a "page table": 1024 more rows,
 *    each mapping one 4 KB page. These are marked "programs allowed".
 *
 * Every program gets its own directory: a copy of the OS's rows plus its own
 * program row. Switching programs means switching directories, so one
 * program can't even see another's memory.
 */

#define PRESENT    0x001
#define WRITABLE   0x002
#define USER       0x004  /* programs may use this; without it, OS only */
#define BIG_PAGE   0x080  /* this row maps 4 MB directly */

#define ROW_OF(address)  ((address) >> 22)
#define PAGE_OF(address) (((address) >> 12) & 0x3FF)
#define ADDRESS_PART(entry) ((entry) & 0xFFFFF000u)

static uint32_t kernel_directory[1024] __attribute__((aligned(4096)));

void paging_init(uint32_t memory_top)
{
    /* Map all real memory to the same addresses, as "OS only" big pages. */
    uint32_t rows = (memory_top + 0x3FFFFF) >> 22;
    for (uint32_t i = 0; i < rows && i < ROW_OF(USER_BASE); i++)
        kernel_directory[i] = (i << 22) | PRESENT | WRITABLE | BIG_PAGE;

    __asm__ volatile (
        "mov %%cr4, %%eax\n\t"
        "or $0x10, %%eax\n\t"        /* allow big 4 MB pages */
        "mov %%eax, %%cr4\n\t"
        "mov %0, %%cr3\n\t"          /* "here's the directory" */
        "mov %%cr0, %%eax\n\t"
        "or $0x80000000, %%eax\n\t"  /* switch paging on */
        "mov %%eax, %%cr0\n\t"
        : : "r"(kernel_directory) : "eax", "memory");
}

uint32_t *paging_kernel_directory(void)
{
    return kernel_directory;
}

void paging_switch(uint32_t *directory)
{
    __asm__ volatile ("mov %0, %%cr3" : : "r"(directory) : "memory");
}

uint32_t *address_space_create(void)
{
    uint32_t *directory = page_alloc();
    if (!directory)
        return 0;
    for (int i = 0; i < 1024; i++)
        directory[i] = kernel_directory[i]; /* the OS stays visible, but "OS only" */
    return directory;
}

void *address_space_add_page(uint32_t *directory, uint32_t address)
{
    uint32_t row = ROW_OF(address);
    if (!(directory[row] & PRESENT)) {
        uint32_t *table = page_alloc();
        if (!table)
            return 0;
        directory[row] = (uint32_t)table | PRESENT | WRITABLE | USER;
    }
    uint32_t *table = (uint32_t *)ADDRESS_PART(directory[row]);
    void *page = page_alloc();
    if (!page)
        return 0;
    table[PAGE_OF(address)] = (uint32_t)page | PRESENT | WRITABLE | USER;
    return page;
}

/* Checks that a program really owns every byte of a stretch of memory,
   before the OS reads it on the program's behalf. */
int address_space_can_use(uint32_t *directory, uint32_t address, uint32_t length)
{
    if (length == 0)
        return 1;
    uint32_t last = address + length - 1;
    if (last < address || address < USER_BASE || last >= USER_STACK_TOP)
        return 0;
    for (uint32_t page = address >> 12; page <= last >> 12; page++) {
        uint32_t a = page << 12;
        uint32_t row = directory[ROW_OF(a)];
        if (!(row & PRESENT) || !(row & USER))
            return 0;
        uint32_t entry = ((uint32_t *)ADDRESS_PART(row))[PAGE_OF(a)];
        if (!(entry & PRESENT) || !(entry & USER))
            return 0;
    }
    return 1;
}

void address_space_destroy(uint32_t *directory)
{
    for (uint32_t row = ROW_OF(USER_BASE); row < 1024; row++) {
        if (!(directory[row] & PRESENT) || (directory[row] & BIG_PAGE))
            continue;
        uint32_t *table = (uint32_t *)ADDRESS_PART(directory[row]);
        for (int i = 0; i < 1024; i++)
            if (table[i] & PRESENT)
                page_free((void *)ADDRESS_PART(table[i]));
        page_free(table);
    }
    page_free(directory);
}
