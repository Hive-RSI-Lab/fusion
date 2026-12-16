#include "gp_plant.h"

#include <math.h>
#include <string.h>

const float GP_A[GC_GAS_COUNT] = { 15.0f, 12.0f, 3.0f };
const float GP_B[GC_GAS_COUNT] = { 365.0f, 180.0f, 34.0f };
const float GP_GAMMA[GC_GAS_COUNT] = { 0.046f, 0.019f, 0.012f };

#define PA_PER_TORR 133.322
#define R_BLEEDER 20e6
#define R_DIV_TOP 200e6
#define R_DIV_BOT 100e3
#define R_DUMP 100e3
#define C_OUT 0.23e-6
#define RELAY_WDOG_S 0.100
#define CHAMBER_FLOW_PA_S 400.0
#define LEAK_PA_S 0.05
#define SUB 4

static float rnd(gp_plant_t *p)     /* uniform 0-1 */
{
    uint32_t x = p->rng;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    p->rng = x ? x : 1;
    return (float)(x >> 8) / 16777216.0f;
}

static float gauss(gp_plant_t *p)
{
    return rnd(p) + rnd(p) + rnd(p) + rnd(p) - 2.0f;    /* sd about 0.58 */
}

void gp_init(gp_plant_t *p, uint32_t seed)
{
    memset(p, 0, sizeof(*p));
    p->rng = seed ? seed : 0x1234567u;
    p->vin = 24.0f;
    p->gap_mm = 10.0f;
    p->p_pa = 3.0f;
    p->pir_gain = 1.0f;
    p->g2_fs_pa = GC_G2_FS_PA_DEF;
    p->polarity = 1.0f;
    p->module_v_scale = 1.0f;
    p->off_out = (rnd(p) - 0.5f) * 4e-3f;
    p->off_an = (rnd(p) - 0.5f) * 4e-3f;
}

float gp_paschen(int gas, float p_pa, float gap_mm)
{
    double pd = (double)p_pa / PA_PER_TORR * ((double)gap_mm / 10.0);
    double ln_g = log(log(1.0 + 1.0 / GP_GAMMA[gas]));
    double den = log(GP_A[gas] * pd) - ln_g;

    if (pd <= 0 || den <= 0.05)
        return 1e9f;
    return (float)(GP_B[gas] * pd / den);
}

float gp_pirani_volts(const gp_plant_t *p)
{
    if (p->pir_fault == 1)
        return 0.0f;
    if (p->pir_fault == 2)
        return 10.6f;
    float rd = p->p_pa * p->pir_gain / gc_pirani_factor((gc_gas_t)p->gas, p->p_pa);
    float u = log10f(rd > 1e-3f ? rd : 1e-3f) + 3.5f;
    return u < 1.9f ? 1.9f : (u > 9.9f ? 9.9f : u);
}

void gp_step(gp_plant_t *p, const gc_outputs_t *out, gc_inputs_t *in)
{
    const double h = 1e-3 / SUB;
    const double ballast = 204e3;   /* a rig part (4 x 51k); the controller's copy is a setting */

    /* watchdog: a rising or falling edge re-triggers the monostable */
    if (out->wdog_kick != p->kick_prev) {
        p->kick_prev = out->wdog_kick;
        p->wdog_left = RELAY_WDOG_S;
    }
    p->wdog_left -= 1e-3;
    int wdog_ok = p->wdog_left > 0;
    if (!wdog_ok)
        p->wdog_left = 0;

    p->relay = out->arm_en && wdog_ok && !p->loop_open;
    p->vps_on = p->relay;
    p->dump_open = (out->dump_en && wdog_ok && p->vps_on) || p->dump_stuck;

    /* chamber */
    double flow = (out->sol1 || out->sol2) ? CHAMBER_FLOW_PA_S : 0.0;
    p->p_pa += (float)((flow + LEAK_PA_S) * 1e-3);

    float ph_target = 0.0f;
    gc_sample_t smp[SUB];
    float pir_pin = gp_pirani_volts(p) / 10.0f;
    float g2 = p->p_pa / p->g2_fs_pa;
    double ctrl = out->ctrl_v;
    for (int k = 0; k < SUB; k++) {
        double target = (p->vps_on && !out->sdn_hold) ? 400.0 * ctrl * p->module_v_scale : 0.0;
        double i_src = target > p->v ? (target - p->v) / GC_R_SRC_OHM : 0.0;
        double i_load = p->v / R_BLEEDER + (p->div_open ? 0.0 : p->v / (R_DIV_TOP + R_DIV_BOT));
        if (!p->dump_open)
            i_load += p->v / R_DUMP;
        double i_gap = 0.0, va;

        if (p->conducting) {
            double vbn = gp_paschen(p->gas, p->p_pa, p->gap_mm);
            double vs = (0.7 * vbn < 300.0 ? 0.7 * vbn : 300.0) + 10.0 * p->i_gap * 1e3;
            if (p->v <= vs) {
                p->conducting = 0;
            } else {
                i_gap = (p->v - vs) / (ballast + 10e3);
            }
        }
        if (p->conducting) {
            va = p->v - i_gap * ballast;
        } else {
            double rd = R_DIV_TOP + R_DIV_BOT;
            va = p->v * rd / (ballast + rd);
            i_gap = 0.0;
            float vb = gp_paschen(p->gas, p->p_pa, p->gap_mm);
            if (va > vb && rnd(p) < 1.0 - exp(-h / 0.2))
                p->conducting = 1;
        }
        double i_ball = i_gap > 0 ? i_gap : va / (R_DIV_TOP + R_DIV_BOT);
        p->i_gap = i_gap;
        p->va = va;
        p->v += (i_src - i_load - i_ball) * h / C_OUT;
        if (p->v < 0)
            p->v = 0;

        double rdiv_ratio = 2001.0;
        double v_out = p->div_open ? 0.0 : p->v;
        smp[k].out = (float)(p->polarity * v_out / rdiv_ratio) + p->off_out + 5e-6f * gauss(p);
        smp[k].anode = (float)(p->polarity * va / rdiv_ratio) + p->off_an + 5e-6f * gauss(p);
        ph_target = (float)(0.5 * i_gap * 1e3);
        if (ph_target > 1.2f)
            ph_target = 1.2f;
        smp[k].pir = pir_pin + 20e-6f * gauss(p);
        smp[k].photo = ph_target + 50e-6f * gauss(p);
        smp[k].g2 = g2 + 20e-6f * gauss(p);
    }
    p->ph_v = ph_target;

    memset(in, 0, sizeof(*in));
    in->vin = p->vin;
    in->vps = p->vps_on ? 24.0f : 0.0f;
    in->loop_ok = !p->loop_open;
    in->wdog_ok = wdog_ok;
    in->n = p->adc_dead ? 0 : SUB;
    for (int k = 0; k < in->n; k++)
        in->s[k] = smp[k];
    p->t += 1e-3;
}
