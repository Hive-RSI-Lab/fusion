/* The host protocol: newline-delimited JSON, one object per line. */
#ifndef HC_PROTO_H
#define HC_PROTO_H

#include <stdbool.h>
#include <stddef.h>
#include "hc_core.h"

#define HC_LINE_MAX 200     /* longest command line accepted */
#define HC_RECORD_MAX 560   /* any line the controller sends fits in this */

/* Parse one command line (no newline). Strict: a flat object, known keys only,
 * no repeats, only the keys the command takes. Returns NULL and fills *cmd,
 * or a short reason. */
const char *hc_parse_command(const char *line, hc_cmd_t *cmd);

const char *hc_cmd_name(hc_cmd_type_t t);

/* Each formatter writes one newline-terminated line and returns its length,
 * or 0 if buf is too small. */
size_t hc_record(const hc_t *c, char *buf, size_t n);   /* 10 Hz status */
size_t hc_burst(const hc_t *c, char *buf, size_t n);    /* 1 kHz test sample */
size_t hc_point(const hc_t *c, char *buf, size_t n);    /* staircase or cal result */
size_t hc_reply(const char *cmd, const char *err, char *buf, size_t n);

/* Splits a byte stream into command lines. Over-long lines are dropped whole. */
typedef struct {
    char buf[HC_LINE_MAX + 1];
    size_t len;
    bool overflow;
} hc_linebuf_t;

/* Feed one byte; returns true when buf holds a complete non-empty line. The
 * line stays valid until the next call. */
bool hc_line_feed(hc_linebuf_t *lb, char ch);

#endif
