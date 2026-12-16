/* hal.h on the real board: GPIO, the ADS131M06 and DAC80501 on one SPI bus,
 * and the ESP's own ADC for the two supply monitors. Pin map in hal_pins.h.
 *
 * The ADC converts at 4 kSPS and the control tick is 1 ms, so DRDY wakes a
 * task that reads each frame into a ring; hal_read() hands the core the
 * samples that arrived since the last tick. */
#include <math.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

#include "hal.h"
#include "hal_pins.h"

static const char *TAG = "glow_hal";

#define VMON_RATIO      11.0f       /* VIN_MON and VPS_MON dividers: 100 k over 10 k */
#define ADC_FS_V        1.2f        /* ADS131M06 full scale, gain 1 */
#define ADC_RING        64          /* frames; a power of two */
#define ADC_CH_VIN      ADC_CHANNEL_0   /* GPIO1 */
#define ADC_CH_VPS      ADC_CHANNEL_1   /* GPIO2 */

/* ADS131M06 */
#define ADS_REG_CLOCK   0x03
#define ADS_CLOCK_VAL   0x3F0E      /* all 6 channels on, OSR 1024 (4 kSPS at 8.192 MHz), high resolution */
#define ADS_FRAME_B     24          /* (response + 6 channels + CRC) x 3 bytes */

static spi_device_handle_t ads, dac;
static adc_oneshot_unit_handle_t adc1;
static adc_cali_handle_t cali;
static SemaphoreHandle_t drdy;

static volatile gc_sample_t ring[ADC_RING];
static volatile uint32_t wr, rd;
static volatile uint32_t frames_seen;
static float vin_f = NAN, vps_f = NAN;   /* filtered supply readings, see mon_filt() */

static void IRAM_ATTR drdy_isr(void *arg)
{
    BaseType_t w = pdFALSE;
    xSemaphoreGiveFromISR(drdy, &w);
    if (w)
        portYIELD_FROM_ISR();
}

static int32_t s24(const uint8_t *b)
{
    int32_t v = (b[0] << 16) | (b[1] << 8) | b[2];
    return (v & 0x800000) ? v - 0x1000000 : v;
}

static float volts(const uint8_t *b)
{
    return (float)s24(b) * (ADC_FS_V / 8388608.0f);
}

static void ads_xfer(const uint8_t *tx, uint8_t *rx)
{
    spi_transaction_t t = { .length = ADS_FRAME_B * 8, .tx_buffer = tx, .rx_buffer = rx };
    spi_device_polling_transmit(ads, &t);
}

static void ads_write_reg(uint8_t reg, uint16_t val)
{
    uint8_t tx[ADS_FRAME_B * 2] = { 0 }, rx[ADS_FRAME_B * 2];
    uint16_t cmd = 0x6000 | (reg << 7);         /* WREG, one register */
    tx[0] = cmd >> 8; tx[1] = cmd & 0xFF;
    tx[3] = val >> 8; tx[4] = val & 0xFF;
    ads_xfer(tx, rx);
    memset(tx, 0, sizeof(tx));
    ads_xfer(tx, rx);                           /* the answer comes on the next frame */
}

static void adc_task(void *arg)
{
    static const uint8_t tx[ADS_FRAME_B] = { 0 };   /* NULL command */
    uint8_t rx[ADS_FRAME_B];
    for (;;) {
        if (xSemaphoreTake(drdy, pdMS_TO_TICKS(50)) != pdTRUE)
            continue;
        ads_xfer(tx, rx);
        /* frame: response(3) ch0..ch5 (3 each, from byte 3) crc(3) */
        gc_sample_t s;
        s.out = volts(rx + 3);
        s.anode = volts(rx + 6);
        s.pir = volts(rx + 9);                  /* pin volts: the core applies the 9:1 front end */
        s.photo = volts(rx + 12);
        s.g2 = volts(rx + 15);
        ring[wr % ADC_RING] = s;
        wr++;
        frames_seen++;
    }
}

static void gpio_out(int pin, int level)
{
    gpio_config_t g = { .pin_bit_mask = 1ULL << pin, .mode = GPIO_MODE_OUTPUT };
    gpio_set_level(pin, level);
    ESP_ERROR_CHECK(gpio_config(&g));
    gpio_set_level(pin, level);
}

static void gpio_in(int pin)
{
    gpio_config_t g = { .pin_bit_mask = 1ULL << pin, .mode = GPIO_MODE_INPUT };
    ESP_ERROR_CHECK(gpio_config(&g));
}

static void dac_write(float ctrl_v)
{
    static uint16_t last = 0xFFFF;
    float c = ctrl_v < 0 ? 0 : (ctrl_v > GC_CTRL_FS ? GC_CTRL_FS : ctrl_v);
    uint16_t code = (uint16_t)lroundf(c / GC_CTRL_FS * 65535.0f);
    if (code == last)
        return;
    last = code;
    uint8_t tx[3] = { 0x08, code >> 8, code & 0xFF };
    spi_transaction_t t = { .length = 24, .tx_buffer = tx };
    spi_device_polling_transmit(dac, &t);
}

static void dac_reg(uint8_t reg, uint16_t v)
{
    uint8_t tx[3] = { reg, v >> 8, v & 0xFF };
    spi_transaction_t t = { .length = 24, .tx_buffer = tx };
    spi_device_polling_transmit(dac, &t);
}

static void adc_init_esp(void)
{
    adc_oneshot_unit_init_cfg_t u = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&u, &adc1));
    adc_oneshot_chan_cfg_t ch = { .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12 };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc1, ADC_CH_VIN, &ch));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc1, ADC_CH_VPS, &ch));
    adc_cali_curve_fitting_config_t c = {
        .unit_id = ADC_UNIT_1, .chan = ADC_CH_VIN,
        .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12,
    };
    if (adc_cali_create_scheme_curve_fitting(&c, &cali) != ESP_OK) {
        cali = NULL;
        ESP_LOGE(TAG, "no ADC calibration in eFuse: supply readings will be NaN");
    }
}

static float mon_v(adc_channel_t ch)
{
    int mv;
    if (!cali || adc_oneshot_get_calibrated_result(adc1, cali, ch, &mv) != ESP_OK)
        return NAN;
    return mv / 1000.0f * VMON_RATIO;
}

/* The ESP32 ADC reads with a few tens of mV of noise per sample (times 11 here),
 * so one sample a tick could trip the 20 ms VIN and VPS debounces on noise alone.
 * A 4 ms first-order filter (1 kHz ticks) takes the noise down and adds only a
 * few ms to a real trip. A failed read passes NaN through and restarts the filter. */
#define MON_ALPHA       0.25f

static float mon_filt(float *f, float x)
{
    if (!isfinite(x))
        return *f = NAN;
    *f = isfinite(*f) ? *f + MON_ALPHA * (x - *f) : x;
    return *f;
}

void hal_init(const gc_config_t *cfg)
{
    /* Safe levels first, before any peripheral setup can fail. */
    gpio_out(PIN_SDN_HOLD, 1);
    gpio_out(PIN_ARM_EN, 0);
    gpio_out(PIN_DUMP_EN, 0);
    gpio_out(PIN_SOL1_EN, 0);
    gpio_out(PIN_SOL2_EN, 0);
    gpio_out(PIN_BUZZER, 0);
    gpio_out(PIN_LED_ARMED, 0);
    gpio_out(PIN_LED_FAULT, 0);
    gpio_out(PIN_WDOG_KICK, 0);
    gpio_out(PIN_ADC_CS, 1);
    gpio_out(PIN_DAC_CS, 1);
    gpio_out(PIN_ADC_SYNC_RST, 1);
    gpio_in(PIN_LOOP_OK);
    gpio_in(PIN_WDOG_OK);
    gpio_in(PIN_ADC_DRDY);

    spi_bus_config_t bus = {
        .mosi_io_num = PIN_MOSI, .miso_io_num = PIN_MISO, .sclk_io_num = PIN_SCLK,
        .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = 64,
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_DISABLED));
    spi_device_interface_config_t da = {
        .clock_speed_hz = 8000000, .mode = 1, .spics_io_num = PIN_DAC_CS, .queue_size = 1,
    };
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &da, &dac));
    spi_device_interface_config_t ad = {
        .clock_speed_hz = 4000000, .mode = 1, .spics_io_num = PIN_ADC_CS, .queue_size = 1,
    };
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &ad, &ads));

    dac_reg(0x04, 0x0001);              /* BUFF-GAIN: 2.5 V reference x 2 = 5 V full scale */
    dac_write(0.0f);

    adc_init_esp();

    /* ADS131M06: pulse RESET, then set the clock register. */
    gpio_set_level(PIN_ADC_SYNC_RST, 0);
    vTaskDelay(pdMS_TO_TICKS(2));
    gpio_set_level(PIN_ADC_SYNC_RST, 1);
    vTaskDelay(pdMS_TO_TICKS(5));
    ads_write_reg(ADS_REG_CLOCK, ADS_CLOCK_VAL);

    drdy = xSemaphoreCreateBinary();
    configASSERT(drdy);
    xTaskCreatePinnedToCore(adc_task, "adc", 3072, NULL, configMAX_PRIORITIES - 1, NULL, 0);
    ESP_ERROR_CHECK(gpio_set_intr_type(PIN_ADC_DRDY, GPIO_INTR_NEGEDGE));
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(PIN_ADC_DRDY, drdy_isr, NULL));
}

void hal_read(gc_inputs_t *in)
{
    memset(in, 0, sizeof(*in));
    int n = 0;
    uint32_t w = wr;
    if ((uint32_t)(w - rd) > ADC_RING)
        rd = w - GC_MAX_SAMPLES;                /* fell behind: keep the newest */
    while (rd != w && n < GC_MAX_SAMPLES) {
        in->s[n++] = *(const gc_sample_t *)&ring[rd % ADC_RING];
        rd++;
    }
    in->n = n;
    in->vin = mon_filt(&vin_f, mon_v(ADC_CH_VIN));
    in->vps = mon_filt(&vps_f, mon_v(ADC_CH_VPS));
    in->loop_ok = gpio_get_level(PIN_LOOP_OK);
    in->wdog_ok = gpio_get_level(PIN_WDOG_OK);
}

void hal_write(const gc_outputs_t *out)
{
    dac_write(out->ctrl_v);
    gpio_set_level(PIN_ARM_EN, out->arm_en);
    gpio_set_level(PIN_DUMP_EN, out->dump_en);
    gpio_set_level(PIN_SDN_HOLD, out->sdn_hold);
    gpio_set_level(PIN_WDOG_KICK, out->wdog_kick);
    gpio_set_level(PIN_SOL1_EN, out->sol1);
    gpio_set_level(PIN_SOL2_EN, out->sol2);
    gpio_set_level(PIN_BUZZER, out->buzzer);
    gpio_set_level(PIN_LED_ARMED, out->led_armed);
    gpio_set_level(PIN_LED_FAULT, out->led_fault);
}
