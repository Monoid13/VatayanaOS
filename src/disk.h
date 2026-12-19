/* The disk driver: reads and writes the (pretend) hard disk, 512 bytes at a time. */
#ifndef DISK_H
#define DISK_H

#include <stdint.h>

#define SECTOR_SIZE 512

int      disk_init(void);                                  /* 1 if a disk was found */
int      disk_present(void);
uint32_t disk_sectors(void);                               /* how many 512-byte pieces it holds */
int      disk_read(uint32_t sector, void *buffer);         /* 0 = it worked */
int      disk_write(uint32_t sector, const void *buffer);  /* 0 = it worked */
int      disk_flush(void);                                 /* make sure it's really saved */

#endif
