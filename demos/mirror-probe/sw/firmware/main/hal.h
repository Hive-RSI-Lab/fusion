/* The board as the controller sees it: hal_esp.c (hardware) or hal_sim.c
 * (plant model). */
#ifndef HAL_H
#define HAL_H

#include "pc_core.h"

/* Call first thing: drives every output to its off state (NEG_EN, DRV_EN and
 * FAULT_CLR low, DAC at 0 V, LEDs off). */
void hal_init(const pc_config_t *cfg);

/* Once per control tick. */
void hal_read(pc_inputs_t *in);
void hal_write(const pc_outputs_t *out);

/* The operator-reported probe position, when it changes. Only the plant model
 * cares: the real probe is wherever the hand left it. */
void hal_position(float z_mm);

#endif
