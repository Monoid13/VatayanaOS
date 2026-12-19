#include "netcard.h"
#include "pci.h"
#include "ports.h"
#include "interrupts.h"
#include "memory.h"
#include "string.h"
#include "net.h"

/*
 * The RTL8139: a cheap, very common network card from the 1990s, which QEMU
 * can pretend to be. It copies frames to and from memory by itself (this is
 * called DMA), so the driver mostly hands it addresses:
 *
 *   Receiving: we give it one big "ring" of memory. It writes each frame it
 *   receives one after another, wrapping round at the end, and taps us on the
 *   shoulder (an interrupt). We read the frames and say how far we've got.
 *
 *   Sending: it has 4 send slots, used in turn. We copy a frame into the
 *   slot's memory, then write its length, which starts the sending.
 */

#define VENDOR_REALTEK 0x10EC
#define DEVICE_RTL8139 0x8139

/* The card's settings, as offsets from where it lives. */
#define REG_MAC          0x00
#define REG_SEND_STATUS  0x10  /* + 4 per slot */
#define REG_SEND_ADDRESS 0x20  /* + 4 per slot */
#define REG_RING_START   0x30
#define REG_COMMAND      0x37
#define REG_READ_POINT   0x38
#define REG_INT_MASK     0x3C
#define REG_INT_STATUS   0x3E
#define REG_RECEIVE_RULE 0x44
#define REG_POWER        0x52

#define COMMAND_RESET     0x10
#define COMMAND_RECEIVE   0x08
#define COMMAND_SEND      0x04
#define COMMAND_RING_EMPTY 0x01

#define INT_RECEIVED 0x0001
#define INT_SENT     0x0004

#define SEND_DONE    0x2000    /* in a slot's status: "I've finished with this slot" */

#define RING_SIZE    8192
#define SLOT_SIZE    1536

static int present;
static uint16_t io;            /* where the card's settings start */
static uint8_t mac[6];
static uint8_t *ring;
static uint32_t ring_read;     /* how far into the ring we've read */
static uint8_t *slots[4];
static int next_slot;

static void received(struct registers *regs)
{
    (void)regs;
    uint16_t status = inw(io + REG_INT_STATUS);
    outw(io + REG_INT_STATUS, status); /* "got it" */
    if (!(status & INT_RECEIVED))
        return;

    while (!(inb(io + REG_COMMAND) & COMMAND_RING_EMPTY)) {
        /* Each frame in the ring starts with 2 bytes of status and 2 of length. */
        uint16_t frame_status = *(uint16_t *)(ring + ring_read);
        uint16_t length = *(uint16_t *)(ring + ring_read + 2);
        if (!(frame_status & 0x01) || length < 4 || length > SLOT_SIZE)
            break; /* a damaged frame: give up on this batch */

        net_receive(ring + ring_read + 4, length - 4u); /* the last 4 bytes are a checksum */

        ring_read = (ring_read + length + 4 + 3) & ~3u; /* the next frame starts on a 4-byte boundary */
        ring_read %= RING_SIZE;
        outw(io + REG_READ_POINT, (uint16_t)(ring_read - 16)); /* the card wants it 16 less: a quirk */
    }
}

int netcard_init(void)
{
    struct pci_card card;
    if (!pci_find(VENDOR_REALTEK, DEVICE_RTL8139, &card))
        return 0;

    io = (uint16_t)(pci_read(&card, 0x10) & ~3u);
    pci_write(&card, 0x04, pci_read(&card, 0x04) | 0x05); /* allow port access and DMA */
    int irq = (int)(pci_read(&card, 0x3C) & 0xFF);

    outb(io + REG_POWER, 0x00);                /* wake up */
    outb(io + REG_COMMAND, COMMAND_RESET);     /* start afresh */
    for (int tries = 0; (inb(io + REG_COMMAND) & COMMAND_RESET) && tries < 1000000; tries++)
        ;

    /* The ring needs a little spare room at the end, because a frame can run past it. */
    ring = kmalloc(RING_SIZE + 16 + 1536);
    for (int i = 0; i < 4; i++)
        slots[i] = kmalloc(SLOT_SIZE);
    if (!ring || !slots[3])
        return 0;

    outl(io + REG_RING_START, (uint32_t)ring);
    outw(io + REG_INT_MASK, INT_RECEIVED | INT_SENT);
    outl(io + REG_RECEIVE_RULE, 0x0F | (1 << 7)); /* accept frames for us and for everyone; wrap the ring */
    outb(io + REG_COMMAND, COMMAND_RECEIVE | COMMAND_SEND);

    for (int i = 0; i < 6; i++)
        mac[i] = inb(io + REG_MAC + i);

    if (irq > 0 && irq < 16)
        irq_set_handler(irq, received);
    present = 1;
    return 1;
}

int netcard_present(void)
{
    return present;
}

void netcard_mac(uint8_t out[6])
{
    memcpy(out, mac, 6);
}

int netcard_send(const void *frame, uint32_t length)
{
    if (!present || length > SLOT_SIZE)
        return -1;
    uint32_t flags = irq_save();
    int slot = next_slot;
    next_slot = (next_slot + 1) % 4;

    /* Wait until the card has finished with this slot's last frame. */
    uint32_t status = inl(io + REG_SEND_STATUS + 4 * slot);
    for (int tries = 0; status != 0 && !(status & SEND_DONE) && tries < 1000000; tries++)
        status = inl(io + REG_SEND_STATUS + 4 * slot);

    memcpy(slots[slot], frame, length);
    if (length < 60) { /* the smallest frame allowed: pad with zeros */
        memset(slots[slot] + length, 0, 60 - length);
        length = 60;
    }
    outl(io + REG_SEND_ADDRESS + 4 * slot, (uint32_t)slots[slot]);
    outl(io + REG_SEND_STATUS + 4 * slot, length); /* writing the length starts sending */
    irq_restore(flags);
    return 0;
}
