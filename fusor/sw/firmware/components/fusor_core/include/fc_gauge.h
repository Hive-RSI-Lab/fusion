/* Vacuum gauge volts (at the gauge, 0-10 V) to mTorr. */
#ifndef FC_GAUGE_H
#define FC_GAUGE_H

#include <stdbool.h>

typedef enum {
    FC_GAUGE_LINEAR,    /* p = (v - zero_v) * scale       (scale: mTorr/V)    */
    FC_GAUGE_LOG,       /* p = 10^((v - zero_v) / scale)  (zero_v: V at 1 mTorr,
                           scale: V per decade)                               */
} fc_gauge_type_t;

typedef struct {
    fc_gauge_type_t type;
    float zero_v;
    float scale;
    float v_lo;         /* below this the reading is invalid */
    float v_hi;         /* above this the reading is over range */
} fc_gauge_cal_t;

typedef enum {
    FC_GAUGE_OK,
    FC_GAUGE_UNDER,     /* dead or unpowered gauge, or NaN */
    FC_GAUGE_OVER,      /* open wire or pressure above full scale */
} fc_gauge_status_t;

fc_gauge_status_t fc_gauge_read(const fc_gauge_cal_t *cal, float volts, float *mtorr);

/* Inverse, for the plant model. */
float fc_gauge_volts(const fc_gauge_cal_t *cal, float mtorr);

#endif
