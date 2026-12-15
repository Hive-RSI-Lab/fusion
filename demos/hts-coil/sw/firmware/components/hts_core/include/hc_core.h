/* The coil controller: states, limits, quench detection and the test
 * sequences. Pure C, no IDF calls, so it runs the same in the host tests. */
#ifndef HC_CORE_H
#define HC_CORE_H

#include <stdbool.h>
#include <stdint.h>
#include "hc_config.h"

typedef enum { HC_SAFE, HC_ARMED, HC_RAMP, HC_HOLD, HC_TRIP } hc_state_t;

typedef enum {
    HC_F_NONE, HC_F_REBOOT, HC_F_OPERATOR, HC_F_HOST_LOST,
    HC_F_HW_COIL, HC_F_HW_OC, HC_F_HW_OT, HC_F_LOOP_OPEN, HC_F_HW_LATCH,
    HC_F_OC, HC_F_OT, HC_F_QUENCH_BRIDGE, HC_F_QUENCH_COMP,
    HC_F_TRACK, HC_F_IMBALANCE, HC_F_VBAT, HC_F_VREF, HC_F_COIL_WARM,
    HC_F_RTD, HC_F_SWITCH, HC_F_ADC,
    HC_F_COUNT
} hc_fault_t;

typedef enum { HC_T_NONE, HC_T_STAIR, HC_T_STEP, HC_T_HEATER, HC_T_CAL } hc_test_t;

/* What the board reads, once a millisecond. Voltages are at the coil taps
 * (the in-amp gain is taken out), currents in amps. */
typedef struct {
    /* v_full, v_half, i1 and i2 are NaN when the precision ADC has no fresh
     * reading: energised, that trips (fault adc). */
    float v_full;           /* coil +, coil - (precision ADC) */
    float v_half;           /* centre tap, coil - (precision ADC) */
    float v_fast;           /* coil +, coil - (ESP ADC, coarse) */
    float i1, i2;           /* channel currents from the shunts */
    float hall_t;           /* field at the Hall sensor */
    float t_coil_k;         /* PT100; NaN if the reader reports a fault */
    float t_hs_c;           /* heatsink NTC */
    float vbat;
    float vref;
    bool tripped;           /* TRIP_SENSE: the hardware latch is tripped */
    bool sw_on;             /* SW_SENSE: the series switch gate is on */
    bool loop_ok;           /* key and lid loop closed */
    bool cmp_coil, cmp_oc, cmp_ot;  /* comparator flags, held from their edge until
                                     * the latch is reset: the trip cause */
} hc_inputs_t;

typedef struct {
    float i_set;            /* total current setpoint, amps; 0 unless armed */
    bool trip_req;          /* firmware trip into the latch */
    bool wdog_kick;         /* toggles every 10 ms while the loop runs */
    bool heater_on;
    float fan;              /* 0..1 */
} hc_outputs_t;

typedef struct {
    int n;                  /* staircase point number, or -1 for a cal result */
    float i, v, vb;
    float l_h, k;           /* cal only */
} hc_point_t;

#define HC_HIST 16
/* The record's coil voltages are means over its 100 ms: a point sample of
 * the filtered voltage aliases the ripple each DAC step leaves on L dI/dt. */
#define HC_BOX 100

typedef struct {
    hc_config_t cfg;
    hc_state_t state;
    hc_fault_t fault;
    hc_test_t test;
    const char *test_end;   /* why the last test ended, for the record */
    uint32_t now, last_host;
    uint32_t trip_at;       /* when the last trip happened */
    hc_inputs_t in;
    hc_outputs_t out;

    /* setpoint profile */
    float target, i_cmd, rate, rate_lim;

    /* measurement */
    float i_meas, i_lp, il_lp, vf_lp, vh_lp;
    float il_hist[HC_HIST], vf_hist[HC_HIST], vh_hist[HC_HIST];
    unsigned hidx;
    float vf_box[HC_BOX], vh_box[HC_BOX];
    unsigned bidx;
    bool primed;
    bool adc_ok;            /* this tick's precision readings are all finite */
    float didt;             /* inductive-branch dI/dt, A/s */
    float vb, vc;           /* bridge and compensated voltages */
    uint32_t vb_ms, vc_ms, track_ms, imb_ms;

    /* tests */
    float st_step, st_max, st_level;
    uint32_t st_hold, st_t0;
    bool st_holding;
    int st_n, st_cnt;
    double st_sv, st_si, st_sb;
    uint32_t burst_until, heater_until;
    int cal_phase;
    double cal_dd, cal_vd, cal_fh, cal_hh;
    int cal_cnt;
    hc_point_t pt;
    bool pt_new;

    bool kick;
    uint32_t kick_next;
} hc_t;

typedef enum {
    HC_CMD_PING, HC_CMD_ARM, HC_CMD_DISARM, HC_CMD_SET, HC_CMD_RAMP,
    HC_CMD_STOP, HC_CMD_STAIRCASE, HC_CMD_STEP, HC_CMD_HEATER, HC_CMD_TRIP,
    HC_CMD_RESET, HC_CMD_CAL, HC_CMD_STATUS,
    HC_CMD_COUNT
} hc_cmd_type_t;

enum {
    HC_K_A = 1, HC_K_APS = 2, HC_K_STEP = 4, HC_K_MS = 8,
    HC_K_K = 16, HC_K_LUH = 32, HC_K_TAUMS = 64,
};

typedef struct {
    hc_cmd_type_t type;
    unsigned has;           /* HC_K_* bits */
    float a, aps, step, ms, k, l_uh, tau_ms;
} hc_cmd_t;

/* abnormal: the last reset was not a normal start; the controller starts in
 * TRIP until the operator resets it. */
void hc_init(hc_t *c, const hc_config_t *cfg, bool abnormal, uint32_t now);

/* One millisecond tick. */
void hc_step(hc_t *c, uint32_t now, const hc_inputs_t *in, hc_outputs_t *out);

/* Run a parsed command. Returns NULL if accepted, or why not. */
const char *hc_command(hc_t *c, const hc_cmd_t *cmd, uint32_t now);

/* True while 1 kHz burst lines should be sent. */
bool hc_bursting(const hc_t *c);

const char *hc_state_name(hc_state_t s);
const char *hc_fault_name(hc_fault_t f);
const char *hc_test_name(hc_test_t t);

#endif
