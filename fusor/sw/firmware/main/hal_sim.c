/* hal.h against the plant model: no pin is touched. */
#include <string.h>

#include "esp_random.h"

#include "fc_plant.h"
#include "hal.h"

static fc_plant_t plant;
static fc_outputs_t last;

void hal_init(const fc_config_t *cfg)
{
    fc_plant_init(&plant, cfg, esp_random());
    memset(&last, 0, sizeof(last));
}

void hal_read(fc_inputs_t *in)
{
    fc_plant_step(&plant, 0.001f, &last, in);
}

void hal_write(const fc_outputs_t *out)
{
    last = *out;
}
