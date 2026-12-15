/* Every limit the controller enforces. Compile-time only: no command can change
 * a safety limit. Each value and its reason is listed in sw/SAFETY-LOGIC.md;
 * change both together. */
#ifndef FC_CONFIG_H
#define FC_CONFIG_H

#include <stdint.h>
#include "fc_gauge.h"

/* Absolute ceiling of the supply: no config may exceed it. */
#define FC_KV_HARD_MAX 50.0f
#define FC_MA_HARD_MAX 20.0f

typedef struct {
    /* high voltage */
    float kv_max;           /* highest target a command may ask for */
    float ma_max;           /* highest current limit a command may ask for */
    float ma_default;
    float ramp_up_kv_s;
    float ramp_down_kv_s;
    float hw_ovp_kv;        /* the hardware OVP latch on HV_MON (R_OVP) */
    float ovp_margin_kv;    /* firmware faults this far below it, so the
                               controlled drop comes before the hardware cut */
    float ma_trip;          /* I_MON above this (sustained) is a fault */
    float kv_track_margin;  /* HV_MON above setpoint + this is a fault */
    float stuck_kv;         /* HV present while disabled */
    uint32_t stuck_ms;

    /* arcs */
    float arc_dma;          /* current step inside the arc window */
    float arc_drop_frac;    /* voltage collapse inside the arc window */
    float arc_min_kv;       /* no collapse detection below this */
    uint32_t arc_backoff_ms;
    float arc_stepdown_kv;  /* retry ceiling = setpoint at the arc - this */
    uint32_t arc_retry_max; /* arcs allowed in arc_window_ms before FAULT */
    uint32_t arc_window_ms;
    uint32_t inverter_fault_ms; /* FAULT line held this long = inverter fault */

    /* vacuum and gas, mTorr */
    float p_rough_ready;    /* P1 below this to leave PUMPDOWN */
    float p_ready;          /* P2 below this to be READY */
    uint32_t ready_hold_ms;
    float p_sp_default;
    float p_sp_min;
    float p_sp_max;
    float p_run_max;        /* P2 above this with HV = pressure runaway */
    float p1_run_max;       /* independent check on P1 */
    uint32_t gas_timeout_ms;    /* to reach the setpoint band before HV */
    uint32_t gas_starve_ms;     /* valve wide open this long */
    float valve_kp;         /* duty per mTorr */
    float valve_ki;         /* duty per mTorr per second */
    float valve_max;        /* duty, 0..1 */

    /* radiation monitor */
    float gm_trip_cps;      /* 2 s average */
    uint32_t gm_dead_ms;    /* no GM pulse for this long = monitor dead */

    /* supervision */
    uint32_t warn_ms;       /* sounder before HV may be enabled */
    uint32_t host_timeout_ms;
    uint32_t arm_timeout_ms;
    uint32_t max_run_ms;
    uint32_t loop_max_gap_ms;

    fc_gauge_cal_t p1;      /* rough gauge */
    fc_gauge_cal_t p2;      /* operating-range gauge */
} fc_config_t;

static inline fc_config_t fc_config_default(void)
{
    fc_config_t c = {
        .kv_max = 40.0f,
        .ma_max = 20.0f,
        .ma_default = 10.0f,
        .ramp_up_kv_s = 1.0f,
        .ramp_down_kv_s = 5.0f,
        /* 44 kV for first light; 48 kV at most, after the lead wrap and a
         * new survey (safety.md). Change it together with R_OVP. */
        .hw_ovp_kv = 44.0f,
        .ovp_margin_kv = 1.0f,
        .ma_trip = 25.0f,
        .kv_track_margin = 8.0f,
        .stuck_kv = 5.0f,
        .stuck_ms = 10000,

        .arc_dma = 8.0f,
        .arc_drop_frac = 0.30f,
        .arc_min_kv = 8.0f,
        .arc_backoff_ms = 2000,
        .arc_stepdown_kv = 2.0f,
        .arc_retry_max = 3,
        .arc_window_ms = 300000,
        .inverter_fault_ms = 1000,

        .p_rough_ready = 100.0f,
        .p_ready = 2.0f,
        .ready_hold_ms = 5000,
        .p_sp_default = 10.0f,
        .p_sp_min = 3.0f,
        .p_sp_max = 25.0f,
        .p_run_max = 40.0f,
        .p1_run_max = 100.0f,
        .gas_timeout_ms = 60000,
        .gas_starve_ms = 20000,
        .valve_kp = 0.02f,
        .valve_ki = 0.01f,
        .valve_max = 0.60f,

        .gm_trip_cps = 50.0f,
        .gm_dead_ms = 60000,

        .warn_ms = 10000,
        .host_timeout_ms = 3000,
        .arm_timeout_ms = 10000,
        .max_run_ms = 600000,
        .loop_max_gap_ms = 100,

        /* P1: Pirani, PSG500 / TTR91 class, 1.286 V per decade:
         * p[mTorr] = 10^((U - 2.448) / 1.286). Under v_lo = sensor error. */
        .p1 = { .type = FC_GAUGE_LOG, .zero_v = 2.448f, .scale = 1.286f,
                .v_lo = 1.5f, .v_hi = 10.15f },
        /* P2: capacitance manometer, 0.1 Torr full scale, 0-10 V linear.
         * Check both against the manual of the gauge actually bought. */
        .p2 = { .type = FC_GAUGE_LINEAR, .zero_v = 0.0f, .scale = 10.0f,
                .v_lo = -0.1f, .v_hi = 10.15f },
    };
    return c;
}

/* HV_MON above this is a fault. */
static inline float fc_kv_trip(const fc_config_t *c)
{
    return c->hw_ovp_kv - c->ovp_margin_kv;
}

#endif
