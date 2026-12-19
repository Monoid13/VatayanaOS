/* The network card driver: sends and receives raw network messages ("frames"). */
#ifndef NETCARD_H
#define NETCARD_H

#include <stdint.h>

int  netcard_init(void);                          /* 1 if a card was found */
int  netcard_present(void);
void netcard_mac(uint8_t mac[6]);                 /* the card's own address */
int  netcard_send(const void *frame, uint32_t length);

#endif
