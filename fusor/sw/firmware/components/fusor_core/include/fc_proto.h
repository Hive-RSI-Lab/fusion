/* The host protocol: newline-delimited JSON, one object per line. */
#ifndef FC_PROTO_H
#define FC_PROTO_H

#include <stdbool.h>
#include <stddef.h>
#include "fc_core.h"

#define FC_LINE_MAX 200     /* longest command line accepted */
#define FC_RECORD_MAX 480   /* a record always fits in this */

/* Parse one command line (no newline). Strict: a flat object, known keys only,
 * no repeats. Returns NULL and fills *cmd, or a short reason. */
const char *fc_parse_command(const char *line, fc_cmd_t *cmd);

const char *fc_cmd_name(fc_cmd_type_t t);

/* Format the telemetry record, newline-terminated. Returns its length, or 0 if
 * buf is too small. */
size_t fc_record(const fc_t *c, char *buf, size_t n);

/* Format a command reply, newline-terminated. err == NULL means accepted. */
size_t fc_reply(const char *cmd, const char *err, char *buf, size_t n);

/* Splits a byte stream into command lines. Over-long lines are dropped whole. */
typedef struct {
    char buf[FC_LINE_MAX + 1];
    size_t len;
    bool overflow;
} fc_linebuf_t;

/* Feed one byte; returns true when buf holds a complete non-empty line. The
 * line stays valid until the next call. */
bool fc_line_feed(fc_linebuf_t *lb, char ch);

#endif
