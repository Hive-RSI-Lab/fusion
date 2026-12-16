/* Glow-paschen controller. All decisions are in components/glow_core; this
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
#include "gc_core.h"
#include "gc_proto.h"

#define RECORD_MS       100
#define CMDS_PER_TICK   4
#if CONFIG_GLOW_SIM
#define BUILD_KIND      "simulator, no hardware"
#else
#define BUILD_KIND      "hardware"
#endif

static const char *TAG = "glow";

QueueHandle_t comms_cmds, comms_usb_out;
volatile uint32_t comms_link_drops;

static gc_config_t cfg;
static gc_t c;

void comms_receive(gc_linebuf_t *lb, const char *bytes, int n)
{
    for (int i = 0; i < n; i++) {
        uint32_t before = lb->dropped;
        bool line = gc_line_feed(lb, bytes[i]);
        if (lb->dropped != before)
            comms_link_drops++;         /* over-long line: no reply, counted */
        if (!line)
            continue;
        comms_cmd_t m = { 0 };
        m.parse_err = gc_parse_command(lb->buf, &m.cmd);
        if (xQueueSend(comms_cmds, &m, pdMS_TO_TICKS(10)) != pdTRUE)
            comms_link_drops++;         /* control task behind: command lost, counted */
    }
}

static void send_line(comms_out_t *out)
{
    /* never block the control tick; a full queue loses the line and counts it */
    if (out->len && xQueueSend(comms_usb_out, out, 0) != pdTRUE)
        c.drops++;
}

static void run_commands(uint32_t now)
{
    static comms_out_t out;
    comms_cmd_t m;

    for (int i = 0; i < CMDS_PER_TICK && xQueueReceive(comms_cmds, &m, 0) == pdTRUE; i++) {
        const char *err = m.parse_err;
        const char *name = "?";
        if (!err) {
            name = gc_cmd_name(m.cmd.type);
            err = gc_command(&c, &m.cmd, now);
            if (!err && m.cmd.type == GC_CMD_PING)
                continue;       /* a heartbeat needs no answer */
        }
        out.len = gc_reply(name, err, out.data, sizeof(out.data));
        send_line(&out);
    }
}

static void control_task(void *arg)
{
    static comms_out_t out;
    gc_inputs_t in = { 0 };
    gc_outputs_t o = { 0 };
    uint32_t next_record = 0;
    uint32_t link_seen = 0;

    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    TickType_t tick = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&tick, 1);
        /* After a stall, start again from now rather than run the missed
         * ticks back to back: each step stands for 1 ms of fresh samples,
         * and a burst of steps inside one millisecond would also hold the
         * watchdog kick still. A stall longer than the board watchdog's
         * 100 ms still opens the relay, as it should. */
        if (xTaskGetTickCount() - tick > 2)
            tick = xTaskGetTickCount();
        uint32_t now = (uint32_t)(esp_timer_get_time() / 1000);
        hal_read(&in);
        uint32_t ld = comms_link_drops;
        c.drops += ld - link_seen;
        link_seen = ld;
        run_commands(now);
        gc_step(&c, now, &in, &o);
        hal_write(&o);
        bool want = c.status_req;
        if (want || (int32_t)(now - next_record) >= 0) {
            next_record = now + RECORD_MS;
            out.len = gc_record(&c, out.data, sizeof(out.data));
            send_line(&out);
            if (want) {
                c.status_req = false;
                out.len = gc_config_line(&c, out.data, sizeof(out.data));
                send_line(&out);
            }
        }
        gc_bline_t b;
        if (gc_burst_pop(&c, &b)) {
            out.len = gc_burst_line(&b, out.data, sizeof(out.data));
            send_line(&out);
        }
        gc_event_t ev;
        if (gc_event_pop(&c, &ev)) {
            out.len = gc_event_line(&ev, out.data, sizeof(out.data));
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
    cfg = gc_config_default();
    hal_init(&cfg);             /* outputs off, module held off, dump closed, before anything can fail */

    esp_reset_reason_t why = esp_reset_reason();
    gc_init(&c, &cfg, abnormal_reset(why), (uint32_t)(esp_timer_get_time() / 1000));

    comms_cmds = xQueueCreate(8, sizeof(comms_cmd_t));
    comms_usb_out = xQueueCreate(32, sizeof(comms_out_t));
    configASSERT(comms_cmds && comms_usb_out);

    link_start();
    BaseType_t ok = xTaskCreatePinnedToCore(control_task, "control", 6144, NULL,
                                            configMAX_PRIORITIES - 2, NULL, 1);
    configASSERT(ok == pdPASS);
    ESP_LOGI(TAG, "glow: ready (%s, reset reason %d)", BUILD_KIND, (int)why);
}
