/*
 * Paging: gives every program its own private view of memory.
 * The processor looks up every address a program uses in a "page
 * directory" first. Addresses not listed there, or marked "OS only",
 * simply can't be touched by the program.
 */
#ifndef PAGING_H
#define PAGING_H

#include <stdint.h>

/* Where programs live in their own view of memory. */
#define USER_BASE       0x40000000u            /* programs start here */
#define USER_CODE_SIZE  (64 * 1024)            /* room for a program's code and data */
#define USER_STACK_TOP  0x40400000u            /* the program's scratch area grows down from here */
#define USER_STACK_SIZE (16 * 1024)

void      paging_init(uint32_t memory_top);
uint32_t *paging_kernel_directory(void);
void      paging_switch(uint32_t *directory);

/* A program's private view of memory ("address space"). */
uint32_t *address_space_create(void);
void     *address_space_add_page(uint32_t *directory, uint32_t address); /* returns the page, to fill in */
int       address_space_can_use(uint32_t *directory, uint32_t address, uint32_t length);
void      address_space_destroy(uint32_t *directory);

#endif
