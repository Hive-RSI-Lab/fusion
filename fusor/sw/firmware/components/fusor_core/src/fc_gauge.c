#include <math.h>
#include "fc_gauge.h"

fc_gauge_status_t fc_gauge_read(const fc_gauge_cal_t *cal, float volts, float *mtorr)
{
    float p;

    if (!isfinite(volts) || volts < cal->v_lo) {
        *mtorr = -1.0f;
        return FC_GAUGE_UNDER;
    }
    if (volts > cal->v_hi) {
        *mtorr = -1.0f;
        return FC_GAUGE_OVER;
    }
    if (cal->type == FC_GAUGE_LOG)
        p = powf(10.0f, (volts - cal->zero_v) / cal->scale);
    else
        p = (volts - cal->zero_v) * cal->scale;
    *mtorr = p < 0.0f ? 0.0f : p;
    return FC_GAUGE_OK;
}

float fc_gauge_volts(const fc_gauge_cal_t *cal, float mtorr)
{
    if (cal->type == FC_GAUGE_LOG)
        return cal->zero_v + cal->scale * log10f(mtorr > 1e-3f ? mtorr : 1e-3f);
    return cal->zero_v + mtorr / cal->scale;
}
