/* Board scalings: pin or ADC volts to the SI values in hc_inputs_t, and the
 * setpoint and fan back out. The numbers are the coil-driver board's
 * (pcb/coil-driver/architecture/blocks.md); change them there first. Pure
 * functions, so the host tests check them. */
#ifndef HC_CONV_H
#define HC_CONV_H

#include <stdint.h>

/* ADS1220: external 2.5 V reference on REFP0/REFN0 */
#define HC_ADS_VREF         2.5f
#define HC_INA_GAIN         100.0f      /* INA333, Rg 1.01k */
#define HC_INA_REF_V        2.5f        /* the in-amp's REF pin */
#define HC_FAST_DIV         0.6f        /* COIL_FAST: 10k/15k to GPIO1 */
#define HC_SHUNT_OHM        0.0015f     /* 50 A / 75 mV */
#define HC_HALL_DIV         0.75f       /* 10k/30k to ADS AIN3 and GPIO5 */
#define HC_HALL_V0          1.65f       /* DRV5055 at 0 mT on 3.3 V */
#define HC_HALL_V_PER_T     30.0f       /* 30 mV/mT (the A2 grade) */
#define HC_NTC_BIAS_OHM     3300.0f     /* from REF, NTC low side */
#define HC_NTC_R25_OHM      10000.0f
#define HC_NTC_BETA         3984.0f     /* Vishay NTCALUG01A103GA, B25/85 */
#define HC_VBAT_DIV         0.75f       /* 100k/300k */
#define HC_RTD_RREF_OHM     400.0f      /* MAX31865 reference resistor */
#define HC_DAC_VDD          3.3f        /* MCP4725 on +3V3_A */
/* The DAC drives both 44.2k dividers (22.1k together) through the clamp's 1k
 * series resistor, so the divider tops see 3.3 x 22.1/23.1 = 3.157 V at full
 * code (blocks.md, Setpoint DAC). */
#define HC_DAC_TOP_V        (HC_DAC_VDD * 22.1f / 23.1f)
#define HC_DAC_DIV          (1.0f / 44.2f)  /* 43.2k over 1k, to the regulator */
#define HC_FAN_MIN_ON       0.05f       /* GPIO high this long each period keeps
                                         * the fan's low-side switch charged */

/* 24-bit two's complement, MSB first. */
int32_t hc_ads_code(const uint8_t b[3]);

/* Differential volts at the ADS1220 inputs for a gain. */
float hc_ads_volts(int32_t code, float gain);

/* Coil voltage from an in-amp output measured against REF (ADS #1). */
float hc_coil_v(float ina_minus_ref);

/* Coil voltage from COIL_FAST at the pin, with REF as measured. */
float hc_coil_fast_v(float pin_v, float ref_v);

float hc_shunt_a(float shunt_v);

/* Field at the Hall sensor (tesla) from the divided node. */
float hc_hall_t(float node_v);

/* Heatsink NTC (C) from its node and the REF that biases it; NaN if the node
 * is at a rail (open or shorted). */
float hc_ntc_c(float node_v, float ref_v);

float hc_vbat_v(float pin_v);

/* MAX31865 RTD register (MSB:LSB, fault bit included) to ohms. */
float hc_rtd_ohm(uint16_t reg);

/* PT100 ohms to kelvin (IEC 60751), NaN outside 10-200 ohm. */
float hc_pt100_k(float ohm);

/* MCP4725 code for a total current setpoint split over two channels. */
uint16_t hc_dac_code(float i_total_a);

/* Amps per channel at full DAC scale. */
float hc_dac_full_a(void);

/* FAN_PWM high time (0..1) for a fan speed: the pin pulls the fan's PWM line
 * low, so the duty is inverted; 0 is off. */
float hc_fan_pin_duty(float fan);

#endif
