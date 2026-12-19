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
#define PROTOCOL_TCP  6
#define PROTOCOL_UDP  17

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


/* --- UDP: short messages, sent and forgotten ---------------------------- */

/*
 * UDP adds just one thing to IP: "port" numbers, so one computer can have
 * many conversations at once (port 53 for name lookups, 80 for web pages...).
 * There's no promise the message arrives: if it's lost, it's lost.
 */

struct udp_header {
    uint16_t from_port, to_port;
    uint16_t length;
    uint16_t checksum;   /* 0 means "not used", which UDP allows */
} __attribute__((packed));

static uint16_t udp_listen_port;
static uint8_t *udp_buffer;
static uint32_t udp_room;
static volatile int32_t udp_received; /* -1 until something arrives */

int net_udp_send(ip_address to, uint16_t from_port, uint16_t to_port, const void *data, uint32_t length)
{
    uint8_t packet[1472];
    if (length > sizeof(packet) - sizeof(struct udp_header))
        return -1;
    struct udp_header *u = (struct udp_header *)packet;
    u->from_port = swap16(from_port);
    u->to_port = swap16(to_port);
    u->length = swap16((uint16_t)(sizeof(*u) + length));
    u->checksum = 0;
    memcpy(packet + sizeof(*u), data, length);
    return ip_send(to, PROTOCOL_UDP, packet, sizeof(*u) + length, 0);
}

void net_udp_listen(uint16_t port, void *buffer, uint32_t room)
{
    uint32_t flags = irq_save();
    udp_listen_port = port;
    udp_buffer = buffer;
    udp_room = room;
    udp_received = -1;
    irq_restore(flags);
}

int net_udp_wait(uint32_t wait_ms)
{
    uint32_t end = timer_ticks() + wait_ms / 10 + 1;
    while (udp_received < 0 && timer_ticks() < end)
        timer_sleep(10);
    int got = udp_received;
    udp_listen_port = 0;
    return got;
}

static void udp_receive(const uint8_t *data, uint32_t length)
{
    if (length < sizeof(struct udp_header))
        return;
    const struct udp_header *u = (const struct udp_header *)data;
    if (!udp_listen_port || swap16(u->to_port) != udp_listen_port || udp_received >= 0)
        return;
    uint32_t size = swap16(u->length);
    if (size < sizeof(*u) || size > length)
        return;
    size -= sizeof(*u);
    if (size > udp_room)
        size = udp_room;
    memcpy(udp_buffer, data + sizeof(*u), size);
    udp_received = (int32_t)size;
}

/* --- TCP: a reliable two-way connection --------------------------------- */

/*
 * TCP turns lost-and-jumbled packets into a dependable stream of bytes, like
 * a phone call instead of postcards:
 *   - Opening ("the handshake"): we send SYN ("let's talk, I'll start
 *     counting from X"), they answer SYN+ACK ("OK, I'll count from Y, and
 *     I got your X"), we answer ACK.
 *   - Every byte is numbered. Each side keeps saying "I've got everything up
 *     to byte N" (ACK). Anything not acknowledged in time is sent again.
 *   - Closing: each side sends FIN ("I'm done talking").
 * This is a small version: one connection at a time, and it only accepts
 * bytes in the right order (the other side re-sends anything we skip).
 */

struct tcp_header {
    uint16_t from_port, to_port;
    uint32_t sequence;       /* the number of our first byte here */
    uint32_t acknowledge;    /* "I've got everything before this number" */
    uint8_t  header_length;  /* top 4 bits: length in 4-byte units */
    uint8_t  flags;
    uint16_t window;         /* how many more bytes we have room for */
    uint16_t checksum;
    uint16_t urgent;
} __attribute__((packed));

#define TCP_FIN 0x01
#define TCP_SYN 0x02
#define TCP_RST 0x04
#define TCP_PSH 0x08
#define TCP_ACK 0x10

enum { TCP_CLOSED, TCP_SYN_SENT, TCP_OPEN, TCP_THEY_CLOSED, TCP_RESET };

static struct {
    volatile int state;
    ip_address peer;
    uint8_t peer_mac[6];
    uint16_t my_port, peer_port;
    uint32_t my_next;        /* the number of the next byte we'll send */
    volatile uint32_t acked; /* how far they've acknowledged */
    uint32_t their_next;     /* the number of the next byte we expect from them */
    uint8_t *buffer;
    uint32_t room;
    volatile uint32_t used;
} tcp;

static uint16_t next_port = 49152;

/* TCP's checksum also covers a "pretend header" with both IP addresses. */
static uint16_t tcp_checksum(ip_address from, ip_address to, const uint8_t *segment, uint32_t length)
{
    static uint8_t scratch[12 + 1480];
    uint32_t *words = (uint32_t *)scratch;
    words[0] = swap32(from);
    words[1] = swap32(to);
    scratch[8] = 0;
    scratch[9] = PROTOCOL_TCP;
    scratch[10] = (uint8_t)(length >> 8);
    scratch[11] = (uint8_t)length;
    memcpy(scratch + 12, segment, length);
    return checksum(scratch, 12 + length);
}

static void tcp_send_segment(uint8_t flags, const void *data, uint32_t length)
{
    uint8_t segment[sizeof(struct tcp_header) + 1400];
    if (length > 1400)
        return;
    struct tcp_header *t = (struct tcp_header *)segment;
    t->from_port = swap16(tcp.my_port);
    t->to_port = swap16(tcp.peer_port);
    t->sequence = swap32(tcp.my_next);
    t->acknowledge = swap32((flags & TCP_ACK) ? tcp.their_next : 0);
    t->header_length = (sizeof(*t) / 4) << 4;
    t->flags = flags;
    t->window = swap16((uint16_t)(tcp.room - tcp.used > 60000 ? 60000 : tcp.room - tcp.used));
    t->checksum = 0;
    t->urgent = 0;
    memcpy(segment + sizeof(*t), data, length);
    t->checksum = tcp_checksum(my_ip, tcp.peer, segment, sizeof(*t) + length);
    ip_send(tcp.peer, PROTOCOL_TCP, segment, sizeof(*t) + length, tcp.peer_mac);
}

static void tcp_receive(ip_address from, const uint8_t *data, uint32_t length)
{
    if (length < sizeof(struct tcp_header) || tcp.state == TCP_CLOSED || from != tcp.peer)
        return;
    const struct tcp_header *t = (const struct tcp_header *)data;
    if (swap16(t->to_port) != tcp.my_port || swap16(t->from_port) != tcp.peer_port)
        return;
    uint32_t header = (uint32_t)(t->header_length >> 4) * 4;
    if (header < sizeof(*t) || header > length)
        return;
    const uint8_t *payload = data + header;
    uint32_t size = length - header;
    uint32_t sequence = swap32(t->sequence);

    if (t->flags & TCP_RST) {
        tcp.state = TCP_RESET; /* "no thanks": nothing is listening there */
        return;
    }
    if (t->flags & TCP_ACK)
        tcp.acked = swap32(t->acknowledge);

    if (tcp.state == TCP_SYN_SENT) {
        if ((t->flags & (TCP_SYN | TCP_ACK)) == (TCP_SYN | TCP_ACK) && tcp.acked == tcp.my_next + 1) {
            tcp.my_next++;               /* our SYN counts as one byte */
            tcp.their_next = sequence + 1;
            tcp.state = TCP_OPEN;
            tcp_send_segment(TCP_ACK, 0, 0); /* the handshake's last step */
        }
        return;
    }

    if (sequence != tcp.their_next) {
        if (size > 0 || (t->flags & TCP_FIN))
            tcp_send_segment(TCP_ACK, 0, 0); /* out of order: say where we're up to, so they re-send */
        return;
    }
    if (size > 0) {
        uint32_t space = tcp.room - tcp.used;
        if (size > space)
            size = space; /* the rest will be sent again later */
        memcpy(tcp.buffer + tcp.used, payload, size);
        tcp.used += size;
        tcp.their_next += size;
    }
    if (t->flags & TCP_FIN) {
        tcp.their_next++;               /* their FIN counts as one byte too */
        tcp.state = TCP_THEY_CLOSED;
    }
    if (size > 0 || (t->flags & TCP_FIN))
        tcp_send_segment(TCP_ACK, 0, 0);
}

int net_tcp_connect(ip_address to, uint16_t port, void *buffer, uint32_t room)
{
    uint32_t flags = irq_save();
    tcp.state = TCP_CLOSED;
    irq_restore(flags);
    if (!resolve(to, tcp.peer_mac, 1000))
        return -1;

    flags = irq_save();
    tcp.peer = to;
    tcp.peer_port = port;
    tcp.my_port = next_port++;
    if (next_port == 0)
        next_port = 49152;
    tcp.my_next = timer_ticks() * 2654435761u; /* start counting somewhere hard to guess */
    tcp.acked = 0;
    tcp.their_next = 0;
    tcp.buffer = buffer;
    tcp.room = room;
    tcp.used = 0;
    tcp.state = TCP_SYN_SENT;
    irq_restore(flags);

    for (int attempt = 0; attempt < 3; attempt++) {
        tcp_send_segment(TCP_SYN, 0, 0);
        uint32_t end = timer_ticks() + 100; /* a second */
        while (tcp.state == TCP_SYN_SENT && timer_ticks() < end)
            timer_sleep(10);
        if (tcp.state != TCP_SYN_SENT)
            break;
    }
    if (tcp.state == TCP_OPEN)
        return 0;
    int result = tcp.state == TCP_RESET ? -2 : -1;
    tcp.state = TCP_CLOSED;
    return result;
}

int net_tcp_send(const void *data, uint32_t length)
{
    if (tcp.state != TCP_OPEN || length > 1400)
        return -1;
    uint32_t start = tcp.my_next;
    for (int attempt = 0; attempt < 4; attempt++) {
        uint32_t flags = irq_save();
        tcp.my_next = start;
        tcp_send_segment(TCP_PSH | TCP_ACK, data, length);
        tcp.my_next = start + length;
        irq_restore(flags);
        uint32_t end = timer_ticks() + 100;
        while ((int32_t)(tcp.acked - tcp.my_next) < 0 && tcp.state == TCP_OPEN && timer_ticks() < end)
            timer_sleep(10);
        if ((int32_t)(tcp.acked - tcp.my_next) >= 0 || tcp.state != TCP_OPEN)
            break;
    }
    return (int32_t)(tcp.acked - tcp.my_next) >= 0 ? 0 : -1;
}

/* Waits until they've finished sending (or it goes quiet for `quiet_ms`). Returns the bytes received. */
int net_tcp_receive_all(uint32_t quiet_ms)
{
    uint32_t last_used = 0;
    uint32_t quiet_since = timer_ticks();
    while (tcp.state == TCP_OPEN) {
        if (tcp.used != last_used) {
            last_used = tcp.used;
            quiet_since = timer_ticks();
        }
        if (tcp.used == tcp.room || timer_ticks() - quiet_since > quiet_ms / 10)
            break;
        timer_sleep(10);
    }
    return (int)tcp.used;
}

void net_tcp_close(void)
{
    if (tcp.state == TCP_OPEN || tcp.state == TCP_THEY_CLOSED) {
        uint32_t flags = irq_save();
        tcp_send_segment(TCP_FIN | TCP_ACK, 0, 0); /* "I'm done too" */
        tcp.my_next++;
        irq_restore(flags);
        timer_sleep(50);
    }
    tcp.state = TCP_CLOSED;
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
        else if (ip->protocol == PROTOCOL_UDP)
            udp_receive(payload + header, total - header);
        else if (ip->protocol == PROTOCOL_TCP)
            tcp_receive(swap32(ip->from), payload + header, total - header);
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
