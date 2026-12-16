/* A model of the probe in the plasma, and of the board around it. It stands
 * in for the hardware in the emulator, the desktop sim and the host tests. Not
 * a plasma code: just the shapes the real probe sees (DESIGN.md section 5). */
#ifndef PP_PLANT_H
#define PP_PLANT_H

#include <stdbool.h>
#include <stdint.h>
#include "pc_core.h"

#define PP_KNOTS 16

typedef struct {
    float z_mm, n_m3, te_ev, vp_v;
} pp_knot_t;

typedef struct {
    /* plasma: knots against z, linear between (n by its log) */
    pp_knot_t knot[PP_KNOTS];
    int n_knots;
    float mass_amu;         /* ion mass (argon 39.948) */
    float area_m2;          /* probe tip area */
    float r_series;         /* shunt + protection resistor, ohms */
    float i_limit;          /* the driver's own current limit, amperes */
    float div_s;            /* VPROBE divider, siemens, returning to PC_VMID_V */
    float off_hi_a, off_lo_a;   /* amplifier offsets, as a current */
    float v_grow;           /* ion current grows by 1 per this many volts below Vf */
    float b_knee_t;         /* electron current is cut by 1/sqrt(1+(B/b_knee)^2) */

    /* noise, per ADC sample */
    float noise_hi_a, noise_lo_a, noise_v;

    /* knobs a test or scenario may change */
    int open;               /* probe open: no plasma current (the self-test) */
    float leak_s;           /* conductance from the probe to ground, siemens */
    int fault_hv;           /* the probe node goes to -2 kV through the network */
    int loop_open;          /* lid open */
    int drv_flag_low;       /* driver reports a fault */
    int adc_stall;          /* no ADC samples arrive */
    float rail_offset_v;    /* added to the negative rail */
    float v24_v;

    /* state */
    float z_mm, b_t;
    float n_loc, te_loc, vp_loc;
    float v_drv, v_probe, v_neg, i_probe;
    bool hw_latched;        /* the comparator latch (HWTRIP low) */
    uint32_t rng;
} pp_t;

void pp_init(pp_t *p, uint32_t seed);
void pp_set_uniform(pp_t *p, float n_m3, float te_ev, float vp_v);
void pp_set_knots(pp_t *p, const pp_knot_t *k, int n);
void pp_set_pos(pp_t *p, float z_mm);

/* One millisecond: the outputs the controller wrote last tick in, the inputs
 * for this tick out. */
void pp_step(pp_t *p, const pc_outputs_t *out, pc_inputs_t *in);

/* Ring-pair field on the axis, tesla, z from the grounded plate's gasket face. */
float pp_field_t(float z_mm);

/* Ideal currents at a probe potential (amperes, electron current positive). */
float pp_ion_sat_a(const pp_t *p);
float pp_elec_sat_a(const pp_t *p);
float pp_float_v(const pp_t *p);

#endif
