/* Names and web pages, built on top of UDP and TCP. */
#ifndef WEB_H
#define WEB_H

#include <stdint.h>
#include "net.h"

/* DNS: asks QEMU's pretend name server (10.0.2.3) for a name's IP address.
   Returns 0 if found, -1 if no answer came, -2 if the name doesn't exist. */
int dns_lookup(const char *name, ip_address *out);

/* HTTP: fetches http://host[:port]/path into buffer. Returns the number of
   bytes received (the server's whole answer), or a negative number on failure. */
int http_get(const char *url, char *buffer, uint32_t room, char *problem, uint32_t problem_room);

/* Finds where the page starts in the server's answer (after the header lines),
   joining a "chunked" page back together. Returns the page's length. */
int http_body(char *answer, int size, char **body);

/* Turns a web page's HTML into plain text you can read, in place. Puts the
   page's title (if any) in `title`. Returns the text's length. */
int html_to_text(char *html, int size, char *title, uint32_t title_room);

#endif
