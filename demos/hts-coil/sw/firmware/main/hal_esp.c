/* hal.h on the coil-driver board.
 *
 * The control task (core 1, 1 kHz) reads the ESP ADC, the digital lines and
 * the latest precision samples, and writes the outputs and the setpoint DAC.
 * A reader task (core 0) owns the SPI bus: it runs both ADS1220 in
 * single-shot turbo mode (2000 SPS) slot by slot and polls the MAX31865.
 * Anything that stops reading goes stale and reads NaN, which the core trips
 * on (fault adc, rtd, ot, vbat or vref).
 *
 * Scalings are in hc_conv.c, pins in hal_pins.h, polarities in the board's
 * architecture/blocks.md. */
#include <math.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "driver/spi_master.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_attr.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "hal.h"
#include "hal_pins.h"
#include "hc_conv.h"

static const char *TAG = "hal";

/* ---- ADS1220 ---------------------------------------------------------- */

#define ADS_RESET       0x06
#define ADS_START       0x08
#define ADS_RDATA       0x10
#define ADS_RREG_ALL    0x23    /* registers 0-3 */
#define ADS_WREG_ALL    0x43
#define ADS_WREG_0      0x40

/* reg0: MUX[7:4] GAIN[3:1] PGA_BYPASS[0] */
#define ADS1_FULL       0x12    /* AIN0-AIN2: full in-amp minus REF, gain 2 */
#define ADS1_HALF       0x32    /* AIN1-AIN2: half in-amp minus REF, gain 2 */
#define ADS1_HALL       0xB1    /* AIN3-AVSS, gain 1, PGA bypassed */
#define ADS2_S1         0x05    /* AIN0-AIN1: shunt 1, gain 4, PGA bypassed */
#define ADS2_S2         0x55    /* AIN2-AIN3: shunt 2, gain 4, PGA bypassed */
#define ADS_GAIN_COIL   2.0f
#define ADS_GAIN_HALL   1.0f
#define ADS_GAIN_SHUNT  4.0f
#define ADS_REG1        0xD0    /* 2000 SPS turbo, single shot */
#define ADS_REG2        0x40    /* external reference on REFP0/REFN0 */
#define ADS_REG3        0x00    /* DRDY on its own pin */

#define HALL_EVERY      20      /* ADS #1 slots per Hall reading */
#define RTD_EVERY       8       /* slots between DRDY_RTD polls */
#define CHECK_EVERY     500     /* slots between register read-backs */

#define STALE_US        20000   /* precision samples older than this read NaN */
#define RTD_STALE_US    500000

#define BIT_ADS1        1u
#define BIT_ADS2        2u

/* ---- MAX31865 --------------------------------------------------------- */

#define MAX_CFG_WRITE   0x80
#define MAX_CFG         0xC2    /* bias, auto, fault clear, 4-wire, 60 Hz */
#define MAX_RTD         0x01
#define MAX_FAULT       0x07

/* ---- MCP4725 ---------------------------------------------------------- */

#define DAC_ADDR        0x60
#define DAC_REFRESH_US  100000
#define DAC_FAIL_TRIP   5       /* failed writes in a row before TRIP_REQ */

/* ---- comparators ------------------------------------------------------ */

#define CMP_COIL        1u
#define CMP_OC          2u
#define CMP_OT          4u

typedef struct {
    float v;
    int64_t t;
} sample_t;

static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
static sample_t s_full, s_half, s_hall, s_i1, s_i2, s_rtd;
static uint32_t hall_seq;

static spi_device_handle_t ads1, ads2, rtd;
static TaskHandle_t reader;
static volatile uint32_t cmp_edges;

static adc_oneshot_unit_handle_t adc;
static adc_cali_handle_t cali;

static i2c_master_dev_handle_t dac;
static uint16_t dac_code = 0xFFFF;
static int64_t dac_t;
static int dac_fails;

static uint32_t fan_duty = 0xFFFF;

/* ---- interrupts ------------------------------------------------------- */

static void IRAM_ATTR drdy_isr(void *arg)
{
    BaseType_t woken = pdFALSE;
    if (reader)
        xTaskNotifyFromISR(reader, (uint32_t)(uintptr_t)arg, eSetBits, &woken);
    if (woken)
        portYIELD_FROM_ISR();
}

static void IRAM_ATTR cmp_isr(void *arg)
{
    __atomic_fetch_or(&cmp_edges, (uint32_t)(uintptr_t)arg, __ATOMIC_RELAXED);
}

/* ---- SPI -------------------------------------------------------------- */

static esp_err_t xfer(spi_device_handle_t d, const uint8_t *tx, uint8_t *rx, size_t n)
{
    spi_transaction_t t = { .length = n * 8, .tx_buffer = tx, .rx_buffer = rx };
    return spi_device_polling_transmit(d, &t);
}

static void ads_cmd(spi_device_handle_t d, uint8_t c)
{
    xfer(d, &c, NULL, 1);
}

static void ads_reg0(spi_device_handle_t d, uint8_t r0)
{
    const uint8_t tx[2] = { ADS_WREG_0, r0 };
    xfer(d, tx, NULL, 2);
}

static void ads_configure(spi_device_handle_t d, uint8_t r0)
{
    const uint8_t tx[5] = { ADS_WREG_ALL, r0, ADS_REG1, ADS_REG2, ADS_REG3 };
    xfer(d, tx, NULL, 5);
}

/* True if the registers read back as written (a brown-out or glitch resets
 * them to defaults: internal reference, 20 SPS). */
static bool ads_check(spi_device_handle_t d, uint8_t r0)
{
    const uint8_t tx[5] = { ADS_RREG_ALL, 0, 0, 0, 0 };
    uint8_t rx[5] = { 0 };
    if (xfer(d, tx, rx, 5) != ESP_OK)
        return false;
    return rx[1] == r0 && rx[2] == ADS_REG1 && rx[3] == ADS_REG2 && rx[4] == ADS_REG3;
}

static int32_t ads_read(spi_device_handle_t d)
{
    const uint8_t tx[4] = { ADS_RDATA, 0, 0, 0 };
    uint8_t rx[4] = { 0 };
    xfer(d, tx, rx, 4);
    return hc_ads_code(&rx[1]);
}

static void put(sample_t *s, float v, int64_t t)
{
    portENTER_CRITICAL(&mux);
    s->v = v;
    s->t = t;
    portEXIT_CRITICAL(&mux);
}

static void rtd_poll(void)
{
    const uint8_t tx[3] = { MAX_RTD, 0, 0 };
    uint8_t rx[3] = { 0 };
    if (xfer(rtd, tx, rx, 3) != ESP_OK)
        return;
    uint16_t reg = (uint16_t)(rx[1] << 8 | rx[2]);
    float k;
    if (reg & 1) {
        const uint8_t ftx[2] = { MAX_FAULT, 0 };
        uint8_t frx[2] = { 0 };
        xfer(rtd, ftx, frx, 2);
        const uint8_t clr[2] = { MAX_CFG_WRITE, MAX_CFG };
        xfer(rtd, clr, NULL, 2);
        ESP_LOGW(TAG, "rtd fault 0x%02x", frx[1]);
        k = NAN;
    } else {
        k = hc_pt100_k(hc_rtd_ohm(reg));
    }
    put(&s_rtd, k, esp_timer_get_time());
}

/* Wait up to about 3 ms for the DRDY bits in want. A missed edge is caught
 * by the pin level. */
static uint32_t wait_drdy(uint32_t want)
{
    uint32_t got = 0, bits;
    for (int i = 0; i < 3 && (got & want) != want; i++)
        if (xTaskNotifyWait(0, UINT32_MAX, &bits, 1) == pdTRUE)
            got |= bits;
    if (!(got & BIT_ADS1) && !gpio_get_level(PIN_DRDY_ADC1))
        got |= BIT_ADS1;
    if (!(got & BIT_ADS2) && !gpio_get_level(PIN_DRDY_ADC2))
        got |= BIT_ADS2;
    return got & want;
}

static void reader_task(void *arg)
{
    uint32_t bad = 0;

    for (uint32_t slot = 0;; slot++) {
        bool hall = slot % HALL_EVERY == HALL_EVERY - 1;
        uint8_t r1 = hall ? ADS1_HALL : (slot & 1) ? ADS1_HALF : ADS1_FULL;
        uint8_t r2 = (slot & 1) ? ADS2_S2 : ADS2_S1;

        ads_reg0(ads1, r1);
        ads_reg0(ads2, r2);
        ulTaskNotifyValueClear(NULL, UINT32_MAX);
        ads_cmd(ads1, ADS_START);
        ads_cmd(ads2, ADS_START);
        uint32_t got = wait_drdy(BIT_ADS1 | BIT_ADS2);
        int64_t t = esp_timer_get_time();

        if (got & BIT_ADS1) {
            int32_t code = ads_read(ads1);
            if (r1 == ADS1_HALL) {
                put(&s_hall, hc_ads_volts(code, ADS_GAIN_HALL), t);
                __atomic_fetch_add(&hall_seq, 1, __ATOMIC_RELAXED);
            } else {
                put(r1 == ADS1_FULL ? &s_full : &s_half,
                    hc_coil_v(hc_ads_volts(code, ADS_GAIN_COIL)), t);
            }
        }
        if (got & BIT_ADS2) {
            int32_t code = ads_read(ads2);
            put(r2 == ADS2_S1 ? &s_i1 : &s_i2, hc_shunt_a(hc_ads_volts(code, ADS_GAIN_SHUNT)), t);
        }

        if (slot % RTD_EVERY == 0 && !gpio_get_level(PIN_DRDY_RTD))
            rtd_poll();

        if (slot % CHECK_EVERY == CHECK_EVERY - 1) {
            bool ok1 = ads_check(ads1, r1), ok2 = ads_check(ads2, r2);
            if (!ok1)
                ads_configure(ads1, r1);
            if (!ok2)
                ads_configure(ads2, r2);
            if ((!ok1 || !ok2) && bad++ % 100 == 0)
                ESP_LOGW(TAG, "ADS1220 registers lost (#1 %s, #2 %s): rewritten",
                         ok1 ? "ok" : "lost", ok2 ? "ok" : "lost");
        }
    }
}

static void spi_init(void)
{
    spi_bus_config_t bus = {
        .mosi_io_num = PIN_MOSI, .miso_io_num = PIN_MISO, .sclk_io_num = PIN_SCLK,
        .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = 16,
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_DISABLED));

    /* all three are SPI mode 1 (CPHA 1); 2 MHz keeps edges gentle on a
     * shared bus near the analog front end */
    spi_device_interface_config_t dev = { .mode = 1, .clock_speed_hz = 2000000, .queue_size = 1 };
    dev.spics_io_num = PIN_CS_ADC1;
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &ads1));
    dev.spics_io_num = PIN_CS_ADC2;
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &ads2));
    dev.spics_io_num = PIN_CS_RTD;
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &rtd));

    ads_cmd(ads1, ADS_RESET);
    ads_cmd(ads2, ADS_RESET);
    vTaskDelay(pdMS_TO_TICKS(2));
    ads_configure(ads1, ADS1_FULL);
    ads_configure(ads2, ADS2_S1);
    if (!ads_check(ads1, ADS1_FULL) || !ads_check(ads2, ADS2_S1))
        ESP_LOGE(TAG, "ADS1220 not answering: precision readings will be NaN");

    const uint8_t cfg[2] = { MAX_CFG_WRITE, MAX_CFG };
    xfer(rtd, cfg, NULL, 2);
}

/* ---- ESP ADC ---------------------------------------------------------- */

static void adc_init(void)
{
    adc_oneshot_unit_init_cfg_t u = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&u, &adc));
    adc_oneshot_chan_cfg_t ch = { .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12 };
    const adc_channel_t chans[] = { ADC_CH_COIL_FAST, ADC_CH_I1_MON, ADC_CH_I2_MON, ADC_CH_HALL,
                                    ADC_CH_NTC_HS, ADC_CH_VBAT, ADC_CH_VREF_MON };
    for (size_t i = 0; i < sizeof(chans) / sizeof(chans[0]); i++)
        ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, chans[i], &ch));

    adc_cali_curve_fitting_config_t c = {
        .unit_id = ADC_UNIT_1, .chan = ADC_CH_COIL_FAST,
        .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12,
    };
    if (adc_cali_create_scheme_curve_fitting(&c, &cali) != ESP_OK) {
        cali = NULL;
        ESP_LOGE(TAG, "no ADC calibration in eFuse: ESP ADC readings will be NaN");
    }
}

static float adc_v(adc_channel_t ch)
{
    int mv;
    if (!cali || adc_oneshot_get_calibrated_result(adc, cali, ch, &mv) != ESP_OK)
        return NAN;
    return mv / 1000.0f;
}

/* First-order smoothing; a NaN passes straight through and restarts it. */
static float smooth(float *f, float x, float a)
{
    if (isnan(x) || isnan(*f))
        *f = x;
    else
        *f += a * (x - *f);
    return *f;
}

/* ---- setpoint DAC ----------------------------------------------------- */

static esp_err_t dac_write(uint16_t code)
{
    const uint8_t tx[2] = { (uint8_t)((code >> 8) & 0x0F), (uint8_t)(code & 0xFF) };
    return i2c_master_transmit(dac, tx, 2, 2);
}

static void dac_init(void)
{
    i2c_master_bus_config_t b = {
        .i2c_port = -1, .sda_io_num = PIN_SDA, .scl_io_num = PIN_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = false,     /* 2.2k on the board */
    };
    i2c_master_bus_handle_t bus;
    ESP_ERROR_CHECK(i2c_new_master_bus(&b, &bus));
    i2c_device_config_t d = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = DAC_ADDR, .scl_speed_hz = 400000,
    };
    ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &d, &dac));

    if (dac_write(0) != ESP_OK) {
        dac_fails = DAC_FAIL_TRIP;
        ESP_LOGE(TAG, "setpoint DAC not answering: holding TRIP_REQ");
        return;
    }
    dac_code = 0;
    dac_t = esp_timer_get_time();

    /* the DAC powers up at its EEPROM value: keep that at zero, powered up */
    uint8_t rx[5] = { 0 };
    if (i2c_master_receive(dac, rx, 5, 5) == ESP_OK && (rx[3] & 0x6F || rx[4])) {
        const uint8_t tx[3] = { 0x60, 0x00, 0x00 };   /* DAC and EEPROM: 0 */
        if (i2c_master_transmit(dac, tx, 3, 5) == ESP_OK) {
            vTaskDelay(pdMS_TO_TICKS(60));            /* EEPROM write, 50 ms max */
            ESP_LOGW(TAG, "setpoint DAC EEPROM was not zero: rewritten");
        }
    }
}

/* ---- hal.h ------------------------------------------------------------ */

void hal_init(const hc_config_t *cfg)
{
    /* outputs first, each set before it is driven: TRIP_REQ high (trip),
     * no kick, heater off */
    gpio_set_level(PIN_TRIP_REQ, 1);
    gpio_set_level(PIN_WDOG_KICK, 0);
    gpio_set_level(PIN_HEATER_EN1, 0);
    gpio_config_t o = {
        .pin_bit_mask = 1ULL << PIN_TRIP_REQ | 1ULL << PIN_WDOG_KICK | 1ULL << PIN_HEATER_EN1,
        .mode = GPIO_MODE_OUTPUT,
    };
    ESP_ERROR_CHECK(gpio_config(&o));

    /* fan on until the core says otherwise (as the board's pull-up has it) */
    ledc_timer_config_t lt = {
        .speed_mode = LEDC_LOW_SPEED_MODE, .duty_resolution = LEDC_TIMER_10_BIT,
        .timer_num = LEDC_TIMER_0, .freq_hz = 25000, .clk_cfg = LEDC_AUTO_CLK,
    };
    ESP_ERROR_CHECK(ledc_timer_config(&lt));
    fan_duty = (uint32_t)lroundf(hc_fan_pin_duty(1.0f) * 1023.0f);
    ledc_channel_config_t lc = {
        .gpio_num = PIN_FAN_PWM, .speed_mode = LEDC_LOW_SPEED_MODE, .channel = LEDC_CHANNEL_0,
        .timer_sel = LEDC_TIMER_0, .duty = fan_duty, .hpoint = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&lc));

    /* inputs: the board has the pull-ups */
    gpio_config_t i = {
        .pin_bit_mask = 1ULL << PIN_SW_SENSE | 1ULL << PIN_TRIP_SENSE | 1ULL << PIN_LOOP_OK |
                        1ULL << PIN_DRDY_RTD,
        .mode = GPIO_MODE_INPUT,
    };
    ESP_ERROR_CHECK(gpio_config(&i));
    gpio_config_t e = {
        .pin_bit_mask = 1ULL << PIN_CMP_COIL | 1ULL << PIN_CMP_OC | 1ULL << PIN_CMP_OT |
                        1ULL << PIN_DRDY_ADC1 | 1ULL << PIN_DRDY_ADC2,
        .mode = GPIO_MODE_INPUT, .intr_type = GPIO_INTR_NEGEDGE,
    };
    ESP_ERROR_CHECK(gpio_config(&e));

    dac_init();
    adc_init();
    spi_init();

    BaseType_t ok = xTaskCreatePinnedToCore(reader_task, "reader", 4096, NULL, 6, &reader, 0);
    configASSERT(ok == pdPASS);

    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    gpio_isr_handler_add(PIN_CMP_COIL, cmp_isr, (void *)(uintptr_t)CMP_COIL);
    gpio_isr_handler_add(PIN_CMP_OC, cmp_isr, (void *)(uintptr_t)CMP_OC);
    gpio_isr_handler_add(PIN_CMP_OT, cmp_isr, (void *)(uintptr_t)CMP_OT);
    gpio_isr_handler_add(PIN_DRDY_ADC1, drdy_isr, (void *)(uintptr_t)BIT_ADS1);
    gpio_isr_handler_add(PIN_DRDY_ADC2, drdy_isr, (void *)(uintptr_t)BIT_ADS2);
}

static float fresh(const sample_t *s, int64_t now, int64_t max_us)
{
    return s->t && now - s->t <= max_us ? s->v : NAN;
}

void hal_read(hc_inputs_t *in)
{
    static uint32_t tick, sticky, last_hall_seq;
    static bool was_tripped = true;
    static float vref_f = NAN, vbat_f = NAN, ntc_f = NAN, hall_off, hall_esp;
    sample_t full, half, hall, i1, i2, rt;

    int64_t now = esp_timer_get_time();
    portENTER_CRITICAL(&mux);
    full = s_full;
    half = s_half;
    hall = s_hall;
    i1 = s_i1;
    i2 = s_i2;
    rt = s_rtd;
    portEXIT_CRITICAL(&mux);

    in->v_full = fresh(&full, now, STALE_US);
    in->v_half = fresh(&half, now, STALE_US);
    in->i1 = fresh(&i1, now, STALE_US);
    in->i2 = fresh(&i2, now, STALE_US);
    in->t_coil_k = fresh(&rt, now, RTD_STALE_US);

    /* slow analog, one channel a tick */
    switch (tick++ % 3) {
    case 0:
        smooth(&vref_f, adc_v(ADC_CH_VREF_MON), 0.1f);
        break;
    case 1:
        smooth(&vbat_f, hc_vbat_v(adc_v(ADC_CH_VBAT)), 0.1f);
        break;
    default:
        smooth(&ntc_f, hc_ntc_c(adc_v(ADC_CH_NTC_HS), isnan(vref_f) ? HC_ADS_VREF : vref_f), 0.1f);
        break;
    }
    in->vref = vref_f;
    in->vbat = vbat_f;
    in->t_hs_c = ntc_f;

    /* fast analog every tick */
    in->v_fast = hc_coil_fast_v(adc_v(ADC_CH_COIL_FAST), isnan(vref_f) ? HC_INA_REF_V : vref_f);

    /* Hall: the ESP ADC every tick, its offset trimmed toward each fresh
     * ADS1220 reading of the same node */
    float esp = adc_v(ADC_CH_HALL);
    uint32_t seq = __atomic_load_n(&hall_seq, __ATOMIC_RELAXED);
    float ads = fresh(&hall, now, 100000);
    if (seq != last_hall_seq && !isnan(ads) && !isnan(hall_esp)) {
        hall_off += 0.05f * (ads - hall_esp - hall_off);
        hall_off = fminf(fmaxf(hall_off, -0.1f), 0.1f);
    }
    last_hall_seq = seq;
    hall_esp = esp;
    in->hall_t = hc_hall_t(esp + hall_off);

    in->tripped = gpio_get_level(PIN_TRIP_SENSE);
    in->sw_on = gpio_get_level(PIN_SW_SENSE);
    in->loop_ok = gpio_get_level(PIN_LOOP_OK);

    /* comparator flags: held from the falling edge until the latch resets */
    if (was_tripped && !in->tripped)
        sticky = 0;
    sticky |= __atomic_exchange_n(&cmp_edges, 0, __ATOMIC_RELAXED);
    if (!gpio_get_level(PIN_CMP_COIL))
        sticky |= CMP_COIL;
    if (!gpio_get_level(PIN_CMP_OC))
        sticky |= CMP_OC;
    if (!gpio_get_level(PIN_CMP_OT))
        sticky |= CMP_OT;
    was_tripped = in->tripped;
    in->cmp_coil = sticky & CMP_COIL;
    in->cmp_oc = sticky & CMP_OC;
    in->cmp_ot = sticky & CMP_OT;
}

void hal_write(const hc_outputs_t *out)
{
    int64_t now = esp_timer_get_time();

    uint16_t code = hc_dac_code(out->i_set);
    if (dac && (code != dac_code || now - dac_t >= DAC_REFRESH_US)) {
        if (dac_write(code) == ESP_OK) {
            dac_code = code;
            dac_t = now;
            dac_fails = 0;
        } else if (dac_fails < DAC_FAIL_TRIP) {
            dac_fails++;
        }
    }

    /* a setpoint we cannot set is a trip: the latch removes the gate drive */
    gpio_set_level(PIN_TRIP_REQ, out->trip_req || dac_fails >= DAC_FAIL_TRIP);
    gpio_set_level(PIN_WDOG_KICK, out->wdog_kick);
    gpio_set_level(PIN_HEATER_EN1, out->heater_on);

    uint32_t duty = (uint32_t)lroundf(hc_fan_pin_duty(out->fan) * 1023.0f);
    if (duty != fan_duty) {
        fan_duty = duty;
        ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
    }
}
