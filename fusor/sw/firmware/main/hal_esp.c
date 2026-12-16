#include <math.h>
#include <stdatomic.h>

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "driver/pulse_cnt.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_attr.h"
#include "esp_check.h"

#include "hal.h"
#include "hal_pins.h"

#define PWM_BITS    LEDC_TIMER_12_BIT
#define PWM_FULL    4095
#define PCNT_WRAP   30000
#define HV_MON_CAL  (HV_MON_CAL_PERMILLE / 1000.0f)
#define ADC_TOP     4090        /* raw codes at or above this are off scale */
#define GAUGE_OPEN_V 10.9f
#define GAUGE_ALPHA 0.05f       /* 20 ms smoothing on the gauges */

static adc_oneshot_unit_handle_t adc;
static adc_cali_handle_t cali;
static pcnt_unit_handle_t pcnt_n, pcnt_gm;
static int last_n, last_gm;
static atomic_bool fault_latch;
static float gauge_f[2] = { NAN, NAN };
static bool kick;

static const gpio_num_t outputs[] = {
    PIN_HV_ENABLE, PIN_WDOG_KICK, PIN_HV_SETPOINT, PIN_I_LIMIT,
    PIN_D2_VALVE, PIN_PUMP_ON, PIN_HV_WARN, PIN_K1_PERMIT,
};

static void IRAM_ATTR on_fault_edge(void *arg)
{
    atomic_store(&fault_latch, true);
}

static void outputs_off(void)
{
    for (size_t i = 0; i < sizeof(outputs) / sizeof(outputs[0]); i++) {
        gpio_set_level(outputs[i], 0);
        gpio_config_t c = {
            .pin_bit_mask = 1ULL << outputs[i],
            .mode = GPIO_MODE_OUTPUT,
            .pull_down_en = GPIO_PULLDOWN_ENABLE,
        };
        ESP_ERROR_CHECK(gpio_config(&c));
        gpio_set_level(outputs[i], 0);
    }
}

static void pwm_init(int channel, int pin)
{
    ledc_channel_config_t c = {
        .gpio_num = pin,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = channel,
        .timer_sel = LEDC_TIMER_0,
        .duty = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&c));
}

static void pwm_set(int channel, float frac)
{
    if (!(frac > 0.0f))         /* NaN is off */
        frac = 0.0f;
    if (frac > 1.0f)
        frac = 1.0f;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, channel, (uint32_t)lroundf(frac * PWM_FULL));
    ledc_update_duty(LEDC_LOW_SPEED_MODE, channel);
}

static pcnt_unit_handle_t counter_init(int pin)
{
    pcnt_unit_config_t uc = { .low_limit = -1, .high_limit = PCNT_WRAP };
    pcnt_unit_handle_t u;
    ESP_ERROR_CHECK(pcnt_new_unit(&uc, &u));
    pcnt_glitch_filter_config_t f = { .max_glitch_ns = 500 };
    ESP_ERROR_CHECK(pcnt_unit_set_glitch_filter(u, &f));
    pcnt_chan_config_t cc = { .edge_gpio_num = pin, .level_gpio_num = -1 };
    pcnt_channel_handle_t ch;
    ESP_ERROR_CHECK(pcnt_new_channel(u, &cc, &ch));
    ESP_ERROR_CHECK(pcnt_channel_set_edge_action(ch,
        PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_HOLD));
    gpio_set_pull_mode(pin, GPIO_PULLDOWN_ONLY);
    ESP_ERROR_CHECK(pcnt_unit_enable(u));
    ESP_ERROR_CHECK(pcnt_unit_clear_count(u));
    ESP_ERROR_CHECK(pcnt_unit_start(u));
    return u;
}

static uint32_t counter_take(pcnt_unit_handle_t u, int *last)
{
    int now = *last;
    pcnt_unit_get_count(u, &now);
    int d = now - *last;
    if (d < 0)                  /* the unit restarts at 0 on reaching the limit */
        d += PCNT_WRAP;
    *last = now;
    return (uint32_t)d;
}

void hal_init(const fc_config_t *cfg)
{
    outputs_off();

    ledc_timer_config_t t = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = PWM_BITS,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = 1000,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ESP_ERROR_CHECK(ledc_timer_config(&t));
    pwm_init(LEDC_CHANNEL_0, PIN_HV_SETPOINT);
    pwm_init(LEDC_CHANNEL_1, PIN_I_LIMIT);
    pwm_init(LEDC_CHANNEL_2, PIN_D2_VALVE);

    gpio_config_t sense = {
        .pin_bit_mask = 1ULL << PIN_INTERLOCK_SENSE,
        .mode = GPIO_MODE_INPUT,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&sense));
    gpio_config_t enrb = {
        .pin_bit_mask = 1ULL << PIN_EN_READBACK,
        .mode = GPIO_MODE_INPUT,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,   /* unplugged reads low */
    };
    ESP_ERROR_CHECK(gpio_config(&enrb));
    gpio_config_t fault = {
        .pin_bit_mask = 1ULL << PIN_FAULT,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .intr_type = GPIO_INTR_NEGEDGE,
    };
    ESP_ERROR_CHECK(gpio_config(&fault));
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(PIN_FAULT, on_fault_edge, NULL));

    adc_oneshot_unit_init_cfg_t u = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&u, &adc));
    adc_oneshot_chan_cfg_t ch = { .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12 };
    const int chans[] = { ADC_CH_HV_MON, ADC_CH_I_MON, ADC_CH_VAC_P1, ADC_CH_VAC_P2 };
    for (size_t i = 0; i < sizeof(chans) / sizeof(chans[0]); i++)
        ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, chans[i], &ch));
    adc_cali_curve_fitting_config_t cc = {
        .unit_id = ADC_UNIT_1,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_12,
    };
    /* no calibration, no trustworthy voltages: stop here with HV off */
    ESP_ERROR_CHECK(adc_cali_create_scheme_curve_fitting(&cc, &cali));

    pcnt_n = counter_init(PIN_NEUTRON_PULSE);
    pcnt_gm = counter_init(PIN_GM_PULSE);
}

/* Volts at the pin; NaN if the conversion failed (the core treats that as a
 * bad sensor). *top is set when the input is off scale. */
static float pin_volts(int chan, bool *top)
{
    int raw, mv;
    *top = false;
    if (adc_oneshot_read(adc, chan, &raw) != ESP_OK ||
        adc_cali_raw_to_voltage(cali, raw, &mv) != ESP_OK)
        return NAN;
    *top = raw >= ADC_TOP;
    return (float)mv / 1000.0f;
}

static float gauge_volts(int chan, float *filt)
{
    bool top;
    float v = pin_volts(chan, &top) / GAUGE_DIVIDER;
    if (top)
        v = GAUGE_OPEN_V;
    if (!isfinite(v) || !isfinite(*filt))
        *filt = v;
    else
        *filt += GAUGE_ALPHA * (v - *filt);
    return *filt;
}

void hal_read(fc_inputs_t *in)
{
    bool top;

    float v = pin_volts(ADC_CH_HV_MON, &top);
    in->kv = v * HV_MON_KV_PER_V * HV_MON_CAL;
    v = pin_volts(ADC_CH_I_MON, &top);
    in->ma = v * I_MON_MA_PER_V;
    in->p1_v = gauge_volts(ADC_CH_VAC_P1, &gauge_f[0]);
    in->p2_v = gauge_volts(ADC_CH_VAC_P2, &gauge_f[1]);

    in->interlock_closed = gpio_get_level(PIN_INTERLOCK_SENSE) != 0;
    in->en_readback = gpio_get_level(PIN_EN_READBACK) != 0;
    in->fault_in = atomic_exchange(&fault_latch, false) || gpio_get_level(PIN_FAULT) == 0;

    in->n_pulses = counter_take(pcnt_n, &last_n);
    in->gm_pulses = counter_take(pcnt_gm, &last_gm);
}

void hal_write(const fc_outputs_t *out)
{
    /* setpoints before enable on the way up, enable first on the way down;
     * K1_PERMIT after enable on the way down, before it on the way up (the
     * core raises it only with HV_ENABLE low) */
    if (!out->hv_enable)
        gpio_set_level(PIN_HV_ENABLE, 0);
    gpio_set_level(PIN_K1_PERMIT, out->k1_permit);
    pwm_set(LEDC_CHANNEL_0, out->set_kv / HV_MON_CAL / FC_KV_HARD_MAX);
    pwm_set(LEDC_CHANNEL_1, out->lim_ma / FC_MA_HARD_MAX);
    pwm_set(LEDC_CHANNEL_2, out->valve);
    gpio_set_level(PIN_PUMP_ON, out->pump_on);
    gpio_set_level(PIN_HV_WARN, out->hv_warn);
    if (out->hv_enable)
        gpio_set_level(PIN_HV_ENABLE, 1);

    /* One edge per control tick: the external monostable needs them. This is
     * a plain GPIO write from control_task, which also runs every safety check
     * (hal_write is called only from there). Never move it to a PWM, timer or
     * RMT output: those keep toggling when the CPU hangs and would keep HV on. */
    kick = !kick;
    gpio_set_level(PIN_WDOG_KICK, kick);
}
