/* A model of the cell, the two regulated channels, the coil in liquid
 * nitrogen and the safety latch, for testing the controller without
 * hardware. Lumped and approximate: it exercises the controller's logic
 * and the quench detection; it does not predict the real coil. */
#ifndef HP_PLANT_H
#define HP_PLANT_H

#include <stdbool.h>
#include <stdint.h>
#include "hc_core.h"

typedef struct {
    /* the coil */
    bool ni;                /* no-insulation winding */
    float l_h;
    float rc_ohm;           /* NI turn-to-turn resistance (tau = L / Rc) */
    float ic77_a;           /* coil Ic at 77 K */
    float n;                /* power-law index */
    float tape_m;           /* wound tape */
    float rn_ohm_m;         /* normal-state resistance per metre (the copper) */
    float zone_frac;        /* the heater's zone, as a fraction of the tape */
    float f_half;           /* share of the inductive voltage on the measured half */
    float t_bath_k;

    /* faults to inject */
    bool loop_open;
    bool rtd_fault;
    bool out_of_bath;       /* coil warms toward room temperature */
    bool sw_stuck_off;      /* series switch never turns on */
    bool supply_stuck;      /* channel 1 regulator ignores its setpoint (full on) */
    bool ch2_dead;          /* channel 2 delivers nothing */
    bool adc_dead;          /* the precision ADCs stop answering: NaN */
    bool hang;              /* firmware stops kicking: the plant sees no edges */
    float vref_v;
    float vbat_offset_v;
    float ambient_c;
    bool button_trip;       /* the TRIP button is held */

    /* state */
    float i1, i2;           /* channel currents */
    float il;               /* current in the inductive branch */
    float it;               /* terminal current */
    float v;                /* coil terminal voltage */
    float v_half;
    float v_res_in, v_res_out;
    float t_zone, t_coil, t_hs;
    bool latch_tripped;
    bool cmp_coil, cmp_oc, cmp_ot;  /* sticky, as the HAL captures them */
    bool last_kick;
    uint32_t ms_since_kick;
    uint32_t rng;
} hp_plant_t;

void hp_plant_init(hp_plant_t *pl, uint32_t seed);

/* Advance 1 ms under the controller's outputs and fill in its inputs. */
void hp_plant_step(hp_plant_t *pl, const hc_outputs_t *out, hc_inputs_t *in);

/* The RESET button: clears the latch only if the setpoint is zero. */
void hp_plant_reset_button(hp_plant_t *pl, const hc_outputs_t *out);

#endif
