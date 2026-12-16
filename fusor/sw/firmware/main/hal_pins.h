/* ESP32-S3-WROOM-1 pins. The same map is in fusor/INTERFACES.md: change both. */
#ifndef HAL_PINS_H
#define HAL_PINS_H

/* analog, all on ADC1 (ADC2 clashes with Wi-Fi) */
#define ADC_CH_HV_MON       0   /* GPIO1 */
#define ADC_CH_I_MON        1   /* GPIO2 */
#define ADC_CH_VAC_P1       3   /* GPIO4 */
#define ADC_CH_VAC_P2       4   /* GPIO5 */

#define PIN_INTERLOCK_SENSE 6   /* high = loop closed */
#define PIN_HV_ENABLE       7
#define PIN_NEUTRON_PULSE   8
#define PIN_GM_PULSE        9
#define PIN_FAULT           10  /* open drain, low = fault */
#define PIN_WDOG_KICK       11  /* toggled in software by the control task only, see hal_write */
#define PIN_HV_WARN         12
#define PIN_EN_READBACK     13  /* input, pull-down: high = loop side on, logic side off */
#define PIN_K1_PERMIT       14  /* high = K1 may pull in (needs the loop closed too); external pull-down */
#define PIN_HV_SETPOINT     15
#define PIN_I_LIMIT         16
#define PIN_D2_VALVE        17
#define PIN_PUMP_ON         18  /* 24 V coil driver to an off-board relay; no mains here */

/* signal scaling at the pin (fusor/INTERFACES.md) */
#define HV_MON_KV_PER_V     20.0f   /* 3.0 V = 60 kV */
/* HV probe kV per indicated kV, in thousandths, from the bring-up calibration
 * (../../BUILD.md step 5). Corrects both the reading and the setpoint. */
#define HV_MON_CAL_PERMILLE 1020   /* design value: HV_MON reads 2 % low */
/* The hardware latch reads HV_MON raw (2.159 V), so it trips at 43.2 kV x this
 * factor: below 1000 it could act before the 43 kV trip, above 1025 it is past
 * 44.25 kV. */
_Static_assert(HV_MON_CAL_PERMILLE >= 1000 && HV_MON_CAL_PERMILLE <= 1025,
               "fix the divider or R_OVP, do not correct this much in firmware");
#define I_MON_MA_PER_V      10.0f   /* 3.0 V = 30 mA */
#define GAUGE_DIVIDER       0.300f  /* pin volts = gauge volts * this */

#endif
