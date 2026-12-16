#include <math.h>
#include <string.h>
#include "pp_plant.h"

#define QE 1.602176634e-19f
#define ME 9.1093837e-31f
#define AMU 1.66053907e-27f

/* Two N42 rings, poles the same way; distances from the plasma ends. */
static float ring_f(float x, float len, float r)
{
    return (x + len) / sqrtf((x + len) * (x + len) + r * r) - x / sqrtf(x * x + r * r);
}

static float ring_t(float x_mm)
{
    const float br = 1.30f, ro = 25.4f, ri = 3.175f, len = 50.8f;
    return 0.5f * br * (ring_f(x_mm, len, ro) - ring_f(x_mm, len, ri));
}

float pp_field_t(float z_mm)
{
    return ring_t(28.0f + z_mm) + ring_t(15.0f + (300.0f - z_mm));
}

static float urand(pp_t *p)
{
    uint32_t x = p->rng;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    p->rng = x;
    return (float)(x >> 8) / 16777216.0f;
}

/* Unit-variance, roughly normal. */
static float gauss(pp_t *p)
{
    return (urand(p) + urand(p) + urand(p) + urand(p) - 2.0f) * 1.7320508f;
}

void pp_set_knots(pp_t *p, const pp_knot_t *k, int n)
{
    if (n < 1)
        n = 1;
    if (n > PP_KNOTS)
        n = PP_KNOTS;
    memcpy(p->knot, k, (size_t)n * sizeof(*k));
    p->n_knots = n;
    pp_set_pos(p, p->z_mm);
}

void pp_set_uniform(pp_t *p, float n_m3, float te_ev, float vp_v)
{
    pp_knot_t k = { 0.0f, n_m3, te_ev, vp_v };
    pp_set_knots(p, &k, 1);
}

void pp_set_pos(pp_t *p, float z)
{
    p->z_mm = z;
    p->b_t = pp_field_t(z);
    const pp_knot_t *k = p->knot;
    int m = p->n_knots;
    if (m == 1 || z <= k[0].z_mm) {
        p->n_loc = k[0].n_m3;
        p->te_loc = k[0].te_ev;
        p->vp_loc = k[0].vp_v;
        return;
    }
    if (z >= k[m - 1].z_mm) {
        p->n_loc = k[m - 1].n_m3;
        p->te_loc = k[m - 1].te_ev;
        p->vp_loc = k[m - 1].vp_v;
        return;
    }
    int i = 0;
    while (i + 2 < m && z > k[i + 1].z_mm)
        i++;
    float f = (z - k[i].z_mm) / (k[i + 1].z_mm - k[i].z_mm);
    p->n_loc = expf(logf(k[i].n_m3) * (1 - f) + logf(k[i + 1].n_m3) * f);
    p->te_loc = k[i].te_ev + f * (k[i + 1].te_ev - k[i].te_ev);
    p->vp_loc = k[i].vp_v + f * (k[i + 1].vp_v - k[i].vp_v);
}

void pp_init(pp_t *p, uint32_t seed)
{
    memset(p, 0, sizeof(*p));
    p->rng = seed ? seed : 0x1234567u;
    p->mass_amu = 39.948f;
    p->area_m2 = 3.2e-6f;       /* 0.25 mm x 4 mm wire and its end */
    p->r_series = 2000.0f;
    p->i_limit = 9.0e-3f;
    p->div_s = PC_DIV_S;
    p->off_hi_a = 2.5e-6f;
    p->off_lo_a = 3.2e-6f;
    p->v_grow = 200.0f;
    p->b_knee_t = 0.030f;
    p->noise_hi_a = 3e-6f;
    p->noise_lo_a = 12e-9f;
    p->noise_v = 0.005f;
    p->v24_v = 24.0f;
    static const pp_knot_t def[3] = {
        { 0.0f, 4e15f, 3.0f, 4.0f },
        { 150.0f, 1.2e16f, 4.5f, 6.0f },
        { 300.0f, 6e15f, 3.5f, 5.0f },
    };
    pp_set_knots(p, def, 3);
    pp_set_pos(p, 140.0f);
}

float pp_ion_sat_a(const pp_t *p)
{
    return 0.61f * p->n_loc * QE * p->area_m2 *
           sqrtf(p->te_loc * QE / (p->mass_amu * AMU));
}

static float mag_factor(const pp_t *p)
{
    float r = p->b_t / p->b_knee_t;
    return 1.0f / sqrtf(1.0f + r * r);
}

float pp_elec_sat_a(const pp_t *p)
{
    float ve = sqrtf(8.0f * p->te_loc * QE / (3.14159265f * ME));
    return 0.25f * p->n_loc * QE * p->area_m2 * ve * mag_factor(p);
}

float pp_float_v(const pp_t *p)
{
    float ies = pp_elec_sat_a(p), iis = pp_ion_sat_a(p);
    return p->vp_loc + p->te_loc * logf(iis / ies);
}

/* Current through the shunt with the probe at potential v: the plasma's, a
 * leak's and the divider's. */
static float i_of_v(const pp_t *p, float v, float ies, float iis, float vf)
{
    float i = p->leak_s * v + p->div_s * (v - PC_VMID_V);
    if (p->open)
        return i;
    float d = v - p->vp_loc;
    float ie = d < 0 ? ies * expf(d / p->te_loc) : ies * (1.0f + d / 100.0f);
    float ii = iis * (1.0f + (v < vf ? (vf - v) / p->v_grow : 0.0f));
    return i + ie - ii;
}

static float clampf(float x, float lo, float hi)
{
    return x < lo ? lo : x > hi ? hi : x;
}

void pp_step(pp_t *p, const pc_outputs_t *out, pc_inputs_t *in)
{
    float ies = pp_elec_sat_a(p), iis = pp_ion_sat_a(p), vf = pp_float_v(p);
    float v_target = pc_dac_volts(out->dac_code);
    bool drv_on = out->drv_en && !p->hw_latched;
    float sum_hi = 0, sum_lo = 0, sum_vp = 0;
    const int sub = 2;

    if (!drv_on)
        v_target = 0.0f;
    float rail_target = out->neg_en ? -55.6f + p->rail_offset_v : 0.0f;

    for (int s = 0; s < sub; s++) {
        float dt = 1.0f / sub;      /* ms */
        p->v_drv += (v_target - p->v_drv) * (1.0f - expf(-dt / 0.15f));
        p->v_neg += (rail_target - p->v_neg) * (1.0f - expf(-dt / 2.0f));

        /* solve v + R i(v) = v_drv; the left side rises with v */
        float lo = -150.0f, hi = 150.0f;
        for (int it = 0; it < 24; it++) {
            float mid = 0.5f * (lo + hi);
            float im = clampf(i_of_v(p, mid, ies, iis, vf), -1.0f, 1.0f);
            if (im > p->i_limit || (im > -p->i_limit && mid + p->r_series * im > p->v_drv))
                hi = mid;
            else
                lo = mid;
        }
        float v = 0.5f * (lo + hi);
        float i = i_of_v(p, v, ies, iis, vf);
        p->v_probe = v;
        p->i_probe = i;

        /* the comparator watches the real node */
        if (p->fault_hv)
            v = -2000.0f;
        if (v < PC_VP_LO || v > PC_VP_HI)
            p->hw_latched = true;

        sum_hi += clampf(i + p->off_hi_a + p->noise_hi_a * gauss(p), -PC_I_HIGH_FS_A, PC_I_HIGH_FS_A);
        sum_lo += clampf(i + p->off_lo_a + p->noise_lo_a * gauss(p), -PC_I_LOW_FS_A, PC_I_LOW_FS_A);
        sum_vp += clampf(v, -75.0f, 75.0f) + p->noise_v * gauss(p);
    }
    if (out->fault_clr && !p->fault_hv && p->v_probe >= PC_VP_LO && p->v_probe <= PC_VP_HI)
        p->hw_latched = false;

    memset(in, 0, sizeof(*in));
    in->adc_n = p->adc_stall ? 0 : sub;
    in->i_high_a = sum_hi / sub;
    in->i_low_a = sum_lo / sub;
    in->v_probe = sum_vp / sub;
    in->v_drv = p->v_drv;
    in->v_neg = p->v_neg;
    in->v24 = p->v24_v;
    in->loop_ok = !p->loop_open;
    in->drv_flag_ok = !p->drv_flag_low;
    in->hwtrip_ok = !p->hw_latched;
}
