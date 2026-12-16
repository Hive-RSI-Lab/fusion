/* The board as the controller sees it: hal_esp.c (hardware) or hal_sim.c
 * (plant model). */
#ifndef HAL_H
#define HAL_H

#include "gc_core.h"

/* Call first thing: drives every output to its off state (SDN_HOLD high,
 * relay off, dump closed, solenoids shut, DAC at zero). */
void hal_init(const gc_config_t *cfg);

/* Once per control tick. */
void hal_read(gc_inputs_t *in);
void hal_write(const gc_outputs_t *out);

#endif
