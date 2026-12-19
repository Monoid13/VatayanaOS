/*
 * The network layers, from the bottom up:
 *   Ethernet: frames between cards on the same network, addressed by card (MAC) address
 *   ARP:      "who has IP address 10.0.2.2?" turns an IP address into a card address
 *   IP:       packets addressed by IP address, which routers pass along
 *   ICMP:     small control messages, like "ping" ("are you there?") and its reply
 */
#ifndef NET_H
#define NET_H

#include <stdint.h>

typedef uint32_t ip_address; /* kept in the order it's written: 10.0.2.15 is 0x0A00020F */

int        net_init(void);                       /* 1 if there's a network card */
void       net_receive(const uint8_t *frame, uint32_t length); /* the card calls this */
ip_address net_my_ip(void);
void       net_set_my_ip(ip_address ip);
ip_address net_gateway(void);
void       net_counts(uint32_t *sent, uint32_t *received);

/* Ping: sends "are you there?" and waits up to `wait_ms` for the answer.
   Returns the round-trip time in milliseconds, or -1 if no answer came. */
int        net_ping(ip_address to, uint16_t sequence, uint32_t wait_ms);

int        net_parse_ip(const char *text, ip_address *out);    /* "10.0.2.2" -> address */
void       net_format_ip(ip_address ip, char out[16]);

#endif
