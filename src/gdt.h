/* The memory rules table (Global Descriptor Table). The processor insists on one. */
#ifndef GDT_H
#define GDT_H

#include <stdint.h>

#define GDT_KERNEL_CODE 0x08
#define GDT_KERNEL_DATA 0x10
#define GDT_USER_CODE   0x1B  /* row 3, plus "level 3" (programs) */
#define GDT_USER_DATA   0x23  /* row 4, plus "level 3" (programs) */

void gdt_init(void);
void gdt_set_kernel_stack(uint32_t stack_top); /* where the OS works when a program is interrupted */

#endif
