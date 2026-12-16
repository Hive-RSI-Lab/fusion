#include <math.h>
#include <string.h>
#include "fc_plant.h"

#define ATMOSPHERE   760000.0f
#define BASE_MTORR   0.1f       /* pumped, valve closed */
#define VALVE_CRACK  0.10f      /* duty where gas starts to flow */
#define GAS_MAX      60.0f      /* mTorr/s at full duty */
#define BLEED_TAU_S  2.7f       /* 2.7 nF with 1 Gohm, pcb/HV-DESIGN.md */

static uint32_t rng_next(fc_plant_t *pl)
{
    uint32_t x = pl->rng;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    return pl->rng = x;
}

static float uniform(fc_plant_t *pl)
{
    return (float)(rng_next(pl) >> 8) / 16777216.0f;
}

static float noise(fc_plant_t *pl, float amp)
{
    return (uniform(pl) - 0.5f) * 2.0f * amp;
}

/* Knuth's method; the mean per 1 ms step is far below 1. */
static uint32_t poisson(fc_plant_t *pl, float mean)
{
    float l = expf(-mean), p = 1.0f;
    uint32_t k = 0;

    do {
        k++;
        p *= uniform(pl);
    } while (p > l && k < 100);
    return k - 1;
}

void fc_plant_init(fc_plant_t *pl, const fc_config_t *cfg, uint32_t seed)
{
    memset(pl, 0, sizeof(*pl));
    pl->rng = seed ? seed : 1;
    pl->p = ATMOSPHERE;
    pl->il_was_closed = false;
    pl->il_s = 1.0f;
    pl->cal_p1 = cfg->p1;
    pl->cal_p2 = cfg->p2;
}

static void step_pressure(fc_plant_t *pl, float dt, const fc_outputs_t *out)
{
    float gas = 0.0f;

    if (out->valve > VALVE_CRACK && !pl->gas_empty)
        gas = GAS_MAX * (out->valve - VALVE_CRACK) / (1.0f - VALVE_CRACK);
    if (out->pump_on) {
        float tau = pl->p > 1000.0f ? 5.0f : 1.5f;
        float settle = BASE_MTORR + (gas + pl->leak_mtorr_s) * tau;
        pl->p += (settle - pl->p) * (1.0f - expf(-dt / tau));
    } else {
        pl->p += (gas + pl->leak_mtorr_s + 0.01f) * dt;
    }
    if (pl->p > ATMOSPHERE)
        pl->p = ATMOSPHERE;
}

static void step_supply(fc_plant_t *pl, float dt, const fc_outputs_t *out, bool powered)
{
    /* a supply stuck on is still dead without K1: no 12 V */
    bool on = out->hv_enable || (powered && pl->supply_stuck_on && pl->kv > 1.0f);

    if (pl->arc_left > 0) {
        pl->arc_left--;
        pl->kv *= 0.3f;
        pl->ma = 28.0f;
        return;
    }
    if (out->hv_enable) {
        /* a dead monitor reads 0, so the analog loop drives to full output */
        float goal = pl->hv_mon_dead && out->set_kv > 0.0f ? FC_KV_HARD_MAX
                                                           : out->set_kv;
        pl->kv += (goal - pl->kv) * (1.0f - expf(-dt / 0.3f));
    }
    else if (!on)
        pl->kv *= expf(-dt / BLEED_TAU_S);

    /* glow discharge: current rises with voltage and pressure; a supply at
     * its current limit lets the voltage sag */
    pl->ma = 0.0f;
    if (on && pl->kv > 5.0f) {
        float g = 0.3f * powf(fminf(pl->p, 500.0f) / 10.0f, 1.5f);
        float i = g * (pl->kv - 5.0f);
        float lim = out->hv_enable ? out->lim_ma : 10.0f;
        if (g > 1e-4f && i > lim) {
            i = lim;
            pl->kv = 5.0f + lim / g;
        }
        pl->ma = i;
    }
}

void fc_plant_step(fc_plant_t *pl, float dt, const fc_outputs_t *out,
                   fc_inputs_t *in)
{
    step_pressure(pl, dt, out);

    bool arcing = pl->arc_above_kv > 0.0f && pl->kv > pl->arc_above_kv &&
                  uniform(pl) < pl->arc_rate_hz * dt;
    if (pl->arc_now > 0 || (arcing && pl->arc_left == 0)) {
        pl->arc_left = pl->arc_now > 0 ? pl->arc_now : 3;
        pl->arc_now = 0;
    }
    bool arc_step = pl->arc_left > 0;
    /* K1 pulls in with the loop closed and K1_PERMIT high; a shorted permit FET
     * pulls it in with the loop alone, a stuck K1 never pulls in. Without K1
     * the inverter has no 12 V and the HV contactor no feed: HV is off. */
    bool closed = !pl->interlock_open;
    bool k1 = closed && !pl->k1_stuck_open && (out->k1_permit || pl->k1_fet_short);
    fc_outputs_t eff = *out;
    if (!k1) {
        eff.hv_enable = false;
        eff.set_kv = 0.0f;
    }
    step_supply(pl, dt, &eff, k1);

    memset(in, 0, sizeof(*in));
    in->kv = pl->hv_mon_dead ? 0.0f : fmaxf(0.0f, pl->kv + noise(pl, 0.1f));
    in->ma = fmaxf(0.0f, pl->ma + noise(pl, 0.1f));    /* its own shunt */

    float v1 = fc_gauge_volts(&pl->cal_p1, pl->p * (1.0f + noise(pl, 0.02f)));
    float v2 = fc_gauge_volts(&pl->cal_p2, pl->p * (1.0f + noise(pl, 0.01f)));
    /* a real Pirani bottoms out near 1.9 V: it cannot read high vacuum */
    if (v1 < 1.9f)
        v1 = 1.9f;
    v1 = fminf(fmaxf(v1, 0.0f), 10.9f);
    v2 = fminf(fmaxf(v2, 0.0f), 10.9f);
    if (pl->p1_fail == FC_PG_OK)
        pl->p1_v = v1;
    if (pl->p2_fail == FC_PG_OK)
        pl->p2_v = v2;
    in->p1_v = pl->p1_fail == FC_PG_DEAD ? 0.0f
             : pl->p1_fail == FC_PG_OPEN ? 10.9f : pl->p1_v;
    in->p2_v = pl->p2_fail == FC_PG_DEAD ? 0.0f
             : pl->p2_fail == FC_PG_OPEN ? 10.9f : pl->p2_v;

    in->interlock_closed = !pl->interlock_open;
    in->fault_in = pl->fault_line || (pl->fault_on_arc && arc_step);

    /* The inverter's 12 V dies 200 ms after the loop opens and is back 300 ms
     * after it closes. Without it FAULT reads low and HV_MON and I_MON read 0. */
    if (k1 != pl->il_was_closed) {
        pl->il_was_closed = k1;
        /* a 12 V that never came up does not hold for 200 ms after K1 drops */
        pl->il_s = (!k1 && !pl->v12_up) ? 0.2f : 0.0f;
    }
    pl->il_s += dt;
    bool v12 = k1 ? pl->il_s >= 0.3f : pl->il_s < 0.2f;
    pl->v12_up = v12;
    if (!v12) {
        in->kv = 0.0f;
        in->ma = 0.0f;
        in->fault_in = true;
    }
    in->en_readback = k1 ? (!out->hv_enable && !pl->en_logic_short &&
                                !pl->jhv_unplugged)
                             : (pl->en_loop_short && v12);

    /* detectors: background always; neutrons only with gas, voltage, current */
    float n = 0.02f;
    if (!pl->h2 && pl->kv > 20.0f && pl->ma > 0.0f && out->valve > VALVE_CRACK)
        n += 3.0f * (pl->ma / 10.0f) * expf((pl->kv - 35.0f) / 5.0f) *
             fminf(pl->p, 30.0f) / 10.0f;
    pl->n_rate = n;
    in->n_pulses = poisson(pl, n * dt);

    float gm = 0.5f + 0.02f * pl->ma * fmaxf(0.0f, pl->kv - 15.0f) +
               pl->gm_extra_cps;
    in->gm_pulses = pl->gm_dead ? 0 : poisson(pl, gm * dt);
}
