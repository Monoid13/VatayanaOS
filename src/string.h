/* Basic text and memory helpers. Normal programs borrow these from the OS; we are the OS. */
#ifndef STRING_H
#define STRING_H

#include <stddef.h>

void  *memset(void *dest, int value, size_t count);
void  *memcpy(void *dest, const void *src, size_t count);
void  *memmove(void *dest, const void *src, size_t count);
size_t strlen(const char *text);
int    strcmp(const char *a, const char *b);
int    memcmp(const void *a, const void *b, size_t count);
char  *strncpy_safe(char *dest, const char *src, size_t size);

#endif
