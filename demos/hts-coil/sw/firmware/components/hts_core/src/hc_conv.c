#include <math.h>

#include "hc_conv.h"

int32_t hc_ads_code(const uint8_t b[3])
{
    int32_t v = ((int32_t)b[0] << 16) | ((int32_t)b[1] << 8) | b[2];
    if (v & 0x800000)
        v -= 0x1000000;
    return v;
}

float hc_ads_volts(int32_t code, float gain)
{
    return (float)code / 8388608.0f * HC_ADS_VREF / gain;
}

float hc_coil_v(float ina_minus_ref)
{
    return ina_minus_ref / HC_INA_GAIN;
}

float hc_coil_fast_v(float pin_v, float ref_v)
{
    return (pin_v / HC_FAST_DIV - ref_v) / HC_INA_GAIN;
}

float hc_shunt_a(float shunt_v)
{
    return shunt_v / HC_SHUNT_OHM;
}

float hc_hall_t(float node_v)
{
    return (node_v / HC_HALL_DIV - HC_HALL_V0) / HC_HALL_V_PER_T;
}

float hc_ntc_c(float node_v, float ref_v)
{
    if (!(node_v > 0.01f && node_v < ref_v - 0.01f))
        return NAN;
    float r = HC_NTC_BIAS_OHM * node_v / (ref_v - node_v);
    return 1.0f / (1.0f / 298.15f + logf(r / HC_NTC_R25_OHM) / HC_NTC_BETA) - 273.15f;
}

float hc_vbat_v(float pin_v)
{
    return pin_v / HC_VBAT_DIV;
}

float hc_rtd_ohm(uint16_t reg)
{
    return (float)(reg >> 1) * HC_RTD_RREF_OHM / 32768.0f;
}

float hc_pt100_k(float ohm)
{
    if (!(ohm >= 10.0f && ohm <= 200.0f))
        return NAN;
    const double a = 3.9083e-3, b = -5.775e-7, cc = -4.183e-12, r0 = 100.0;
    double t = (ohm / r0 - 1.0) / a;
    for (int i = 0; i < 8; i++) {
        double c = t < 0.0 ? cc : 0.0;
        double f = r0 * (1.0 + a * t + b * t * t + c * (t - 100.0) * t * t * t) - ohm;
        double df = r0 * (a + 2.0 * b * t + c * (4.0 * t * t * t - 300.0 * t * t));
        t -= f / df;
    }
    return (float)(t + 273.15);
}

float hc_dac_full_a(void)
{
    return HC_DAC_TOP_V * HC_DAC_DIV / HC_SHUNT_OHM;
}

uint16_t hc_dac_code(float i_total_a)
{
    float ch = i_total_a / 2.0f;
    if (!(ch > 0.0f))
        return 0;
    float code = roundf(ch / hc_dac_full_a() * 4095.0f);
    return code >= 4095.0f ? 4095 : (uint16_t)code;
}

float hc_fan_pin_duty(float fan)
{
    if (!(fan > 0.0f))
        return 0.0f;
    float d = 1.0f - fminf(fan, 1.0f);
    return d < HC_FAN_MIN_ON ? HC_FAN_MIN_ON : d;
}
