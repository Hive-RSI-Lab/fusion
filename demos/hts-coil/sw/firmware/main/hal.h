/* The board as the controller sees it: hal_esp.c (hardware) or hal_sim.c
 * (plant model). */
#ifndef HAL_H
#define HAL_H

#include "hc_core.h"

/* Call first thing: drives every output to its off state (TRIP_REQ high). */
void hal_init(const hc_config_t *cfg);

/* Once per control tick. */
void hal_read(hc_inputs_t *in);
void hal_write(const hc_outputs_t *out);

#endif
