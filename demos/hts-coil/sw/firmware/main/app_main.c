/* HTS coil controller. All decisions are in components/hts_core; this file
 * runs it at 1 kHz and moves lines between it and the host. */
#include <stdio.h>

#include "esp_log.h"
#include "esp_system.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sdkconfig.h"

#include "comms.h"
#include "hal.h"
#include "hc_core.h"
#include "hc_proto.h"

#define RECORD_MS       100
#define CMDS_PER_TICK   4
#if CONFIG_HTS_SIM
#define BUILD_KIND      "simulator, no hardware"
#else
#define BUILD_KIND      "hardware"
#endif

static const char *TAG = "hts";

QueueHandle_t comms_cmds, comms_usb_out;

static hc_config_t cfg;
static hc_t c;

void comms_receive(hc_linebuf_t *lb, const char *bytes, int n)
{
    for (int i = 0; i < n; i++) {
        if (!hc_line_feed(lb, bytes[i]))
            continue;
        comms_cmd_t m = { 0 };
        m.parse_err = hc_parse_command(lb->buf, &m.cmd);
        xQueueSend(comms_cmds, &m, pdMS_TO_TICKS(10));
    }
}

static void send_line(comms_out_t *out)
{
    if (out->len)
        xQueueSend(comms_usb_out, out, 0);
}

static void run_commands(uint32_t now)
{
    static comms_out_t out;
    comms_cmd_t m;

    for (int i = 0; i < CMDS_PER_TICK && xQueueReceive(comms_cmds, &m, 0) == pdTRUE; i++) {
        const char *err = m.parse_err;
        const char *name = "?";
        if (!err) {
            name = hc_cmd_name(m.cmd.type);
            err = hc_command(&c, &m.cmd, now);
            if (!err && m.cmd.type == HC_CMD_PING)
                continue;       /* a heartbeat needs no answer */
        }
        out.len = hc_reply(name, err, out.data, sizeof(out.data));
        send_line(&out);
    }
}

static void control_task(void *arg)
{
    static comms_out_t out;
    hc_inputs_t in = { 0 };
    hc_outputs_t o = { 0 };
    uint32_t next_record = 0;

    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    TickType_t tick = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&tick, 1);
        /* After a stall, start again from now rather than run the missed
         * ticks back to back: each step stands for 1 ms of fresh samples
         * (the dI/dt window), and a burst of steps inside one millisecond
         * would also hold the watchdog kick still. A stall longer than the
         * external watchdog's window still trips the latch, as it should. */
        if (xTaskGetTickCount() - tick > 2)
            tick = xTaskGetTickCount();
        uint32_t now = (uint32_t)(esp_timer_get_time() / 1000);
        hal_read(&in);
        run_commands(now);
        hc_step(&c, now, &in, &o);
        hal_write(&o);
        if ((int32_t)(now - next_record) >= 0) {
            next_record = now + RECORD_MS;
            out.len = hc_record(&c, out.data, sizeof(out.data));
            send_line(&out);
        }
        if (hc_bursting(&c)) {
            out.len = hc_burst(&c, out.data, sizeof(out.data));
            send_line(&out);
        }
        if (c.pt_new) {
            c.pt_new = false;
            out.len = hc_point(&c, out.data, sizeof(out.data));
            send_line(&out);
        }
        esp_task_wdt_reset();
    }
}

/* Anything but a normal start comes up in TRIP until the operator resets. */
static bool abnormal_reset(esp_reset_reason_t r)
{
    switch (r) {
    case ESP_RST_POWERON:
    case ESP_RST_EXT:
    case ESP_RST_SW:
    case ESP_RST_USB:
    case ESP_RST_JTAG:
        return false;
    default:
        return true;
    }
}

void app_main(void)
{
    cfg = hc_config_default();
    hal_init(&cfg);             /* outputs off, TRIP_REQ high, before anything can fail */

    esp_reset_reason_t why = esp_reset_reason();
    hc_init(&c, &cfg, abnormal_reset(why), (uint32_t)(esp_timer_get_time() / 1000));

    comms_cmds = xQueueCreate(8, sizeof(comms_cmd_t));
    comms_usb_out = xQueueCreate(8, sizeof(comms_out_t));
    configASSERT(comms_cmds && comms_usb_out);

    link_start();
    BaseType_t ok = xTaskCreatePinnedToCore(control_task, "control", 6144, NULL,
                                            configMAX_PRIORITIES - 2, NULL, 1);
    configASSERT(ok == pdPASS);
    ESP_LOGI(TAG, "hts: ready (%s, reset reason %d)", BUILD_KIND, (int)why);
}
