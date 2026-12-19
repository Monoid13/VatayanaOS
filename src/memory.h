/* The memory manager: hands out pieces of memory and takes them back. */
#ifndef MEMORY_H
#define MEMORY_H

#include <stddef.h>
#include <stdint.h>

void   memory_init(uint32_t start, uint32_t end);
void  *kmalloc(size_t size);   /* "give me this many bytes" */
void   kfree(void *pointer);   /* "I'm done with these" */
void   memory_stats(size_t *total, size_t *used, unsigned int *pieces);

/* Whole 4 KB "pages", lined up on a 4 KB boundary and wiped clean, as paging needs. */
#define PAGE_SIZE 4096
void  *page_alloc(void);
void   page_free(void *page);

#endif
