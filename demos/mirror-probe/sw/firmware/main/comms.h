/* Queues between the control task and the USB link. The control task never
 * blocks on them: a slow host loses lines, not control ticks. */
#ifndef COMMS_H
#define COMMS_H

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "pc_proto.h"

typedef struct {
    pc_cmd_t cmd;
    const char *parse_err;  /* non-NULL: reply with this, run nothing */
} comms_cmd_t;

typedef struct {
    size_t len;
    char data[PC_RECORD_MAX];
} comms_out_t;

extern QueueHandle_t comms_cmds;    /* link -> control */
extern QueueHandle_t comms_usb_out; /* control -> USB (UART0 in sim) */

/* Feed received bytes; full lines are parsed and queued. */
void comms_receive(pc_linebuf_t *lb, const char *bytes, int n);

/* Hand a finished sweep to the link task, which writes it as one line (about
 * 8 kB, in pieces) between the queued lines. The data is copied. */
void comms_sweep_post(const pc_sweep_t *s);

void link_start(void);

#endif
