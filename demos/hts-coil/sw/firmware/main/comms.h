/* Queues between the control task and the USB link. The control task never
 * blocks on them: a slow host loses lines, not control ticks. */
#ifndef COMMS_H
#define COMMS_H

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "hc_proto.h"

typedef struct {
    hc_cmd_t cmd;
    const char *parse_err;  /* non-NULL: reply with this, run nothing */
} comms_cmd_t;

typedef struct {
    size_t len;
    char data[HC_RECORD_MAX];
} comms_out_t;

extern QueueHandle_t comms_cmds;    /* link -> control */
extern QueueHandle_t comms_usb_out; /* control -> USB (UART0 in sim) */

/* Feed received bytes; full lines are parsed and queued. */
void comms_receive(hc_linebuf_t *lb, const char *bytes, int n);

void link_start(void);

#endif
