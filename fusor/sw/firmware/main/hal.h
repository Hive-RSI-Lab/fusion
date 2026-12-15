/* The board as the controller sees it: hal_esp.c (hardware) or hal_sim.c
 * (plant model). */
#ifndef HAL_H
#define HAL_H

#include "fc_core.h"

/* Call first thing: drives every output to its off state. */
void hal_init(const fc_config_t *cfg);

/* Once per control tick. */
void hal_read(fc_inputs_t *in);
void hal_write(const fc_outputs_t *out);

#endif
