/* Every limit and calibration the controller uses, in SI units. The defaults
 * come from DESIGN.md: a 50-turn, 4 mm REBCO pancake at 77 K. */
#ifndef HC_CONFIG_H
#define HC_CONFIG_H

#include <stdint.h>

typedef struct {
    /* coil model, set by `cal` */
    float l_h;              /* inductance */
    float k_bridge;         /* V_full - k * V_half cancels the inductive part */
    float tau_s;            /* NI charging delay; 0 for an insulated coil */

    /* current */
    float i_max_a;          /* largest total setpoint accepted */
    float i_ch_trip_a;      /* firmware trip per channel, under the hardware 48 A */
    float ramp_aps;         /* default ramp rate */
    float ramp_max_aps;     /* fastest ramp: L * rate stays under the 10 mV window */
    float accel_aps2;       /* rate changes this fast, so dI/dt has no corners */
    float track_a;          /* measured current this far off the setpoint ... */
    uint32_t track_ms;      /* ... this long trips */
    float imbalance_a;      /* |I1 - I2| this large for track_ms trips */

    /* quench detection */
    float vq_trip_v;        /* bridge or compensated voltage above this ... */
    uint32_t vq_hold_ms;    /* ... this long trips */

    /* tests */
    float v_crit_v;         /* Ic criterion over the whole coil, 1 uV/cm */
    float stair_stop;       /* the staircase stops at this many times v_crit */
    uint32_t stair_hold_ms;
    uint32_t heater_max_ms;
    float heater_max_a;     /* the heater test runs only at or below this current */
    uint32_t burst_max_ms;  /* longest 1 kHz log */
    float step_max_a;       /* largest change in one step test */

    /* plant limits */
    uint32_t host_timeout_ms;
    float t_hs_trip_c;      /* heatsink, under the hardware 80 C */
    float t_hs_arm_c;
    float t_coil_max_k;     /* coil out of the liquid */
    float vbat_trip_v;
    float vbat_arm_v;
    float vref_lo_v, vref_hi_v;
    float hall_t_per_a;     /* field at the Hall sensor per amp, for the record */
} hc_config_t;

hc_config_t hc_config_default(void);

#endif
