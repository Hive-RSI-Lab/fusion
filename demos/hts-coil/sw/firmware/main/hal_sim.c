/* hal.h against the plant model: no pin is touched. The plant and the button
 * are globals so a QEMU scenario can set them through gdb. */
#include <string.h>

#include "esp_random.h"

#include "hal.h"
#include "hp_plant.h"

hp_plant_t plant;           /* e.g. {"set":"plant.loop_open = 1"} */
volatile int sim_button;    /* {"set":"sim_button = 1"} presses RESET */
static hc_outputs_t last;

void hal_init(const hc_config_t *cfg)
{
    hp_plant_init(&plant, esp_random());
    memset(&last, 0, sizeof(last));
    last.trip_req = true;
}

void hal_read(hc_inputs_t *in)
{
    if (sim_button) {
        sim_button = 0;
        hp_plant_reset_button(&plant, &last);
    }
    hp_plant_step(&plant, &last, in);
}

void hal_write(const hc_outputs_t *out)
{
    last = *out;
}
