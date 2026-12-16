/* The wired link: native USB (CDC-ACM), or UART0 in the simulator build. One
 * task owns it. */
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sdkconfig.h"

#include "comms.h"

#if CONFIG_PROBE_SIM
#include "driver/uart.h"

static void open_link(void)
{
    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 1024, 4096, 0, NULL, 0));
}

static int link_read(char *buf, int n)
{
    return uart_read_bytes(UART_NUM_0, buf, n, pdMS_TO_TICKS(10));
}

static void link_write(const char *buf, int n)
{
    uart_write_bytes(UART_NUM_0, buf, n);
}
#else
#include "driver/usb_serial_jtag.h"

static void open_link(void)
{
    usb_serial_jtag_driver_config_t c = { .tx_buffer_size = 2048, .rx_buffer_size = 1024 };
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&c));
}

static int link_read(char *buf, int n)
{
    return usb_serial_jtag_read_bytes(buf, n, pdMS_TO_TICKS(10));
}

static void link_write(const char *buf, int n)
{
    /* no host: the piece is dropped after 20 ms */
    usb_serial_jtag_write_bytes(buf, n, pdMS_TO_TICKS(20));
}
#endif

/* Two copies, so the control task can finish a new sweep while the last one
 * is still being written. */
static pc_sweep_t snap[2];
static volatile uint32_t snap_seq;
static uint32_t sent_seq;

void comms_sweep_post(const pc_sweep_t *s)
{
    memcpy(&snap[s->seq & 1], s, sizeof(*s));
    snap_seq = s->seq;
}

static void send_sweep(uint32_t seq)
{
    static char piece[PC_RECORD_MAX];
    pc_sweepfmt_t f;
    size_t n;

    pc_sweepfmt_begin(&f, &snap[seq & 1]);
    while ((n = pc_sweepfmt_next(&f, piece, sizeof(piece))) > 0)
        link_write(piece, (int)n);
}

static void link_task(void *arg)
{
    static pc_linebuf_t lb;
    static comms_out_t out;
    char rx[64];

    for (;;) {
        int n = link_read(rx, sizeof(rx));
        if (n > 0)
            comms_receive(&lb, rx, n);
        while (xQueueReceive(comms_usb_out, &out, 0) == pdTRUE)
            link_write(out.data, (int)out.len);
        uint32_t s = snap_seq;
        if (s != sent_seq) {
            sent_seq = s;
            send_sweep(s);
        }
    }
}

void link_start(void)
{
    open_link();
    xTaskCreatePinnedToCore(link_task, "link", 4096, NULL, 5, NULL, 0);
}
