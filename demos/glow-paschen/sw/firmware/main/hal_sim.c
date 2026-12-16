/* hal.h against the plant model: no pin is touched. The plant is a global so
 * a QEMU scenario can set it through gdb. */
#include <string.h>

#include "esp_random.h"

#include "hal.h"
#include "gp_plant.h"

gp_plant_t plant;           /* e.g. {"set":"plant.loop_open = 1"} */
static gc_outputs_t last;

void hal_init(const gc_config_t *cfg)
{
    gp_init(&plant, esp_random());
    memset(&last, 0, sizeof(last));
    last.sdn_hold = true;
}

void hal_read(gc_inputs_t *in)
{
    gp_step(&plant, &last, in);
}

void hal_write(const gc_outputs_t *out)
{
    last = *out;
}
