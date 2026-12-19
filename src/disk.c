#include "disk.h"
#include "ports.h"

/*
 * An "ATA" disk: the kind of hard disk PCs have used for decades, and the
 * kind QEMU pretends to have. We talk to it through a handful of ports:
 * say which sector (512-byte piece) we want, send a command, wait until the
 * disk is ready, then move the data 2 bytes at a time.
 */

#define ATA_DATA     0x1F0
#define ATA_COUNT    0x1F2  /* how many sectors */
#define ATA_LBA_LOW  0x1F3  /* which sector: bits 0-7   */
#define ATA_LBA_MID  0x1F4  /*               bits 8-15  */
#define ATA_LBA_HIGH 0x1F5  /*               bits 16-23 */
#define ATA_DRIVE    0x1F6  /* which drive, plus bits 24-27 */
#define ATA_STATUS   0x1F7  /* reading: how it's doing */
#define ATA_COMMAND  0x1F7  /* writing: what to do */
#define ATA_CONTROL  0x3F6

#define STATUS_ERROR 0x01
#define STATUS_READY_FOR_DATA 0x08
#define STATUS_FAULT 0x20
#define STATUS_BUSY  0x80

#define CMD_READ     0x20
#define CMD_WRITE    0x30
#define CMD_FLUSH    0xE7
#define CMD_IDENTIFY 0xEC

static int present;
static uint32_t sector_count;

/* Reading the status port 4 times takes long enough for the disk to update it. */
static void short_pause(void)
{
    for (int i = 0; i < 4; i++)
        inb(ATA_STATUS);
}

static int wait_until_not_busy(void)
{
    for (int tries = 0; tries < 1000000; tries++) {
        uint8_t status = inb(ATA_STATUS);
        if (!(status & STATUS_BUSY))
            return (status & (STATUS_ERROR | STATUS_FAULT)) ? -1 : 0;
    }
    return -1; /* gave up waiting */
}

static int wait_for_data(void)
{
    for (int tries = 0; tries < 1000000; tries++) {
        uint8_t status = inb(ATA_STATUS);
        if (status & (STATUS_ERROR | STATUS_FAULT))
            return -1;
        if (!(status & STATUS_BUSY) && (status & STATUS_READY_FOR_DATA))
            return 0;
    }
    return -1;
}

int disk_init(void)
{
    if (inb(ATA_STATUS) == 0xFF)
        return 0;             /* no disk controller at all: the wires just read 1s */
    outb(ATA_CONTROL, 0x02);  /* we'll check on the disk ourselves: no interrupts, please */

    /* Ask the first disk to describe itself. */
    outb(ATA_DRIVE, 0xA0);
    short_pause();
    outb(ATA_COUNT, 0);
    outb(ATA_LBA_LOW, 0);
    outb(ATA_LBA_MID, 0);
    outb(ATA_LBA_HIGH, 0);
    outb(ATA_COMMAND, CMD_IDENTIFY);
    if (inb(ATA_STATUS) == 0)
        return 0; /* nothing there */
    if (wait_until_not_busy() < 0)
        return 0;
    if (inb(ATA_LBA_MID) || inb(ATA_LBA_HIGH))
        return 0; /* something there, but not a hard disk (maybe a CD drive) */
    if (wait_for_data() < 0)
        return 0;

    uint16_t info[256];
    for (int i = 0; i < 256; i++)
        info[i] = inw(ATA_DATA);
    sector_count = (uint32_t)info[60] | (uint32_t)info[61] << 16; /* its size */
    present = sector_count > 0;
    return present;
}

int disk_present(void)
{
    return present;
}

uint32_t disk_sectors(void)
{
    return sector_count;
}

/* Says which sector we want: 28 bits split across four ports. */
static int select_sector(uint32_t sector)
{
    if (!present || sector >= sector_count)
        return -1;
    if (wait_until_not_busy() < 0)
        return -1;
    outb(ATA_DRIVE, (uint8_t)(0xE0 | ((sector >> 24) & 0x0F)));
    outb(ATA_COUNT, 1);
    outb(ATA_LBA_LOW, (uint8_t)sector);
    outb(ATA_LBA_MID, (uint8_t)(sector >> 8));
    outb(ATA_LBA_HIGH, (uint8_t)(sector >> 16));
    return 0;
}

int disk_read(uint32_t sector, void *buffer)
{
    if (select_sector(sector) < 0)
        return -1;
    outb(ATA_COMMAND, CMD_READ);
    short_pause();
    if (wait_for_data() < 0)
        return -1;
    uint16_t *words = buffer;
    for (int i = 0; i < SECTOR_SIZE / 2; i++)
        words[i] = inw(ATA_DATA);
    return 0;
}

int disk_write(uint32_t sector, const void *buffer)
{
    if (select_sector(sector) < 0)
        return -1;
    outb(ATA_COMMAND, CMD_WRITE);
    short_pause();
    if (wait_for_data() < 0)
        return -1;
    const uint16_t *words = buffer;
    for (int i = 0; i < SECTOR_SIZE / 2; i++)
        outw(ATA_DATA, words[i]);
    short_pause();
    return wait_until_not_busy();
}

int disk_flush(void)
{
    if (!present)
        return -1;
    outb(ATA_DRIVE, 0xE0);
    outb(ATA_COMMAND, CMD_FLUSH); /* the disk may hold data back to save time: write it all now */
    short_pause();
    return wait_until_not_busy();
}
