/* A model of the rig: the HV module, dump, bleeder, ballast, dividers, the
 * gap, the chamber, the gauges, the ADC, the loop and the hardware watchdog.
 * Pure C. Used by the host tests, the desktop sim and the QEMU build. */
#ifndef GP_PLANT_H
#define GP_PLANT_H

#include <stdint.h>
#include "gc_core.h"

/* Paschen constants (A in 1/(Torr cm), B in V/(Torr cm)), one set per gas,
 * indexed by gc_gas_t. */
extern const float GP_A[GC_GAS_COUNT], GP_B[GC_GAS_COUNT], GP_GAMMA[GC_GAS_COUNT];

typedef struct {
    /* things a test may poke (also reachable from gdb under QEMU) */
    int loop_open;          /* 1: the loop is open */
    int adc_dead;           /* 1: the ADC delivers nothing */
    int pir_fault;          /* 1: gauge cable open (0 V), 2: gauge over range */
    float vin;              /* 24 V supply */
    float gap_mm;
    float p_pa;             /* true chamber pressure */
    float pir_gain;         /* gauge gain error */
    float g2_fs_pa;
    int gas;                /* gc_gas_t */
    float polarity;         /* +1 or -1: sign of the module's output */
    float module_v_scale;   /* 1.0; a value below 1 models a weak module */
    int dump_stuck;         /* 1: the dump never discharges (dump test must catch it) */
    int div_open;           /* 1: the OUT divider's top string is open: OUT reads 0 V */

    /* state */
    double v;               /* OUT magnitude, volts */
    double va;              /* ANODE magnitude */
    int conducting;
    double i_gap;           /* amps */
    double wdog_left;       /* seconds until the watchdog drops */
    int kick_prev;
    int relay, vps_on, dump_open;
    float ph_v;
    float off_out, off_an;  /* ADC offsets, pin volts */
    uint32_t rng;
    double t;
} gp_plant_t;

void gp_init(gp_plant_t *p, uint32_t seed);

/* Advance 1 ms with the outputs the controller drove, and fill in the inputs
 * it will see (4 ADC samples and the digital lines). */
void gp_step(gp_plant_t *p, const gc_outputs_t *out, gc_inputs_t *in);

/* Breakdown voltage at a true pressure and gap, volts. 1e9: none. */
float gp_paschen(int gas, float p_pa, float gap_mm);

/* The gauge's true reading for a true pressure: volts at the 0-10 V output. */
float gp_pirani_volts(const gp_plant_t *p);

#endif
