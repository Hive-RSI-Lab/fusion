/* The host protocol: newline-delimited JSON, one object per line. */
#ifndef GC_PROTO_H
#define GC_PROTO_H

#include <stdbool.h>
#include <stddef.h>
#include "gc_core.h"

#define GC_LINE_MAX 200     /* longest command line accepted */
#define GC_RECORD_MAX 640   /* any line the controller sends fits in this */

/* Parse one command line (no newline). Strict: a flat object, known keys only,
 * no repeats, only the keys the command takes. Returns NULL and fills *cmd,
 * or a short reason. */
const char *gc_parse_command(const char *line, gc_cmd_t *cmd);

const char *gc_cmd_name(gc_cmd_type_t t);

/* Each formatter writes one newline-terminated line and returns its length,
 * or 0 if buf is too small. */
size_t gc_record(const gc_t *c, char *buf, size_t n);                  /* 10 Hz status */
size_t gc_config_line(const gc_t *c, char *buf, size_t n);             /* the set values */
size_t gc_burst_line(const gc_bline_t *b, char *buf, size_t n);        /* 1 kHz sample */
size_t gc_event_line(const gc_event_t *e, char *buf, size_t n);        /* shot, glow, fill, decay */
size_t gc_reply(const char *cmd, const char *err, char *buf, size_t n);

/* Splits a byte stream into command lines. Over-long lines are dropped whole. */
typedef struct {
    char buf[GC_LINE_MAX + 1];
    size_t len;
    bool overflow;
    uint32_t dropped;       /* over-long lines dropped so far */
} gc_linebuf_t;

/* Feed one byte; returns true when buf holds a complete non-empty line. The
 * line stays valid until the next call. */
bool gc_line_feed(gc_linebuf_t *lb, char ch);

#endif
