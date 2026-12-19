#include "pci.h"
#include "ports.h"

/*
 * A card's settings are read through two ports: write "which bus, which
 * slot, which setting" to 0xCF8, then read (or write) the value at 0xCFC.
 * Settings 0x00: who made it and which model. 0x04: switches, e.g. "may
 * use memory by itself". 0x10: where to talk to it. 0x3C: its interrupt line.
 */

#define PCI_ADDRESS 0xCF8
#define PCI_DATA    0xCFC

static uint32_t address_of(uint8_t bus, uint8_t slot, uint8_t function, uint8_t offset)
{
    return 0x80000000u | (uint32_t)bus << 16 | (uint32_t)slot << 11 |
           (uint32_t)function << 8 | (offset & 0xFC);
}

uint32_t pci_read(const struct pci_card *card, uint8_t offset)
{
    outl(PCI_ADDRESS, address_of(card->bus, card->slot, card->function, offset));
    return inl(PCI_DATA);
}

void pci_write(const struct pci_card *card, uint8_t offset, uint32_t value)
{
    outl(PCI_ADDRESS, address_of(card->bus, card->slot, card->function, offset));
    outl(PCI_DATA, value);
}

/* Looks in every slot of every bus for a card from this maker, of this model. */
int pci_find(uint16_t vendor, uint16_t device, struct pci_card *found)
{
    for (int bus = 0; bus < 256; bus++) {
        for (int slot = 0; slot < 32; slot++) {
            struct pci_card card = { (uint8_t)bus, (uint8_t)slot, 0, 0, 0 };
            uint32_t id = pci_read(&card, 0x00);
            if ((id & 0xFFFF) == 0xFFFF)
                continue; /* empty slot */
            card.vendor = id & 0xFFFF;
            card.device = id >> 16;
            if (card.vendor == vendor && card.device == device) {
                *found = card;
                return 1;
            }
        }
    }
    return 0;
}
