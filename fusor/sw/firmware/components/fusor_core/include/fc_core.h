/* Fusor controller core: a pure state machine with no hardware access.
 * Call fc_step() every 1 ms with fresh inputs and apply the outputs.
 * The hardware interlock loop is primary; this code can only drop HV. */
#ifndef FC_CORE_H
#define FC_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "fc_config.h"

typedef enum {
    FC_SAFE, FC_PUMPDOWN, FC_READY, FC_HV_RAMP, FC_RUN, FC_FAULT,
} fc_state_t;

typedef enum {
    FC_F_NONE,
    FC_F_RESET,         /* booted after a watchdog, panic or brownout */
    FC_F_INTERLOCK,
    FC_F_ARC,
    FC_F_INVERTER,      /* FAULT line held */
    FC_F_OVERVOLT,
    FC_F_OVERCURRENT,
    FC_F_HV_STUCK,      /* HV present while disabled */
    FC_F_HV_MON,        /* commanded HV but the monitor reads nothing */
    FC_F_GAUGE,
    FC_F_GAUGE_DISAGREE,
    FC_F_PRESSURE,      /* runaway */
    FC_F_GAS_FEED,      /* cannot reach pressure: empty bottle or blind gauge */
    FC_F_XRAY,
    FC_F_GM_DEAD,
    FC_F_HOST_LOST,
    FC_F_LOOP,          /* control loop stalled */
    FC_F_EN_READBACK,   /* EN_READBACK disagrees with the HV_ENABLE drive */
} fc_fault_t;

typedef enum { FC_SRC_USB, FC_SRC_TCP } fc_src_t;

typedef enum {
    FC_CMD_PING, FC_CMD_PUMP, FC_CMD_ARM, FC_CMD_START, FC_CMD_SET,
    FC_CMD_STOP, FC_CMD_OFF, FC_CMD_RESET,
} fc_cmd_type_t;

typedef struct {
    fc_cmd_type_t type;
    bool on;                /* pump */
    bool has_kv, has_ma, has_mtorr;
    float kv, ma, mtorr;    /* start, set */
} fc_cmd_t;

typedef struct {
    float kv;               /* HV_MON, kV: valid only while the inverter's 12 V is up */
    float ma;               /* I_MON, mA: same */
    float p1_v;             /* VAC_P1, gauge volts */
    float p2_v;             /* VAC_P2, gauge volts */
    bool interlock_closed;
    bool en_readback;       /* EN_READBACK: high = loop side on, logic side off */
    bool fault_in;          /* FAULT asserted now or since the last step */
    uint32_t n_pulses;      /* neutron pulses since the last step */
    uint32_t gm_pulses;
} fc_inputs_t;

typedef struct {
    bool hv_enable;
    float set_kv;           /* 0..FC_KV_HARD_MAX */
    float lim_ma;           /* 0..FC_MA_HARD_MAX */
    float valve;            /* D2 valve duty 0..1 */
    bool pump_on;
    bool hv_warn;           /* pre-ramp sounder */
    bool k1_permit;         /* GPIO14: K1 pulls in only with the loop closed AND this high */
} fc_outputs_t;

#define FC_ARC_HIST 5
#define FC_ARC_LOG 16
#define FC_BUCKETS 21       /* 100 ms each: 2 s plus the one filling */

typedef struct {
    fc_config_t cfg;
    fc_state_t state;
    fc_fault_t fault;
    const char *note;       /* why HV last stopped without a fault */

    fc_inputs_t in;         /* last inputs */
    fc_outputs_t out;

    float p1, p2;           /* mTorr, -1 when invalid */
    fc_gauge_status_t p1_st, p2_st;

    uint32_t now;
    bool stepped;

    /* host */
    bool host_seen;
    uint32_t host_ms;
    bool armed;
    uint32_t armed_ms;

    /* run request */
    float target_kv, target_ma, p_sp;

    /* HV phase */
    uint8_t phase;          /* internal: gas, ramp, backoff */
    float ceiling_kv;
    uint32_t phase_ms;      /* start of the current phase */
    uint32_t run_ms;        /* start of the run */
    uint32_t band_since;
    bool in_band;
    float valve_i;

    /* arcs */
    float kv_hist[FC_ARC_HIST], ma_hist[FC_ARC_HIST];
    uint8_t hist_n, hist_i;
    uint32_t arc_times[FC_ARC_LOG];
    uint8_t arc_log_n, arc_log_i;
    uint32_t arcs;          /* total since boot */

    /* condition timers: 0 = not active, else time it began */
    uint32_t t_overvolt, t_overcur, t_track, t_stuck, t_mon, t_mon_i, t_gauge,
             t_disagree, t_press, t_starve, t_blind, t_ready, t_faultline,
             t_en_open, t_en_drive, t_en_low;

    /* Loop and EN_READBACK. HV_MON, I_MON and FAULT mean something only while the
     * inverter's 12 V is up, that is some time after the loop has closed. */
    bool rd_valid;          /* readings valid: K1 on for RD_SETTLE_MS */
    bool k1_prev;           /* K1 state at the last step: loop closed AND K1_PERMIT high */
    bool k1_on;             /* K1 is (or should be) pulled in */
    uint32_t k1_since;      /* when K1 last changed (boot time until then) */
    bool k1_changed;        /* k1_since is a real transition, not the boot state */
    bool probe;             /* a reset asked for K1 to read HV in a fault */
    uint32_t probe_ms;
    uint32_t t_en_hi;
    bool en_open_bad;       /* loop-side switch or K1 seen on when it should be off; cleared only by a restart */
    bool en_win_low;        /* EN_READBACK read low for 50 ms in this K1-off window */
    bool en_win_high;      /* EN_READBACK read high at any time in this K1-off window */
    bool en_hi_seen;       /* in this K1 closure it read high with HV_ENABLE low: the 12 V was up */
    bool en_open_ok;        /* a K1-off window test has passed since the restart */
    bool en_drive_lat;      /* a drive mismatch was found: until restart */
    bool probe_hv_bad;      /* a reset's look found HV with the supply held off */
    bool en_drive_bad;      /* EN_READBACK disagrees with the drive right now */

    /* counts */
    uint32_t n_tot, gm_tot;
    uint32_t n_bkt[FC_BUCKETS], gm_bkt[FC_BUCKETS];
    uint32_t bkt_id;        /* counts 100 ms buckets; never wraps in use */
    uint32_t bkt_ms;        /* when the filling bucket began */
    bool gm_seen;
    uint32_t gm_ms;
} fc_t;

/* abnormal_reset: the last reset was a watchdog, panic or brownout. */
void fc_init(fc_t *c, const fc_config_t *cfg, bool abnormal_reset);

/* Advance the machine. now_ms must not go backwards; wrap-around is fine. */
void fc_step(fc_t *c, uint32_t now_ms, const fc_inputs_t *in, fc_outputs_t *out);

/* Handle a host command. Returns NULL when accepted, else why not.
 * A command that lowers risk (stop, off) is always accepted. */
const char *fc_command(fc_t *c, const fc_cmd_t *cmd, fc_src_t src, uint32_t now_ms);

/* Current outputs, so stop/off act before the next step. */
void fc_outputs(const fc_t *c, fc_outputs_t *out);

/* Pulses per second over the last second. */
float fc_n_cps(const fc_t *c);
float fc_gm_cps(const fc_t *c);

const char *fc_state_name(fc_state_t s);
const char *fc_fault_name(fc_fault_t f);

#endif
