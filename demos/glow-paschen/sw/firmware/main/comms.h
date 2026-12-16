/* Queues between the control task and the USB link. The control task never
 * blocks on them: a slow host loses lines, not control ticks. */
#ifndef COMMS_H
#define COMMS_H

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "gc_proto.h"

typedef struct {
    gc_cmd_t cmd;
    const char *parse_err;  /* non-NULL: reply with this, run nothing */
} comms_cmd_t;

typedef struct {
    size_t len;
    char data[GC_RECORD_MAX];
} comms_out_t;

extern QueueHandle_t comms_cmds;    /* link -> control */
extern QueueHandle_t comms_usb_out; /* control -> USB (UART0 in sim) */
/* Input lines lost on the link side (over-long, or the command queue full).
 * Written by the link task only; the control task adds it to the record's drops. */
extern volatile uint32_t comms_link_drops;

/* Feed received bytes; full lines are parsed and queued. */
void comms_receive(gc_linebuf_t *lb, const char *bytes, int n);

void link_start(void);

#endif
