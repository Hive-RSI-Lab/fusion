/* Queues between the control task and the links. The control task never blocks
 * on them: a slow host loses lines, not control ticks. */
#ifndef COMMS_H
#define COMMS_H

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "fc_proto.h"

typedef struct {
    fc_src_t src;
    int client;             /* TCP slot, or 0 */
    fc_cmd_t cmd;
    const char *parse_err;  /* non-NULL: reply with this, run nothing */
} comms_cmd_t;

typedef struct {
    int client;             /* TCP slot, or -1 for all */
    size_t len;
    char data[FC_RECORD_MAX];
} comms_out_t;

extern QueueHandle_t comms_cmds;    /* links -> control */
extern QueueHandle_t comms_usb_out; /* control -> USB (UART0 in sim) */
extern QueueHandle_t comms_tcp_out; /* control -> TCP */

/* Feed received bytes; full lines are parsed and queued. */
void comms_receive(fc_linebuf_t *lb, const char *bytes, int n, fc_src_t src, int client);

void link_start(void);
void net_start(void);

#endif
