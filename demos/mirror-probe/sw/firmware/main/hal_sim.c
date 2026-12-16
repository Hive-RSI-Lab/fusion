/* hal.h against the plant model: no pin is touched. The plant is a global so
 * a QEMU scenario can set it through gdb. */
#include <string.h>

#include "esp_random.h"

#include "hal.h"
#include "pp_plant.h"

pp_t plant;                 /* e.g. {"set":"plant.loop_open = 1"} */
static pc_outputs_t last;

void hal_init(const pc_config_t *cfg)
{
    pp_init(&plant, esp_random());
    memset(&last, 0, sizeof(last));
    last.dac_code = pc_dac_code(0.0f);
}

void hal_read(pc_inputs_t *in)
{
    pp_step(&plant, &last, in);
}

void hal_write(const pc_outputs_t *out)
{
    last = *out;
}

void hal_position(float z_mm)
{
    pp_set_pos(&plant, z_mm);
}
