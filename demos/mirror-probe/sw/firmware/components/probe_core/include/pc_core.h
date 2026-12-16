/* The probe sweep controller. Pure C: no IDF calls, no hardware, nothing but
 * the arguments. The HAL (or the plant model) fills pc_inputs_t once per
 * millisecond and applies pc_outputs_t after pc_step(). */
#ifndef PC_CORE_H
#define PC_CORE_H

#include <stdbool.h>
#include <stdint.h>
#include "pc_config.h"

typedef enum { PC_SAFE, PC_READY, PC_SWEEP, PC_TRIP } pc_state_t;

typedef enum {
    PC_F_NONE, PC_F_OPERATOR, PC_F_OVERCURRENT, PC_F_PROBE_HV, PC_F_RAIL,
    PC_F_DRIVER, PC_F_LID, PC_F_HOST_LOST, PC_F_ADC_STALL, PC_F_REBOOT,
    PC_F_COUNT
} pc_fault_t;

typedef struct {
    float i_trip_a;
    uint32_t i_trip_ms;
    float vp_lo, vp_hi;
    float rail_lo, rail_hi;
    uint32_t host_lost_ms, host_idle_ms, adc_stall_ms;
} pc_config_t;

/* Calibration. The gains come from `set` (a meter check, BUILD.md); the
 * offsets and the leak come from the self-test. Applied to what is recorded,
 * not to the readings the trips use. i = raw * gain - leak_s * vprobe - off. */
typedef struct {
    float ihi_gain, ilo_gain, vp_gain;
    float ihi_off_a, ilo_off_a, leak_s;
} pc_cal_t;

typedef struct {
    int adc_n;              /* ADC samples averaged into this tick; 0 = none arrived */
    float i_high_a;         /* HIGH channel, as a current at the probe */
    float i_low_a;          /* LOW channel (clips at +-118.8 uA) */
    float v_probe;          /* the probe's own potential */
    float v_drv;            /* the driver output */
    float v_neg;            /* the negative rail, volts (about -55.6) */
    float v24;
    bool loop_ok;           /* lid closed */
    bool drv_flag_ok;       /* DRV_FLAG high */
    bool hwtrip_ok;         /* HWTRIP high */
} pc_inputs_t;

typedef struct {
    bool neg_en;
    bool drv_en;
    bool fault_clr;         /* high pulse */
    uint16_t dac_code;
    float dac_v;            /* what dac_code stands for */
    bool led_status, led_fault;
} pc_outputs_t;

typedef enum {
    PC_CMD_PING, PC_CMD_READY, PC_CMD_SWEEP, PC_CMD_STOP, PC_CMD_SELFTEST,
    PC_CMD_SET, PC_CMD_STATUS, PC_CMD_TRIP, PC_CMD_RESET, PC_CMD_COUNT
} pc_cmd_type_t;

enum {
    PC_K_VSTART = 1u << 0, PC_K_VSTOP = 1u << 1, PC_K_STEPS = 1u << 2,
    PC_K_DWELL = 1u << 3, PC_K_N = 1u << 4, PC_K_Z = 1u << 5,
    PC_K_IHI_GAIN = 1u << 6, PC_K_ILO_GAIN = 1u << 7, PC_K_VP_GAIN = 1u << 8,
    PC_K_PARK = 1u << 9,
};

typedef struct {
    pc_cmd_type_t type;
    uint32_t has;
    float vstart, vstop, steps, dwell, n, z_mm;
    float ihi_gain, ilo_gain, vp_gain, park;
} pc_cmd_t;

/* One finished sweep: the average of n runs over the same steps. */
typedef struct {
    uint32_t seq;           /* counts up with each finished sweep */
    uint32_t t_ms;          /* when the first run started */
    float z_mm;
    float vstart, vstop;
    int n_points, n_runs;
    float v[PC_POINTS_MAX];     /* step voltage set on the driver */
    float vp[PC_POINTS_MAX];    /* VPROBE, averaged */
    float i[PC_POINTS_MAX];     /* current from the range in use, averaged; electron current positive */
    char rng[PC_POINTS_MAX + 1];/* 'L' LOW range, 'H' HIGH, 'X' over PC_I_OVER_A, do not trust */
} pc_sweep_t;

typedef enum { PC_EV_TRIP, PC_EV_SELFTEST, PC_EV_STOPPED, PC_EV_COUNT } pc_event_type_t;

typedef struct {
    pc_event_type_t type;
    uint32_t t;
    pc_fault_t fault;       /* PC_EV_TRIP */
    bool pass;              /* PC_EV_SELFTEST */
    float max_i_a, max_dv;  /* PC_EV_SELFTEST: worst LOW distance from the line, worst VPROBE miss */
    float off_a, leak_s;    /* PC_EV_SELFTEST: the line: LOW offset and slope */
} pc_event_t;

#define PC_EVQ 8

typedef struct {
    pc_config_t cfg;
    pc_cal_t cal;
    pc_state_t state;
    pc_fault_t fault;
    uint32_t now;

    /* sweep parameters (what `set` changes) */
    float vstart, vstop;
    int steps, dwell, n_runs;
    float z_mm;
    float park_v;           /* where the probe sits in READY and after a sweep */
    bool selftest_ok;

    /* run state */
    bool testing;           /* the running sweep is the self-test */
    bool pending_ready;
    uint32_t t_ready_req, rail_ok_since, drv_since;
    bool rail_ok_seen;
    int phase, tk, k, run;
    float rv0, rv1;         /* the running sweep's own parameters (the self-test overrides the defaults) */
    int rsteps, rdwell, rn;
    uint32_t t_start;
    float v_set;            /* the voltage the DAC is told */
    uint32_t t_host, t_adc;
    uint32_t clr_until, hw_grace_until;
    int oc_ms, rail_bad_ms, flag_bad_ms;
    float st_max_dv;
    bool st_clip;
    float hold_hi, hold_lo, hold_vp;    /* the last ADC values, for a tick with no sample */
    float g_hi, g_lo;       /* this tick's currents, gain applied, line not subtracted */

    /* accumulation across runs */
    float acc_vp[PC_POINTS_MAX], acc_i[PC_POINTS_MAX];
    uint16_t acc_n[PC_POINTS_MAX];
    float acc_hi[PC_POINTS_MAX];    /* self-test only: HIGH */
    uint8_t acc_h[PC_POINTS_MAX], acc_x[PC_POINTS_MAX];
    pc_sweep_t res;         /* the last finished sweep */

    pc_inputs_t in;         /* calibrated copy of the last inputs */
    pc_event_t ev[PC_EVQ];
    int ev_head, ev_n;
    bool status_req;
} pc_t;

pc_config_t pc_config_default(void);

/* abnormal: the last reset was not a normal start; start in TRIP until reset. */
void pc_init(pc_t *c, const pc_config_t *cfg, bool abnormal, uint32_t now);

/* One millisecond tick. */
void pc_step(pc_t *c, uint32_t now, const pc_inputs_t *in, pc_outputs_t *out);

/* Run a parsed command. NULL if accepted, otherwise why not. */
const char *pc_command(pc_t *c, const pc_cmd_t *cmd, uint32_t now);

bool pc_event_pop(pc_t *c, pc_event_t *ev);

/* DAC code for a driver voltage (clamped to what the driver can do), and back. */
uint16_t pc_dac_code(float volts);
float pc_dac_volts(uint16_t code);

const char *pc_state_name(pc_state_t s);
const char *pc_fault_name(pc_fault_t f);

#endif
