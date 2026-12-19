#include "net.h"
#include "netcard.h"
#include "string.h"
#include "timer.h"
#include "interrupts.h"

/*
 * QEMU's pretend network (called "user networking") always looks like this:
 *   us:              10.0.2.15
 *   the router:      10.0.2.2   (the "gateway": the way out to everything else)
 * Everything on 10.0.2.x can be reached directly; anything else goes via the router.
 */

#define MY_DEFAULT_IP  0x0A00020Fu   /* 10.0.2.15 */
#define GATEWAY_IP     0x0A000202u   /* 10.0.2.2  */
#define NETMASK        0xFFFFFF00u   /* the first three numbers say "which network" */

#define TYPE_IP  0x0800
#define TYPE_ARP 0x0806
#define PROTOCOL_ICMP 1

/* Networks send numbers biggest byte first ("big-endian"); this processor stores
   them smallest byte first. These swap between the two. */
static uint16_t swap16(uint16_t v) { return (uint16_t)(v << 8 | v >> 8); }
static uint32_t swap32(uint32_t v)
{
    return v << 24 | (v & 0xFF00) << 8 | (v >> 8 & 0xFF00) | v >> 24;
}

struct ethernet {
    uint8_t to[6];
    uint8_t from[6];
    uint16_t type;
} __attribute__((packed));

struct arp {
    uint16_t hardware, protocol;
    uint8_t hardware_length, protocol_length;
    uint16_t operation;          /* 1 = "who has...?", 2 = "I have!" */
    uint8_t sender_mac[6];
    uint32_t sender_ip;
    uint8_t target_mac[6];
    uint32_t target_ip;
} __attribute__((packed));

struct ip_header {
    uint8_t version_and_length;  /* 0x45: version 4, 5 x 4 = 20 bytes long */
    uint8_t service;
    uint16_t total_length;
    uint16_t id;
    uint16_t fragment;
    uint8_t ttl;                 /* "time to live": each router takes one off */
    uint8_t protocol;
    uint16_t checksum;
    uint32_t from;
    uint32_t to;
} __attribute__((packed));

struct icmp {
    uint8_t type;                /* 8 = ping, 0 = ping reply */
    uint8_t code;
    uint16_t checksum;
    uint16_t id;
    uint16_t sequence;
} __attribute__((packed));

static uint8_t my_mac[6];
static ip_address my_ip = MY_DEFAULT_IP;
static uint32_t frames_sent, frames_received;
static uint16_t next_ip_id;

/* --- Remembering card addresses (the ARP table) ---------------------- */

#define ARP_SLOTS 8
static struct { ip_address ip; uint8_t mac[6]; int used; } arp_table[ARP_SLOTS];
static int arp_next;

static void arp_remember(ip_address ip, const uint8_t mac[6])
{
    for (int i = 0; i < ARP_SLOTS; i++) {
        if (arp_table[i].used && arp_table[i].ip == ip) {
            memcpy(arp_table[i].mac, mac, 6);
            return;
        }
    }
    arp_table[arp_next].ip = ip;
    memcpy(arp_table[arp_next].mac, mac, 6);
    arp_table[arp_next].used = 1;
    arp_next = (arp_next + 1) % ARP_SLOTS;
}

static int arp_lookup(ip_address ip, uint8_t mac[6])
{
    for (int i = 0; i < ARP_SLOTS; i++) {
        if (arp_table[i].used && arp_table[i].ip == ip) {
            memcpy(mac, arp_table[i].mac, 6);
            return 1;
        }
    }
    return 0;
}

/* --- Sending ------------------------------------------------------------ */

static uint8_t out_frame[1514];

static int ethernet_send(const uint8_t to[6], uint16_t type, const void *payload, uint32_t length)
{
    if (length > sizeof(out_frame) - sizeof(struct ethernet))
        return -1;
    uint32_t flags = irq_save(); /* out_frame is shared */
    struct ethernet *e = (struct ethernet *)out_frame;
    memcpy(e->to, to, 6);
    memcpy(e->from, my_mac, 6);
    e->type = swap16(type);
    memcpy(out_frame + sizeof(*e), payload, length);
    int result = netcard_send(out_frame, sizeof(*e) + length);
    if (result == 0)
        frames_sent++;
    irq_restore(flags);
    return result;
}

static void arp_send(uint16_t operation, const uint8_t to_mac[6], ip_address to_ip)
{
    static const uint8_t everyone[6] = { 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF };
    struct arp a;
    a.hardware = swap16(1);            /* Ethernet */
    a.protocol = swap16(TYPE_IP);
    a.hardware_length = 6;
    a.protocol_length = 4;
    a.operation = swap16(operation);
    memcpy(a.sender_mac, my_mac, 6);
    a.sender_ip = swap32(my_ip);
    memcpy(a.target_mac, operation == 1 ? (const uint8_t *)"\0\0\0\0\0\0" : to_mac, 6);
    a.target_ip = swap32(to_ip);
    ethernet_send(operation == 1 ? everyone : to_mac, TYPE_ARP, &a, sizeof(a));
}

/* Finds the card address for an IP address, asking "who has...?" if we don't know it. */
static int resolve(ip_address ip, uint8_t mac[6], uint32_t wait_ms)
{
    /* Not on our network? Then it goes to the router. */
    ip_address next_hop = (ip & NETMASK) == (my_ip & NETMASK) ? ip : GATEWAY_IP;
    if (arp_lookup(next_hop, mac))
        return 1;
    arp_send(1, 0, next_hop);
    uint32_t end = timer_ticks() + wait_ms / 10 + 1;
    while (timer_ticks() < end) {
        if (arp_lookup(next_hop, mac))
            return 1;
        timer_sleep(10);
    }
    return 0;
}

/* The "checksum" lets the receiver spot damaged packets: add up all the
   16-bit pieces, fold in the overflow, and flip every bit. */
static uint16_t checksum(const void *data, uint32_t length)
{
    const uint8_t *bytes = data;
    uint32_t sum = 0;
    for (uint32_t i = 0; i + 1 < length; i += 2)
        sum += (uint32_t)bytes[i] << 8 | bytes[i + 1];
    if (length & 1)
        sum += (uint32_t)bytes[length - 1] << 8;
    while (sum >> 16)
        sum = (sum & 0xFFFF) + (sum >> 16);
    return swap16((uint16_t)~sum);
}

static int ip_send(ip_address to, uint8_t protocol, const void *payload, uint32_t length,
                   const uint8_t *known_mac)
{
    uint8_t packet[1480];
    if (length > sizeof(packet) - sizeof(struct ip_header))
        return -1;
    uint8_t mac[6];
    if (known_mac)
        memcpy(mac, known_mac, 6);
    else if (!resolve(to, mac, 1000))
        return -1;

    struct ip_header *ip = (struct ip_header *)packet;
    ip->version_and_length = 0x45;
    ip->service = 0;
    ip->total_length = swap16((uint16_t)(sizeof(*ip) + length));
    ip->id = swap16(next_ip_id++);
    ip->fragment = 0;
    ip->ttl = 64;
    ip->protocol = protocol;
    ip->checksum = 0;
    ip->from = swap32(my_ip);
    ip->to = swap32(to);
    ip->checksum = checksum(ip, sizeof(*ip));
    memcpy(packet + sizeof(*ip), payload, length);
    return ethernet_send(mac, TYPE_IP, packet, sizeof(*ip) + length);
}

/* --- Receiving ---------------------------------------------------------- */

/* What the last ping reply said, for net_ping to pick up. */
static volatile int reply_arrived;
static volatile uint16_t reply_sequence;

static void icmp_receive(const struct ip_header *ip, const uint8_t *data, uint32_t length,
                         const uint8_t *from_mac)
{
    if (length < sizeof(struct icmp))
        return;
    const struct icmp *message = (const struct icmp *)data;

    if (message->type == 8) {
        /* Someone pinged us: send back exactly what they sent, as a reply. */
        uint8_t reply[1400];
        if (length > sizeof(reply))
            return;
        memcpy(reply, data, length);
        struct icmp *answer = (struct icmp *)reply;
        answer->type = 0;
        answer->checksum = 0;
        answer->checksum = checksum(reply, length);
        ip_send(swap32(ip->from), PROTOCOL_ICMP, reply, length, from_mac);
    } else if (message->type == 0 && swap16(message->id) == 0x5053) {
        reply_sequence = swap16(message->sequence);
        reply_arrived = 1;
    }
}

void net_receive(const uint8_t *frame, uint32_t length)
{
    if (length < sizeof(struct ethernet))
        return;
    frames_received++;
    const struct ethernet *e = (const struct ethernet *)frame;
    const uint8_t *payload = frame + sizeof(*e);
    uint32_t payload_length = length - sizeof(*e);
    uint16_t type = swap16(e->type);

    if (type == TYPE_ARP && payload_length >= sizeof(struct arp)) {
        const struct arp *a = (const struct arp *)payload;
        arp_remember(swap32(a->sender_ip), a->sender_mac);
        if (swap16(a->operation) == 1 && swap32(a->target_ip) == my_ip)
            arp_send(2, a->sender_mac, swap32(a->sender_ip)); /* "that's me!" */
    } else if (type == TYPE_IP && payload_length >= sizeof(struct ip_header)) {
        const struct ip_header *ip = (const struct ip_header *)payload;
        uint32_t header = (uint32_t)(ip->version_and_length & 0x0F) * 4;
        uint32_t total = swap16(ip->total_length);
        if ((ip->version_and_length >> 4) != 4 || header < 20 || total > payload_length || total < header)
            return;
        if (swap32(ip->to) != my_ip)
            return; /* not for us */
        if (ip->protocol == PROTOCOL_ICMP)
            icmp_receive(ip, payload + header, total - header, e->from);
    }
}

/* --- For the shell ------------------------------------------------------ */

int net_init(void)
{
    if (!netcard_init())
        return 0;
    netcard_mac(my_mac);
    return 1;
}

ip_address net_my_ip(void)      { return my_ip; }
void net_set_my_ip(ip_address ip) { my_ip = ip; }
ip_address net_gateway(void)    { return GATEWAY_IP; }

void net_counts(uint32_t *sent, uint32_t *received)
{
    *sent = frames_sent;
    *received = frames_received;
}

int net_ping(ip_address to, uint16_t sequence, uint32_t wait_ms)
{
    if (!netcard_present())
        return -1;
    if (to == my_ip)
        return 0; /* pinging ourselves: of course we're here, no need to use the network */
    uint8_t message[sizeof(struct icmp) + 32];
    struct icmp *ping = (struct icmp *)message;
    ping->type = 8;
    ping->code = 0;
    ping->checksum = 0;
    ping->id = swap16(0x5053);           /* "PS", for Practice OS: so we recognise our replies */
    ping->sequence = swap16(sequence);
    for (uint32_t i = 0; i < 32; i++)
        message[sizeof(struct icmp) + i] = (uint8_t)('a' + i % 26);
    ping->checksum = checksum(message, sizeof(message));

    uint32_t start = timer_ticks();
    reply_arrived = 0;
    if (ip_send(to, PROTOCOL_ICMP, message, sizeof(message), 0) < 0)
        return -1;
    uint32_t end = start + wait_ms / 10 + 1;
    while (timer_ticks() < end) {
        if (reply_arrived && reply_sequence == sequence)
            return (int)((timer_ticks() - start) * 10);
        timer_sleep(10);
    }
    return -1;
}

int net_parse_ip(const char *text, ip_address *out)
{
    ip_address ip = 0;
    for (int part = 0; part < 4; part++) {
        int value = 0, digits = 0;
        while (*text >= '0' && *text <= '9') {
            value = value * 10 + (*text++ - '0');
            if (++digits > 3)
                return 0;
        }
        if (digits == 0 || value > 255)
            return 0;
        ip = ip << 8 | (uint32_t)value;
        if (part < 3 && *text++ != '.')
            return 0;
    }
    if (*text)
        return 0;
    *out = ip;
    return 1;
}

void net_format_ip(ip_address ip, char out[16])
{
    int length = 0;
    for (int part = 3; part >= 0; part--) {
        unsigned int value = (ip >> (part * 8)) & 0xFF;
        if (value >= 100)
            out[length++] = (char)('0' + value / 100);
        if (value >= 10)
            out[length++] = (char)('0' + value / 10 % 10);
        out[length++] = (char)('0' + value % 10);
        if (part)
            out[length++] = '.';
    }
    out[length] = '\0';
}
