#include <math.h>
#include <string.h>
#include "hp_plant.h"
#include "hc_conv.h"

#define DT          1e-3f
#define SUB         10              /* substeps per millisecond */
#define V_CELL      3.25f
#define R_FIXED     0.031f          /* ballast 12.5, leads 1.5, Q3 2, shunts 0.75,
                                     * wiring 2.5, and Q1/Q2 fully on (24 mOhm max
                                     * each, 12 together), in mOhm */
/* The board, written out on its own so a wrong scale in the firmware shows:
 * full DAC code puts 3.3 x 22.1/23.1 V on 43.2k over 1k, across 1.5 mOhm. */
#define BOARD_FULL_A_CH (3.3f * 22.1f / 23.1f / 44.2f / 0.0015f)
#define TAU_REG     2e-3f
#define SPLIT       0.005f          /* channel 1 carries 0.5 % more */
#define E_C         1e-4f           /* 1 uV/cm, in V/m */
#define T_C         92.0f
#define C_ZONE      0.02f           /* J/K */
#define H_ZONE      0.05f           /* W/K to the bath */
#define HEATER_W    2.5f
#define HEATER_SHARE 0.3f
#define C_HS        500.0f
#define WINDOW_V    10e-3f
#define OC_A        48.0f
#define OT_C        80.0f
#define WDOG_MS     50

static float rnd(hp_plant_t *pl)    /* about -1..1 */
{
    pl->rng = pl->rng * 1664525u + 1013904223u;
    return (float)(pl->rng >> 8) / 8388608.0f - 1.0f;
}

void hp_plant_init(hp_plant_t *pl, uint32_t seed)
{
    memset(pl, 0, sizeof(*pl));
    pl->l_h = 124.2e-6f;     /* sw/host/hts_host/coil.py */
    pl->rc_ohm = 0.79e-3f;
    pl->ic77_a = 70.0f;
    pl->n = 25.0f;
    pl->tape_m = 5.5f;
    pl->rn_ohm_m = 12e-3f;
    pl->zone_frac = 0.05f;
    pl->f_half = 0.528f;    /* outer half: (L_out + M) / L, coil.py */
    pl->t_bath_k = 77.3f;
    pl->vref_v = 2.5f;
    pl->ambient_c = 22.0f;
    pl->t_zone = pl->t_coil = pl->t_bath_k;
    pl->t_hs = pl->ambient_c;
    pl->latch_tripped = true;       /* the latch powers up tripped */
    pl->rng = seed ? seed : 1;
}

static float ic_at(const hp_plant_t *pl, float t)
{
    float f = (T_C - t) / (T_C - 77.0f);
    return f > 0.0f ? pl->ic77_a * f : 0.0f;
}

/* Resistive voltage of a length of tape at temperature t: the power law,
 * never more than the copper alone would give. */
static float v_res(const hp_plant_t *pl, float i, float len, float t)
{
    float ai = fabsf(i);
    float rn = pl->rn_ohm_m * len * ai;
    float ic = ic_at(pl, t);
    if (ai <= 0.0f)
        return 0.0f;
    float v = ic > 0.0f ? E_C * len * powf(ai / ic, pl->n) : rn;
    return copysignf(fminf(v, rn), i);
}

static void resistive(hp_plant_t *pl, float i)
{
    float half = pl->tape_m / 2.0f;
    float zone = pl->tape_m * pl->zone_frac;
    pl->v_res_in = v_res(pl, i, half, pl->t_coil);
    pl->v_res_out = v_res(pl, i, half - zone, pl->t_coil)
                  + v_res(pl, i, zone, pl->t_zone);
}

void hp_plant_step(hp_plant_t *pl, const hc_outputs_t *out, hc_inputs_t *in)
{
    bool closed = !pl->latch_tripped && !pl->sw_stuck_off;
    /* each channel servoes to what the DAC code means on the real divider */
    float cmd = closed ? hc_dac_code(out->i_set) / 4095.0f * BOARD_FULL_A_CH : 0.0f;
    float h = DT / SUB;
    /* The precision ADCs integrate over their conversion, so they see the
     * millisecond's average; the fast comparator sees its peak. */
    float v_sum = 0.0f, v_peak = 0.0f;

    for (int s = 0; s < SUB; s++) {
        float i_prev = pl->it;
        resistive(pl, pl->il);
        float vres = pl->v_res_in + pl->v_res_out;

        if (closed) {
            /* Each channel servoes its shunt, limited by what the cell can
             * push through the fixed resistance and the coil. */
            float c1 = pl->supply_stuck ? 1e3f : cmd * (1.0f + SPLIT);
            float c2 = pl->ch2_dead ? 0.0f : cmd * (1.0f - SPLIT);
            float room = (V_CELL - fmaxf(pl->v, 0.0f)) / R_FIXED;
            pl->i1 += (c1 - pl->i1) * h / TAU_REG;
            pl->i2 += (c2 - pl->i2) * h / TAU_REG;
            if (pl->i1 < 0.0f) pl->i1 = 0.0f;
            if (pl->i2 < 0.0f) pl->i2 = 0.0f;
            float tot = pl->i1 + pl->i2;
            if (tot > room && tot > 0.0f) {
                pl->i1 *= room / tot;
                pl->i2 *= room / tot;
            }
            /* The coil can never see more than the cell has left. */
            float t2 = pl->i1 + pl->i2;
            float vmax = V_CELL - t2 * R_FIXED;
            float tmax = pl->ni
                ? pl->il + (vmax > 0.0f ? vmax : 0.0f) / pl->rc_ohm
                : i_prev + (vmax - vres) / pl->l_h * h;
            if (t2 > tmax && t2 > 0.0f) {
                float f = (tmax > 0.0f ? tmax : 0.0f) / t2;
                pl->i1 *= f;
                pl->i2 *= f;
            }
            pl->it = pl->i1 + pl->i2;
            if (pl->ni) {
                pl->v = (pl->it - pl->il) * pl->rc_ohm;
                pl->il += (pl->v - vres) / pl->l_h * h;
            } else {
                pl->il = pl->it;
                pl->v = pl->l_h * (pl->it - i_prev) / h + vres;
            }
        } else {
            /* Open: the supply carries nothing; the coil freewheels through
             * the Schottky, or (NI) through its own turn-to-turn paths. */
            pl->i1 = pl->i2 = 0.0f;
            if (pl->ni) {
                float vd = 0.35f;
                float id = pl->il - vd / pl->rc_ohm;
                pl->it = id > 0.0f ? id : 0.0f;
                pl->v = (pl->it - pl->il) * pl->rc_ohm;
                pl->il += (pl->v - vres) / pl->l_h * h;
            } else if (pl->il > 0.0f) {
                float vd = 0.3f + 1e-3f * pl->il;
                pl->v = -vd;
                pl->il += (-vd - vres) / pl->l_h * h;
                if (pl->il < 0.0f)
                    pl->il = 0.0f;
                pl->it = pl->il;
            } else {
                pl->il = pl->it = 0.0f;
                pl->v = 0.0f;
            }
        }

        /* the heater's zone and the rest of the coil */
        float t_bath = pl->out_of_bath ? 295.0f : pl->t_bath_k;
        float zone = pl->tape_m * pl->zone_frac;
        float p_zone = fabsf(v_res(pl, pl->il, zone, pl->t_zone) * pl->il)
                     + (out->heater_on && closed ? HEATER_W * HEATER_SHARE : 0.0f);
        pl->t_zone += (p_zone - H_ZONE * (pl->t_zone - pl->t_coil)) / C_ZONE * h;
        float rate = pl->out_of_bath ? 0.05f : 1.0f;
        pl->t_coil += (t_bath - pl->t_coil) * rate * h;
        if (pl->t_zone < pl->t_coil)
            pl->t_zone = pl->t_coil;
        v_sum += pl->v;
        if (fabsf(pl->v) > fabsf(v_peak))
            v_peak = pl->v;
    }
    float v_avg = v_sum / SUB;
    resistive(pl, pl->il);
    pl->v_half = pl->f_half * (v_avg - pl->v_res_in - pl->v_res_out) + pl->v_res_out;

    /* heatsink: the two linear MOSFETs drop what the coil and the fixed
     * resistance do not */
    float i = pl->it;
    float drop = V_CELL - pl->v - i * R_FIXED;
    float p_hs = closed && i > 0.0f && drop > 0.0f ? i * drop : 0.0f;
    float r_th = 0.6f - 0.35f * fminf(fmaxf(out->fan, 0.0f), 1.0f);
    pl->t_hs += (p_hs - (pl->t_hs - pl->ambient_c) / r_th) / C_HS * DT;

    /* the latch and its trip inputs */
    if (out->wdog_kick != pl->last_kick && !pl->hang)
        pl->ms_since_kick = 0;
    else
        pl->ms_since_kick++;
    pl->last_kick = out->wdog_kick;
    bool coil = fabsf(v_peak) > WINDOW_V;
    bool oc = pl->i1 > OC_A || pl->i2 > OC_A;
    bool ot = pl->t_hs > OT_C;
    pl->cmp_coil |= coil;
    pl->cmp_oc |= oc;
    pl->cmp_ot |= ot;
    if (coil || oc || ot || pl->loop_open || out->trip_req || pl->button_trip
        || pl->ms_since_kick > WDOG_MS)
        pl->latch_tripped = true;

    in->v_full = v_avg + 2e-6f * rnd(pl);
    in->v_half = pl->v_half + 2e-6f * rnd(pl);
    in->v_fast = v_peak + 0.2e-3f * rnd(pl);
    in->i1 = pl->i1 + 0.02f * rnd(pl);
    in->i2 = pl->i2 + 0.02f * rnd(pl);
    in->hall_t = 0.230e-3f * pl->il + 0.05e-3f + 0.01e-3f * rnd(pl);
    in->t_coil_k = pl->rtd_fault ? NAN
        : pl->t_coil + 0.1f * (pl->t_zone - pl->t_coil) + 0.02f * rnd(pl);
    in->t_hs_c = pl->t_hs + 0.1f * rnd(pl);
    in->vbat = 3.30f - 0.002f * pl->it + pl->vbat_offset_v;
    in->vref = pl->vref_v + 0.0005f * rnd(pl);
    in->tripped = pl->latch_tripped;
    in->sw_on = !pl->latch_tripped && !pl->sw_stuck_off;
    in->loop_ok = !pl->loop_open;
    in->cmp_coil = pl->cmp_coil;
    in->cmp_oc = pl->cmp_oc;
    in->cmp_ot = pl->cmp_ot;
    if (pl->adc_dead)
        in->v_full = in->v_half = in->i1 = in->i2 = NAN;
}

void hp_plant_reset_button(hp_plant_t *pl, const hc_outputs_t *out)
{
    if (out->i_set != 0.0f || pl->loop_open || pl->button_trip)
        return;
    pl->latch_tripped = false;
    pl->cmp_coil = pl->cmp_oc = pl->cmp_ot = false;
    pl->ms_since_kick = 0;
}
