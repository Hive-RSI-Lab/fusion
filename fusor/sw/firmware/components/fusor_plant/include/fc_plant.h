/* A rough model of the supply, chamber and detectors, for testing the
 * controller without hardware. The numbers are chosen to be plausible, not
 * measured: it exercises the state machine and says nothing about physics. */
#ifndef FC_PLANT_H
#define FC_PLANT_H

#include <stdbool.h>
#include <stdint.h>
#include "fc_core.h"

typedef enum {
    FC_PG_OK,
    FC_PG_DEAD,     /* reads 0 V */
    FC_PG_OPEN,     /* wire off, pulled high */
    FC_PG_STUCK,    /* holds the last volts */
} fc_plant_gauge_t;

typedef struct {
    /* faults to inject */
    bool interlock_open;
    bool en_loop_short;     /* loop-side enable switch shorted: readback high with the loop open */
    bool en_logic_short;    /* logic-side enable switch shorted: readback low with the loop closed */
    bool jhv_unplugged;     /* J_HV off: readback low with the loop closed */
    bool k1_fet_short;      /* K1_PERMIT FET shorted: K1 follows the loop alone */
    bool k1_stuck_open;     /* K1 never pulls in */
    fc_plant_gauge_t p1_fail, p2_fail;
    float leak_mtorr_s;     /* air leak */
    bool gas_empty;         /* bottle empty */
    bool h2;                /* light hydrogen: no D-D neutrons (control run) */
    bool gm_dead;
    float gm_extra_cps;     /* extra radiation at the monitor */
    bool hv_mon_dead;
    bool supply_stuck_on;   /* supply ignores disable */
    bool fault_line;        /* inverter holds FAULT */
    bool fault_on_arc;      /* inverter pulses FAULT when it arcs */
    float arc_above_kv;     /* 0 = never; else arcs at random above this */
    float arc_rate_hz;
    int arc_now;            /* set to 3 for one arc of 3 ms */

    /* state */
    float p;                /* chamber pressure, mTorr */
    float kv, ma;
    float n_rate;           /* detected neutron counts per second */
    float p1_v, p2_v;
    int arc_left;
    float il_s;             /* seconds since K1 last changed */
    bool v12_up;            /* the inverter's 12 V was up at the last step */
    bool il_was_closed;     /* K1 was on */
    uint32_t rng;
    fc_gauge_cal_t cal_p1, cal_p2;
} fc_plant_t;

void fc_plant_init(fc_plant_t *pl, const fc_config_t *cfg, uint32_t seed);

/* Advance by dt_s (about 1 ms) under the given outputs and fill in the
 * controller's inputs. */
void fc_plant_step(fc_plant_t *pl, float dt_s, const fc_outputs_t *out,
                   fc_inputs_t *in);

#endif
