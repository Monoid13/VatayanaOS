/*
 * The PCI bus: where expansion cards (network cards, graphics cards...) are
 * plugged in. Every card has a small "settings" area that says who made it,
 * what it is, and where to talk to it.
 */
#ifndef PCI_H
#define PCI_H

#include <stdint.h>

struct pci_card {
    uint8_t bus, slot, function;
    uint16_t vendor, device;   /* who made it, and which model */
};

int      pci_find(uint16_t vendor, uint16_t device, struct pci_card *found); /* 1 if found */
uint32_t pci_read(const struct pci_card *card, uint8_t offset);
void     pci_write(const struct pci_card *card, uint8_t offset, uint32_t value);

#endif
