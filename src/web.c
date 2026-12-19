#include "web.h"
#include "string.h"
#include "timer.h"

#define DNS_SERVER 0x0A000203u  /* 10.0.2.3: QEMU's pretend name server */
#define DNS_PORT   53

/*
 * DNS turns names into addresses. The question is one small UDP message:
 *
 *   a 12-byte header:  an id (to match the answer), "please look it up
 *                      fully", and "1 question"
 *   the name:          "example.com" written as 7 e x a m p l e 3 c o m 0
 *                      (each part has its length in front)
 *   what we want:      type 1 ("an IPv4 address"), class 1 ("the internet")
 *
 * The answer repeats the question, then lists answers. Names inside answers
 * are often shortened to a "pointer" back to a name earlier in the message.
 */

static uint16_t be16(const uint8_t *p) { return (uint16_t)(p[0] << 8 | p[1]); }

/* Steps past a name in a DNS message (written out, or as a pointer). */
static int skip_name(const uint8_t *message, int at, int size)
{
    while (at < size) {
        uint8_t length = message[at];
        if (length == 0)
            return at + 1;
        if ((length & 0xC0) == 0xC0)
            return at + 2; /* a pointer: 2 bytes, and the name ends there */
        at += 1 + length;
    }
    return -1;
}

int dns_lookup(const char *name, ip_address *out)
{
    if (net_parse_ip(name, out))
        return 0; /* it's already an address */

    uint8_t question[300];
    uint16_t id = (uint16_t)(timer_ticks() * 40503u);
    int at = 0;
    question[at++] = (uint8_t)(id >> 8);
    question[at++] = (uint8_t)id;
    question[at++] = 0x01; question[at++] = 0x00;  /* "please look it up fully" */
    question[at++] = 0x00; question[at++] = 0x01;  /* 1 question */
    for (int i = 0; i < 6; i++)
        question[at++] = 0;                         /* no answers or extras from us */

    /* The name, as length-prefixed parts. */
    const char *part = name;
    while (*part) {
        const char *end = part;
        while (*end && *end != '.')
            end++;
        int length = (int)(end - part);
        if (length == 0 || length > 63 || at + length + 6 > (int)sizeof(question))
            return -2;
        question[at++] = (uint8_t)length;
        memcpy(question + at, part, (size_t)length);
        at += length;
        part = *end ? end + 1 : end;
    }
    question[at++] = 0;
    question[at++] = 0x00; question[at++] = 0x01;  /* type: IPv4 address */
    question[at++] = 0x00; question[at++] = 0x01;  /* class: internet */

    static uint8_t answer[512];
    for (int attempt = 0; attempt < 2; attempt++) {
        net_udp_listen(5353, answer, sizeof(answer));
        if (net_udp_send(DNS_SERVER, 5353, DNS_PORT, question, (uint32_t)at) < 0)
            return -1;
        int size = net_udp_wait(2000);
        if (size < 12 || be16(answer) != id)
            continue;

        if ((answer[3] & 0x0F) == 3)
            return -2;                              /* "no such name" */
        int answers = be16(answer + 6);
        int pos = skip_name(answer, 12, size);      /* past the repeated question */
        if (pos < 0)
            return -1;
        pos += 4;
        for (int i = 0; i < answers && pos > 0 && pos + 10 <= size; i++) {
            pos = skip_name(answer, pos, size);
            if (pos < 0 || pos + 10 > size)
                break;
            uint16_t type = be16(answer + pos);
            uint16_t data_length = be16(answer + pos + 8);
            pos += 10;
            if (type == 1 && data_length == 4 && pos + 4 <= size) {
                *out = (ip_address)answer[pos] << 24 | (ip_address)answer[pos + 1] << 16 |
                       (ip_address)answer[pos + 2] << 8 | answer[pos + 3];
                return 0;
            }
            pos += data_length; /* something else, like "this name is another name for..." */
        }
        return -2;
    }
    return -1;
}

/* Is there a header line like "Transfer-Encoding: chunked"? (Letter case doesn't matter.) */
static int has_header(const char *headers, const char *end, const char *wanted)
{
    size_t length = strlen(wanted);
    for (const char *c = headers; c + length <= end; c++) {
        size_t i = 0;
        while (i < length) {
            char a = c[i], b = wanted[i];
            if (a >= 'A' && a <= 'Z') a = (char)(a + 32);
            if (b >= 'A' && b <= 'Z') b = (char)(b + 32);
            if (a != b)
                break;
            i++;
        }
        if (i == length)
            return 1;
    }
    return 0;
}

/*
 * A chunked page looks like: "1a\r\n" + 26 bytes + "\r\n" + "10\r\n" + 16 bytes
 * + "\r\n" ... + "0\r\n\r\n". Each size is in hexadecimal. This joins the
 * pieces back together, in place, and returns the page's real length.
 */
int http_unchunk(char *body, int size)
{
    int read = 0, written = 0;
    while (read < size) {
        int chunk = 0, digits = 0;
        for (; read < size; read++, digits++) {
            char c = body[read];
            int value = c >= '0' && c <= '9' ? c - '0' :
                        c >= 'a' && c <= 'f' ? c - 'a' + 10 :
                        c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
            if (value < 0)
                break;
            chunk = chunk * 16 + value;
        }
        while (read < size && body[read] != '\n')
            read++;              /* skip to the end of the size line */
        read++;
        if (digits == 0 || chunk == 0)
            break;               /* the last, empty piece */
        if (chunk > size - read)
            chunk = size - read; /* cut short: keep what we have */
        memmove(body + written, body + read, (size_t)chunk);
        written += chunk;
        read += chunk + 2;       /* the piece, then its "\r\n" */
    }
    body[written] = '\0';
    return written;
}

int http_body(char *answer, int size, char **body)
{
    *body = answer;
    char *end = answer;
    for (char *c = answer; c < answer + size; c++) {
        if (c + 4 <= answer + size && memcmp(c, "\r\n\r\n", 4) == 0) { end = c; *body = c + 4; break; }
        if (c + 2 <= answer + size && memcmp(c, "\n\n", 2) == 0)     { end = c; *body = c + 2; break; }
    }
    int body_size = size - (int)(*body - answer);
    if (has_header(answer, end, "transfer-encoding: chunked"))
        body_size = http_unchunk(*body, body_size);
    return body_size;
}

static void say(char *problem, uint32_t room, const char *text)
{
    strncpy_safe(problem, text, room);
}

/*
 * HTTP, the language of the web, is plain text. We open a TCP connection to
 * the server (port 80 unless the address says otherwise) and send:
 *
 *   GET /path HTTP/1.1
 *   Host: example.com
 *   Connection: close
 *   (a blank line)
 *
 * The server answers with a status line ("HTTP/1.1 200 OK"), some header
 * lines, a blank line, and then the page itself, and closes the connection.
 * Sometimes the page comes "chunked": in pieces, each with its size in front
 * (see http_unchunk).
 */
int http_get(const char *url, char *buffer, uint32_t room, char *problem, uint32_t problem_room)
{
    if (memcmp(url, "http://", 7) == 0)
        url += 7;
    if (memcmp(url, "https://", 8) == 0) {
        say(problem, problem_room, "Secure (https) pages need encryption, which this OS can't do yet.");
        return -1;
    }

    /* Split "example.com:8080/a/b" into host, port and path. */
    char host[100];
    uint32_t length = 0;
    while (url[length] && url[length] != '/' && url[length] != ':' && length + 1 < sizeof(host)) {
        host[length] = url[length];
        length++;
    }
    host[length] = '\0';
    const char *rest = url + length;
    uint16_t port = 80;
    if (*rest == ':') {
        uint32_t value = 0;
        rest++;
        while (*rest >= '0' && *rest <= '9')
            value = value * 10 + (uint32_t)(*rest++ - '0');
        if (value == 0 || value > 65535) {
            say(problem, problem_room, "That port number doesn't look right.");
            return -1;
        }
        port = (uint16_t)value;
    }
    const char *path = *rest == '/' ? rest : "/";
    if (!host[0]) {
        say(problem, problem_room, "Which web site? Try: fetch example.com");
        return -1;
    }

    ip_address ip;
    int found = dns_lookup(host, &ip);
    if (found == -2) {
        say(problem, problem_room, "There's no web site with that name.");
        return -1;
    }
    if (found < 0) {
        say(problem, problem_room, "The name server didn't answer.");
        return -1;
    }

    int connected = net_tcp_connect(ip, port, buffer, room - 1);
    if (connected == -2) {
        say(problem, problem_room, "The computer is there, but no web server is listening.");
        return -1;
    }
    if (connected < 0) {
        say(problem, problem_room, "Couldn't connect: no answer.");
        return -1;
    }

    char request[300];
    uint32_t at = 0;
    const char *parts[] = { "GET ", path, " HTTP/1.1\r\nHost: ", host,
                            "\r\nUser-Agent: PracticeOS\r\nConnection: close\r\n\r\n" };
    for (int i = 0; i < 5; i++)
        for (const char *c = parts[i]; *c && at + 1 < sizeof(request); c++)
            request[at++] = *c;
    if (net_tcp_send(request, at) < 0) {
        net_tcp_close();
        say(problem, problem_room, "The server stopped answering.");
        return -1;
    }
    int size = net_tcp_receive_all(5000);
    net_tcp_close();
    buffer[size] = '\0';
    if (size == 0) {
        say(problem, problem_room, "The server sent nothing back.");
        return -1;
    }
    return size;
}

/*
 * Reading a web page as text. HTML is text with "tags" in angle brackets,
 * like <p> (a paragraph) or <b> (bold). To read it as plain text:
 *   - drop the tags, but start a new line for ones that start a new block
 *     (paragraphs, headings, list items, line breaks...);
 *   - drop everything inside <script> and <style>: that's code, not text;
 *   - keep the <title> separately;
 *   - turn "entities" like &amp; and &lt; back into & and <;
 *   - squash runs of spaces and blank lines, which HTML ignores anyway.
 */

static int tag_is(const char *tag, int length, const char *name)
{
    int n = (int)strlen(name);
    if (length < n)
        return 0;
    for (int i = 0; i < n; i++) {
        char c = tag[i];
        if (c >= 'A' && c <= 'Z')
            c = (char)(c + 32);
        if (c != name[i])
            return 0;
    }
    return length == n || tag[n] == ' ' || tag[n] == '>' || tag[n] == '/' || tag[n] == '\t' || tag[n] == '\n';
}

static const char *const block_tags[] = {
    "p", "/p", "br", "br/", "div", "/div", "h1", "/h1", "h2", "/h2", "h3", "/h3",
    "li", "tr", "/tr", "ul", "/ul", "ol", "/ol", "table", "/table", "hr", "pre", "/pre",
};

int html_to_text(char *html, int size, char *title, uint32_t title_room)
{
    int read = 0, written = 0;
    int skipping = 0;          /* inside <script> or <style> */
    int in_title = 0;
    uint32_t title_length = 0;
    int space_pending = 0, newlines = 2;
    title[0] = '\0';

    while (read < size) {
        char c = html[read];
        if (c == '<') {
            int start = read + 1, end = start;
            while (end < size && html[end] != '>')
                end++;
            const char *tag = html + start;
            int length = end - start;
            read = end + 1;
            if (tag_is(tag, length, "script") || tag_is(tag, length, "style"))
                skipping = 1;
            else if (tag_is(tag, length, "/script") || tag_is(tag, length, "/style"))
                skipping = 0;
            else if (tag_is(tag, length, "title"))
                in_title = 1;
            else if (tag_is(tag, length, "/title"))
                in_title = 0;
            else
                for (size_t i = 0; i < sizeof(block_tags) / sizeof(block_tags[0]); i++)
                    if (tag_is(tag, length, block_tags[i])) {
                        if (newlines < 2 && written > 0) {
                            html[written++] = '\n';
                            newlines++;
                        }
                        space_pending = 0;
                        break;
                    }
            continue;
        }
        read++;
        if (skipping)
            continue;

        if (c == '&') { /* an entity, like &amp; */
            static const struct { const char *name; char letter; } entities[] = {
                { "amp;", '&' }, { "lt;", '<' }, { "gt;", '>' }, { "quot;", '"' },
                { "#39;", '\'' }, { "nbsp;", ' ' }, { "apos;", '\'' },
            };
            for (size_t i = 0; i < sizeof(entities) / sizeof(entities[0]); i++) {
                size_t n = strlen(entities[i].name);
                if (read + (int)n <= size && memcmp(html + read, entities[i].name, n) == 0) {
                    c = entities[i].letter;
                    read += (int)n;
                    break;
                }
            }
        }
        if (c == '\r' || c == '\n' || c == '\t')
            c = ' ';

        if (in_title) {
            if (!(c == ' ' && title_length == 0) && title_length + 1 < title_room)
                title[title_length++] = c;
            title[title_length] = '\0';
            continue;
        }
        if (c == ' ') {
            space_pending = 1;
            continue;
        }
        if (space_pending && newlines == 0)
            html[written++] = ' ';
        space_pending = 0;
        html[written++] = c;
        newlines = 0;
    }
    while (written > 0 && (html[written - 1] == '\n' || html[written - 1] == ' '))
        written--;
    html[written] = '\0';
    while (title_length > 0 && title[title_length - 1] == ' ')
        title[--title_length] = '\0';
    return written;
}
