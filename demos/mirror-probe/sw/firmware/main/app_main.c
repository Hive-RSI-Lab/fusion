/* Mirror-probe controller. All decisions are in components/probe_core; this
 * file runs it at 1 kHz and moves lines between it and the host. */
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
#ifdef CONFIG_PROBE_SIM
#include "pp_plant.h"
#endif
#include "pc_core.h"
#include "pc_proto.h"

#define RECORD_MS       100
#define CMDS_PER_TICK   4
#if CONFIG_PROBE_SIM
#define BUILD_KIND      "simulator, no hardware"
#else
#define BUILD_KIND      "hardware"
#endif

static const char *TAG = "probe";

QueueHandle_t comms_cmds, comms_usb_out;
static volatile bool trip_now;  /* a trip does not wait its turn in the queue */

static pc_config_t cfg;
static pc_t c;

void comms_receive(pc_linebuf_t *lb, const char *bytes, int n)
{
    for (int i = 0; i < n; i++) {
        if (!pc_line_feed(lb, bytes[i]))
            continue;
        comms_cmd_t m = { 0 };
        m.parse_err = pc_parse_command(lb->buf, &m.cmd);
        if (!m.parse_err && m.cmd.type == PC_CMD_TRIP)
            trip_now = true;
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
            name = pc_cmd_name(m.cmd.type);
            err = pc_command(&c, &m.cmd, now);
            if (!err && m.cmd.type == PC_CMD_PING)
                continue;       /* a heartbeat needs no answer */
        }
        out.len = pc_reply(name, err, out.data, sizeof(out.data));
        send_line(&out);
    }
}

static void control_task(void *arg)
{
    static comms_out_t out;
    pc_inputs_t in = { 0 };
    pc_outputs_t o = { 0 };
    uint32_t next_record = 0, posted_seq = 0;
    float z_seen = -1.0f;

    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    TickType_t tick = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&tick, 1);
        /* After a stall, start again from now rather than run the missed
         * ticks back to back: each step stands for 1 ms of fresh samples. */
        if (xTaskGetTickCount() - tick > 2)
            tick = xTaskGetTickCount();
        uint32_t now = (uint32_t)(esp_timer_get_time() / 1000);
        hal_read(&in);
        if (trip_now) {
            static const pc_cmd_t t = { .type = PC_CMD_TRIP };
            trip_now = false;
            pc_command(&c, &t, now);
        }
        run_commands(now);
        if (c.z_mm != z_seen) {
            z_seen = c.z_mm;
            hal_position(z_seen);
        }
#ifdef CONFIG_PROBE_SIM
        {   /* the self-test runs with the probe out of the plasma */
            extern pp_t plant;
            static bool was_testing;
            if (c.testing != was_testing) {
                was_testing = c.testing;
                plant.open = c.testing;
            }
        }
#endif
        pc_step(&c, now, &in, &o);
        hal_write(&o);
        bool want = c.status_req;
        if (want || (int32_t)(now - next_record) >= 0) {
            next_record = now + RECORD_MS;
            out.len = pc_status_line(&c, out.data, sizeof(out.data));
            send_line(&out);
            if (want) {
                c.status_req = false;
                out.len = pc_config_line(&c, out.data, sizeof(out.data));
                send_line(&out);
            }
        }
        if (c.res.seq != posted_seq) {
            posted_seq = c.res.seq;
            comms_sweep_post(&c.res);
        }
        pc_event_t ev;
        if (pc_event_pop(&c, &ev)) {
            out.len = pc_event_line(&ev, out.data, sizeof(out.data));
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
    cfg = pc_config_default();
    hal_init(&cfg);             /* NEG_EN and DRV_EN low, before anything can fail */

    esp_reset_reason_t why = esp_reset_reason();
    pc_init(&c, &cfg, abnormal_reset(why), (uint32_t)(esp_timer_get_time() / 1000));

    comms_cmds = xQueueCreate(8, sizeof(comms_cmd_t));
    comms_usb_out = xQueueCreate(32, sizeof(comms_out_t));
    configASSERT(comms_cmds && comms_usb_out);

    link_start();
    BaseType_t ok = xTaskCreatePinnedToCore(control_task, "control", 6144, NULL,
                                            configMAX_PRIORITIES - 2, NULL, 1);
    configASSERT(ok == pdPASS);
    ESP_LOGI(TAG, "probe: ready (%s, reset reason %d)", BUILD_KIND, (int)why);
}
