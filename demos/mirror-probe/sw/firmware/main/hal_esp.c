/* hal.h on the real board: GPIO, the ADS131M04 and DAC80501 on one SPI bus,
 * and the ESP's own ADC for the two supply monitors. Pin map in hal_pins.h.
 *
 * The ADC converts at 4 kSPS and the control tick is 1 ms, so DRDY wakes a
 * task that reads each frame into a ring; hal_read() averages the frames that
 * arrived since the last tick. The scale factors are the probe-drv schematic's
 * (DESIGN.md section 4); BUILD.md step 2 checks them against a meter. */
#include <math.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/ledc.h"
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

static const char *TAG = "probe_hal";

#define V24_RATIO       11.0f       /* 24 V monitor divider */
#define VNEG_RATIO      28.0f       /* VNEG = VREF + (pin - VREF) * ratio */
#define VREF_V          2.5f
#define ADC_FS_V        1.2f        /* ADS131M04 full scale, gain 1 */
#define I_HIGH_FS_A     PC_I_HIGH_FS_A      /* 1.2 V at the ADC = this current */
#define I_LOW_FS_A      PC_I_LOW_FS_A
#define VPROBE_RATIO    84.333f     /* (10 M + 120 k) / 120 k, about PC_VMID_V */
#define ADC_RING        64          /* frames; a power of two */
#define ADC_CH_V24      ADC_CHANNEL_0   /* GPIO1 */
#define ADC_CH_VNEG     ADC_CHANNEL_1   /* GPIO2 */
#define MAX_PER_TICK    16

/* ADS131M04 */
#define ADS_REG_CLOCK   0x03
#define ADS_CLOCK_VAL   0x0F0E      /* 4 channels on, OSR 1024 (4 kSPS at 8.192 MHz), high resolution */
#define ADS_FRAME_B     18          /* (response + 4 channels + CRC) x 3 bytes */

typedef struct {
    float hi, lo, vp, drv;          /* volts at the ADC pins */
} sample_t;

static spi_device_handle_t ads, dac;
static adc_oneshot_unit_handle_t adc1;
static adc_cali_handle_t cali;
static SemaphoreHandle_t drdy;

static volatile sample_t ring[ADC_RING];
static volatile uint32_t wr, rd;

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
        /* frame: response(3) ch0..ch3 (3 each, from byte 3) crc(3) */
        sample_t s;
        s.hi = volts(rx + 3);
        s.lo = volts(rx + 6);
        s.vp = volts(rx + 9);
        s.drv = volts(rx + 12);
        ring[wr % ADC_RING] = s;
        wr++;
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

static void dac_write_code(uint16_t code)
{
    static uint32_t last = 0x10000;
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
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc1, ADC_CH_V24, &ch));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc1, ADC_CH_VNEG, &ch));
    adc_cali_curve_fitting_config_t c = {
        .unit_id = ADC_UNIT_1, .chan = ADC_CH_V24,
        .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12,
    };
    if (adc_cali_create_scheme_curve_fitting(&c, &cali) != ESP_OK) {
        cali = NULL;
        ESP_LOGE(TAG, "no ADC calibration in eFuse: rail readings will be NaN");
    }
}

/* Pin volts, or NaN. */
static float pin_v(adc_channel_t ch)
{
    int mv;
    if (!cali || adc_oneshot_get_calibrated_result(adc1, cali, ch, &mv) != ESP_OK)
        return NAN;
    return mv / 1000.0f;
}

static void clkin_start(void)
{
    ledc_timer_config_t t = {
        .speed_mode = LEDC_LOW_SPEED_MODE, .duty_resolution = LEDC_TIMER_1_BIT,
        .timer_num = LEDC_TIMER_0, .freq_hz = 8192000, .clk_cfg = LEDC_AUTO_CLK,
    };
    ESP_ERROR_CHECK(ledc_timer_config(&t));
    ledc_channel_config_t ch = {
        .gpio_num = PIN_ADC_CLKIN, .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_0, .timer_sel = LEDC_TIMER_0, .duty = 1, .hpoint = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&ch));
}

void hal_init(const pc_config_t *cfg)
{
    /* Safe levels first, before any peripheral setup can fail. */
    gpio_out(PIN_NEG_EN, 0);
    gpio_out(PIN_DRV_EN, 0);
    gpio_out(PIN_FAULT_CLR, 0);
    gpio_out(PIN_LED_STATUS, 0);
    gpio_out(PIN_LED_FAULT, 0);
    gpio_out(PIN_ADC_CS, 1);
    gpio_out(PIN_DAC_CS, 1);
    gpio_out(PIN_ADC_SYNC_RST, 1);
    gpio_in(PIN_LOOP_OK);
    gpio_in(PIN_DRV_FLAG);
    gpio_in(PIN_HWTRIP);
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

    dac_reg(0x04, 0x0101);              /* REF-DIV and BUFF-GAIN: 2.5 V / 2 x 2 = 2.5 V full scale */
    dac_write_code(pc_dac_code(0.0f));  /* the driver is disabled; 0 V when it is not */

    adc_init_esp();
    clkin_start();

    /* ADS131M04: pulse RESET, then set the clock register. */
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

void hal_read(pc_inputs_t *in)
{
    memset(in, 0, sizeof(*in));
    float hi = 0, lo = 0, vp = 0, drv = 0;
    int n = 0;
    uint32_t w = wr;
    if ((uint32_t)(w - rd) > ADC_RING)
        rd = w - MAX_PER_TICK;                  /* fell behind: keep the newest */
    while (rd != w && n < MAX_PER_TICK) {
        sample_t s = *(const sample_t *)&ring[rd % ADC_RING];
        hi += s.hi; lo += s.lo; vp += s.vp; drv += s.drv;
        n++;
        rd++;
    }
    in->adc_n = n;
    if (n) {
        in->i_high_a = hi / n / ADC_FS_V * I_HIGH_FS_A;
        in->i_low_a = lo / n / ADC_FS_V * I_LOW_FS_A;
        in->v_probe = PC_VMID_V + vp / n * VPROBE_RATIO;
        in->v_drv = PC_VMID_V + drv / n * VPROBE_RATIO;
    }
    in->v24 = pin_v(ADC_CH_V24) * V24_RATIO;
    in->v_neg = VREF_V + (pin_v(ADC_CH_VNEG) - VREF_V) * VNEG_RATIO;
    in->loop_ok = gpio_get_level(PIN_LOOP_OK);
    in->drv_flag_ok = gpio_get_level(PIN_DRV_FLAG);
    in->hwtrip_ok = gpio_get_level(PIN_HWTRIP);
}

void hal_write(const pc_outputs_t *out)
{
    dac_write_code(out->dac_code);
    gpio_set_level(PIN_NEG_EN, out->neg_en);
    gpio_set_level(PIN_DRV_EN, out->drv_en);
    gpio_set_level(PIN_FAULT_CLR, out->fault_clr);
    gpio_set_level(PIN_LED_STATUS, out->led_status);
    gpio_set_level(PIN_LED_FAULT, out->led_fault);
}

void hal_position(float z_mm)
{
}
