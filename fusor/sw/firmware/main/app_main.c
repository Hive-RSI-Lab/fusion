/* Fusor F1 controller. All decisions are in components/fusor_core; this file
 * runs it at 1 kHz and moves lines between it and the host. */
#include <stdio.h>

#include "esp_log.h"
#include "esp_system.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "sdkconfig.h"

#include "comms.h"
#include "fc_core.h"
#include "hal.h"

#define RECORD_MS       100
#define CMDS_PER_TICK   4
#if CONFIG_FUSOR_SIM
#define BUILD_KIND      "simulator, no hardware"
#else
#define BUILD_KIND      "hardware"
#endif

static const char *TAG = "fusor";

QueueHandle_t comms_cmds, comms_usb_out, comms_tcp_out;

static fc_config_t cfg;
static fc_t fc;

void comms_receive(fc_linebuf_t *lb, const char *bytes, int n, fc_src_t src, int client)
{
    for (int i = 0; i < n; i++) {
        if (!fc_line_feed(lb, bytes[i]))
            continue;
        comms_cmd_t m = { .src = src, .client = client };
        m.parse_err = fc_parse_command(lb->buf, &m.cmd);
        xQueueSend(comms_cmds, &m, pdMS_TO_TICKS(10));
    }
}

static void run_commands(uint32_t now)
{
    static comms_out_t out;
    comms_cmd_t m;

    for (int i = 0; i < CMDS_PER_TICK && xQueueReceive(comms_cmds, &m, 0) == pdTRUE; i++) {
        const char *err = m.parse_err;
        const char *name = "?";
        if (!err) {
            name = fc_cmd_name(m.cmd.type);
            err = fc_command(&fc, &m.cmd, m.src, now);
            if (!err && m.cmd.type == FC_CMD_PING)
                continue;       /* a heartbeat needs no answer */
        }
        out.client = m.client;
        out.len = fc_reply(name, err, out.data, sizeof(out.data));
        xQueueSend(m.src == FC_SRC_USB ? comms_usb_out : comms_tcp_out, &out, 0);
    }
}

static void send_record(void)
{
    static comms_out_t out;

    out.client = -1;
    out.len = fc_record(&fc, out.data, sizeof(out.data));
    if (!out.len)
        return;
    xQueueSend(comms_usb_out, &out, 0);
    xQueueSend(comms_tcp_out, &out, 0);
}

static void control_task(void *arg)
{
    fc_inputs_t in = { 0 };
    fc_outputs_t o = { 0 };
    uint32_t next_record = 0;

    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    TickType_t tick = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&tick, 1);
        uint32_t now = (uint32_t)(esp_timer_get_time() / 1000);
        hal_read(&in);
        run_commands(now);
        fc_step(&fc, now, &in, &o);
        hal_write(&o);
        if ((int32_t)(now - next_record) >= 0) {
            next_record = now + RECORD_MS;
            send_record();
        }
        esp_task_wdt_reset();
    }
}

/* Anything but a normal start latches FAULT until the operator resets it. */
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
    cfg = fc_config_default();
#if CONFIG_FUSOR_SIM
    /* An emulator is not real time: a busy machine stalls it for hundreds of
     * ms. No pin is driven in this build. Hardware keeps the default. */
    cfg.loop_max_gap_ms = 2000;
#endif
    hal_init(&cfg);             /* outputs off before anything can fail */

    esp_reset_reason_t why = esp_reset_reason();
    fc_init(&fc, &cfg, abnormal_reset(why));

    esp_err_t e = nvs_flash_init();     /* Wi-Fi calibration data */
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        e = nvs_flash_init();
    }
    ESP_ERROR_CHECK(e);

    comms_cmds = xQueueCreate(8, sizeof(comms_cmd_t));
    comms_usb_out = xQueueCreate(8, sizeof(comms_out_t));
    comms_tcp_out = xQueueCreate(8, sizeof(comms_out_t));
    configASSERT(comms_cmds && comms_usb_out && comms_tcp_out);

    link_start();
    net_start();
    BaseType_t ok = xTaskCreatePinnedToCore(control_task, "control", 6144, NULL,
                                            configMAX_PRIORITIES - 2, NULL, 1);
    configASSERT(ok == pdPASS);
    ESP_LOGI(TAG, "fusor: ready (%s, reset reason %d)", BUILD_KIND, (int)why);
}
