/* The glow-paschen controller: pure C, no IDF calls. One gc_step() per 1 ms
 * tick turns the board's inputs (up to 4 ADC samples, the digital lines) into
 * the board's outputs. Arming, tests, limits and trips are all decided here. */
#ifndef GC_CORE_H
#define GC_CORE_H

#include <stdbool.h>
#include <stdint.h>
#include "gc_config.h"

typedef enum { GC_SAFE, GC_ARMING, GC_ARMED, GC_RAMP, GC_GLOW, GC_FILL, GC_TRIP } gc_state_t;
typedef enum { GC_T_NONE, GC_T_SHOT, GC_T_SERIES, GC_T_GLOW, GC_T_FILL, GC_T_DECAY } gc_test_t;
typedef enum {
    GC_F_NONE, GC_F_REBOOT, GC_F_OPERATOR, GC_F_LOOP_OPEN, GC_F_VIN, GC_F_VPS,
    GC_F_ADC, GC_F_HOST_LOST, GC_F_GAUGE, GC_F_DUMP, GC_F_TRACK,
    GC_F_OVERCURRENT, GC_F_GLOW_TIME, GC_F_SETPOINT, GC_F_RAMP, GC_F_POLARITY,
    GC_F_DIV_OPEN,
    GC_F_COUNT
} gc_fault_t;
typedef enum { GC_GAS_AIR, GC_GAS_AR, GC_GAS_HE, GC_GAS_COUNT } gc_gas_t;

/* Run-time settable values (the set command). */
typedef struct {
    float ilim_a;       /* gap current limit */
    float glow_s;       /* glow limit */
    float ballast;      /* ohms */
    float div_out;      /* divider ratios, HV volts per pin volt */
    float div_anode;
    float deion_s;
    float polarity;     /* +1 or -1: sign of the HV module; readings are multiplied by it */
    float g2_fs_pa;     /* second gauge: pascals at 10 V */
    bool gauge2;        /* second gauge in use */
    gc_gas_t gas;
} gc_config_t;

/* One simultaneous ADC sample, in volts at the ADC pins. */
typedef struct { float out, anode, pir, photo, g2; } gc_sample_t;

typedef struct {
    gc_sample_t s[GC_MAX_SAMPLES];
    int n;                  /* fresh samples this tick; 0 when the ADC is silent */
    float vin, vps;         /* supply volts (NAN: no reading) */
    bool loop_ok, wdog_ok;
} gc_inputs_t;

typedef struct {
    float ctrl_v;           /* DAC output, 0-5 V */
    bool arm_en, dump_en;   /* dump_en high = dump open */
    bool sdn_hold;          /* high = module held off */
    bool wdog_kick;         /* toggles every 10 ms while the loop runs */
    bool sol1, sol2;
    bool buzzer, led_armed, led_fault;
} gc_outputs_t;

typedef enum { GC_EV_NONE, GC_EV_SHOT, GC_EV_GLOW, GC_EV_FILL, GC_EV_DECAY } gc_ev_kind_t;

/* One result line, queued by the core and sent by the app. */
typedef struct {
    gc_ev_kind_t kind;
    int n;                  /* shot number or pulse count */
    const char *end;
    float vb, t_s, rate, p_pa, pir_v;
    float v_glow, i_ma, tau_unused;
} gc_event_t;

#define GC_EVQ 8

typedef struct {
    float out, an, i_ma, ph;
    uint32_t t;
} gc_bline_t;

typedef struct {
    gc_config_t cfg;
    gc_state_t state;
    gc_fault_t fault;
    gc_test_t test;
    bool dump_latched;      /* a failed dump test: no arming until a power cycle */
    uint32_t now, last_host;
    gc_inputs_t in;
    gc_outputs_t out;

    /* measurement */
    float out_v, an_v, i_a;         /* tick means, offset corrected, HV volts / amps */
    float out_f, an_f;              /* 50 ms filtered, for records */
    float ph_v, pir_v, p_raw_pa, p_pa, p_fill, p2_pa;
    float off_out, off_an;
    bool pir_valid, adc_ok;
    uint32_t last_samples;

    /* arming */
    bool armed;                     /* relay on: loop, VIN and VPS are watched */
    uint32_t t_state, t_vps;
    bool vps_seen;
    double cal_out, cal_an;
    int cal_n;

    /* supervision timers (ms) */
    uint32_t t_vin, t_gauge, t_oc, t_track, t_pol, t_adc, t_glow_ext, t_vpsdb, t_div, t_divp;
    uint32_t oc_blank_until;
    uint32_t dump_chk_at;           /* 0: no dump test pending */
    bool dump_chk;

    /* tests */
    int phase;
    float sp_v, rate, vmax, vstart, glow_i, glow_ctrl, glow_ctrl_i, glow_t_s;
    float glow_v_acc, glow_i_acc;
    int glow_acc_n;
    uint32_t t_phase, t_test;
    uint32_t deion_until;
    bool dump_hold;                 /* dump kept closed after a test */
    bool dump_open, sdn;            /* what the dump driver and SDN_HOLD are told */
    float ctrl;                     /* what the DAC is told, volts */
    float i_f;                      /* 50 ms filtered gap current, amps */
    float raw_out, raw_an;          /* tick means before the offsets */
    bool pir_bad;                   /* gauge signal outside 0.5-10.2 V this tick */
    bool g2_bad;
    uint32_t t_cal;
    int series_n, series_i, shots;
    int cur_shot;
    bool next_shot_pending;
    float ramp_t_s;
    float decay_v;

    /* fill */
    float fill_target;
    int fill_ms, fill_gap, fill_pulses;
    uint32_t t_pulse;
    bool pulse_on;
    int fill_from_armed;

    /* breakdown detection */
    float an_win[GC_BD_WIN];
    int win_i, win_n, bd_hits, bd_drops;
    float bd_vb;

    /* events and bursts */
    gc_event_t ev[GC_EVQ];
    int ev_head, ev_n;
    gc_bline_t ring[GC_RING];
    uint32_t ring_wr, ring_rd;
    int burst_left;
    bool status_req;
    uint32_t drops;                 /* lines lost: result queue full, burst ring overrun;
                                     * the app adds its own (queues, over-long input) */

    bool kick;
    uint32_t kick_next, buzz_until;
} gc_t;

typedef enum {
    GC_CMD_PING, GC_CMD_ARM, GC_CMD_DISARM, GC_CMD_SHOT, GC_CMD_SERIES,
    GC_CMD_GLOW, GC_CMD_STOP, GC_CMD_FILL, GC_CMD_DECAY, GC_CMD_SET,
    GC_CMD_TRIP, GC_CMD_RESET, GC_CMD_STATUS, GC_CMD_COUNT
} gc_cmd_type_t;

enum {
    GC_K_RATE = 1u << 0, GC_K_VMAX = 1u << 1, GC_K_VSTART = 1u << 2, GC_K_N = 1u << 3,
    GC_K_IMA = 1u << 4, GC_K_S = 1u << 5, GC_K_PA = 1u << 6, GC_K_MS = 1u << 7,
    GC_K_GAPMS = 1u << 8, GC_K_V = 1u << 9, GC_K_ILIM = 1u << 10,
    GC_K_GLOWS = 1u << 11, GC_K_BALLAST = 1u << 12, GC_K_DIVOUT = 1u << 13,
    GC_K_DIVAN = 1u << 14, GC_K_DEION = 1u << 15, GC_K_GAUGE2 = 1u << 16,
    GC_K_GAS = 1u << 17, GC_K_POL = 1u << 18,
};

typedef struct {
    gc_cmd_type_t type;
    uint32_t has;
    float rate, vmax, vstart, n, i_ma, s, pa, ms, gap_ms, v;
    float ilim_ma, glow_s, ballast, div_out, div_anode, deion_s, gauge2, polarity;
    int gas;
} gc_cmd_t;

gc_config_t gc_config_default(void);

/* abnormal: the last reset was not a normal start; the controller starts in
 * TRIP (fault reboot) until the operator resets it. */
void gc_init(gc_t *c, const gc_config_t *cfg, bool abnormal, uint32_t now);

/* One millisecond tick. */
void gc_step(gc_t *c, uint32_t now, const gc_inputs_t *in, gc_outputs_t *out);

/* Run a parsed command. Returns NULL if accepted, or why not. */
const char *gc_command(gc_t *c, const gc_cmd_t *cmd, uint32_t now);

/* Pop the next result line; false when none. */
bool gc_event_pop(gc_t *c, gc_event_t *ev);

/* Pop the next 1 kHz burst line; false when none is due. */
bool gc_burst_pop(gc_t *c, gc_bline_t *b);

/* Pirani and gauge conversions, exposed for tests and the sim. */
float gc_pirani_pa(float pin_v);
float gc_pirani_factor(gc_gas_t g, float p_true); /* reading = true / factor */
float gc_pirani_true(gc_gas_t g, float p_reading);  /* the record's p_pa */
float gc_gas_fill_factor(gc_gas_t g);   /* what the fill limit multiplies the reading by */

const char *gc_state_name(gc_state_t s);
const char *gc_fault_name(gc_fault_t f);
const char *gc_test_name(gc_test_t t);
const char *gc_gas_name(gc_gas_t g);

#endif
