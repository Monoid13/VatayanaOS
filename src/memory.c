#include "memory.h"
#include "interrupts.h"

/*
 * Memory is kept as a chain of blocks. Each block starts with a small label
 * saying how big it is and whether it's free. To hand out memory we walk the
 * chain and use the first free block that's big enough, cutting off what's
 * left over. When a block is given back, neighbouring free blocks are joined
 * up again so memory doesn't end up in useless crumbs.
 */

struct block {
    size_t size;          /* usable bytes after this label */
    int free;
    struct block *next;
};

#define LABEL sizeof(struct block)

static struct block *first_block;

void memory_init(uint32_t start, uint32_t end)
{
    start = (start + 15) & ~15u; /* line up neatly */
    first_block = (struct block *)start;
    first_block->size = end - start - LABEL;
    first_block->free = 1;
    first_block->next = NULL;
}

void *kmalloc(size_t size)
{
    if (size == 0)
        return NULL;
    size = (size + 15) & ~(size_t)15;

    uint32_t flags = irq_save(); /* two tasks mustn't grab the same block */

    for (struct block *b = first_block; b; b = b->next) {
        if (!b->free || b->size < size)
            continue;

        /* Big enough to split? Cut off the spare part as a new free block. */
        if (b->size >= size + LABEL + 16) {
            struct block *rest = (struct block *)((char *)(b + 1) + size);
            rest->size = b->size - size - LABEL;
            rest->free = 1;
            rest->next = b->next;
            b->next = rest;
            b->size = size;
        }
        b->free = 0;
        irq_restore(flags);
        return b + 1;
    }
    irq_restore(flags);
    return NULL; /* out of memory */
}

void kfree(void *pointer)
{
    if (!pointer)
        return;
    uint32_t flags = irq_save();
    struct block *b = (struct block *)pointer - 1;
    b->free = 1;

    /* Join up free neighbours. */
    for (b = first_block; b; b = b->next) {
        while (b->free && b->next && b->next->free) {
            b->size += LABEL + b->next->size;
            b->next = b->next->next;
        }
    }
    irq_restore(flags);
}

void memory_stats(size_t *total, size_t *used, unsigned int *pieces)
{
    uint32_t flags = irq_save();
    *total = *used = 0;
    *pieces = 0;
    for (struct block *b = first_block; b; b = b->next) {
        *total += b->size + LABEL;
        if (!b->free) {
            *used += b->size + LABEL;
            (*pieces)++;
        }
    }
    irq_restore(flags);
}

/*
 * Pages: paging needs memory in 4 KB pieces that start exactly on a 4 KB
 * boundary. We ask for a little extra, step forward to the next boundary,
 * and note just before the page where the original piece began, so
 * page_free can give the whole piece back.
 */
void *page_alloc(void)
{
    uint8_t *raw = kmalloc(PAGE_SIZE * 2);
    if (!raw)
        return NULL;
    uint32_t page = ((uint32_t)raw + sizeof(void *) + PAGE_SIZE - 1) & ~(uint32_t)(PAGE_SIZE - 1);
    ((void **)page)[-1] = raw;
    uint8_t *p = (uint8_t *)page;
    for (int i = 0; i < PAGE_SIZE; i++)
        p[i] = 0;
    return p;
}

void page_free(void *page)
{
    if (page)
        kfree(((void **)page)[-1]);
}
