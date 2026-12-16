/* The host protocol: newline-delimited JSON, one object per line. */
#ifndef PC_PROTO_H
#define PC_PROTO_H

#include <stdbool.h>
#include <stddef.h>
#include "pc_core.h"

#define PC_LINE_MAX 200     /* longest command line accepted */
#define PC_RECORD_MAX 640   /* any buffer handed to a formatter this size is enough */

/* Parse one command line (no newline). Strict: a flat object, known keys only,
 * no repeats, only the keys the command takes. Returns NULL and fills *cmd,
 * or a short reason. */
const char *pc_parse_command(const char *line, pc_cmd_t *cmd);

const char *pc_cmd_name(pc_cmd_type_t t);

/* Each formatter writes one newline-terminated line and returns its length,
 * or 0 if buf is too small. */
size_t pc_status_line(const pc_t *c, char *buf, size_t n);   /* 10 Hz status */
size_t pc_config_line(const pc_t *c, char *buf, size_t n);   /* the set values */
size_t pc_event_line(const pc_event_t *e, char *buf, size_t n);
size_t pc_reply(const char *cmd, const char *err, char *buf, size_t n);

/* A sweep record is about 8 kB, so it is written in pieces. The pieces, written
 * back to back, make one line. Call begin, then next until it returns 0. */
typedef struct {
    const pc_sweep_t *s;
    int stage, idx;
} pc_sweepfmt_t;

void pc_sweepfmt_begin(pc_sweepfmt_t *f, const pc_sweep_t *s);
size_t pc_sweepfmt_next(pc_sweepfmt_t *f, char *buf, size_t n);  /* n >= PC_RECORD_MAX */

/* Splits a byte stream into command lines. Over-long lines are dropped whole. */
typedef struct {
    char buf[PC_LINE_MAX + 1];
    size_t len;
    bool overflow;
} pc_linebuf_t;

bool pc_line_feed(pc_linebuf_t *lb, char ch);

#endif
