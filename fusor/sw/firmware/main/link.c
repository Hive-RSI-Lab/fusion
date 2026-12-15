/* The wired link: native USB (CDC-ACM), or UART0 in the simulator build. One
 * task owns it. */
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sdkconfig.h"

#include "comms.h"

#if CONFIG_FUSOR_SIM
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
    /* no host: the line is dropped after 20 ms */
    usb_serial_jtag_write_bytes(buf, n, pdMS_TO_TICKS(20));
}
#endif

static void link_task(void *arg)
{
    static fc_linebuf_t lb;
    static comms_out_t out;
    char rx[64];

    for (;;) {
        int n = link_read(rx, sizeof(rx));
        if (n > 0)
            comms_receive(&lb, rx, n, FC_SRC_USB, 0);
        while (xQueueReceive(comms_usb_out, &out, 0) == pdTRUE)
            link_write(out.data, (int)out.len);
    }
}

void link_start(void)
{
    open_link();
    xTaskCreatePinnedToCore(link_task, "link", 4096, NULL, 5, NULL, 0);
}
