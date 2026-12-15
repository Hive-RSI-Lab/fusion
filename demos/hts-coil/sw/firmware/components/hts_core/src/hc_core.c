#include <math.h>
#include <string.h>
#include "hc_core.h"

#define DT          0.001f      /* the tick */
#define LP_ALPHA    0.2f        /* 5 ms smoothing on every precision reading */
#define D_SPAN      10          /* dI/dt over 10 ms ... */
#define D_LAG       5           /* ... centred 5 ms back, so the voltages are read there too */
#define KICK_MS     10
#define I_ZERO_A    1.0f        /* below this the coil counts as empty */
#define DUMP_MS     1000        /* after a trip the coil empties through the diode (or, NI,
                                 * its own turns) where the shunts cannot see it */
#define CAL_A       10.0f
#define CAL_APS     10.0f
#define CAL_MIN_DIDT 3.0f

static const char *const STATE_NAMES[] = { "SAFE", "ARMED", "RAMP", "HOLD", "TRIP" };
static const char *const FAULT_NAMES[HC_F_COUNT] = {
    "none", "reboot", "operator", "host_lost",
    "hw_coil", "hw_oc", "hw_ot", "loop_open", "hw_latch",
    "oc", "ot", "quench_bridge", "quench_comp",
    "track", "imbalance", "vbat", "vref", "coil_warm",
    "rtd", "switch", "adc",
};
static const char *const TEST_NAMES[] = { "none", "stair", "step", "heater", "cal" };

const char *hc_state_name(hc_state_t s)
{
    return (unsigned)s < 5 ? STATE_NAMES[s] : "?";
}

const char *hc_fault_name(hc_fault_t f)
{
    return (unsigned)f < HC_F_COUNT ? FAULT_NAMES[f] : "?";
}

const char *hc_test_name(hc_test_t t)
{
    return (unsigned)t < 5 ? TEST_NAMES[t] : "?";
}

hc_config_t hc_config_default(void)
{
    hc_config_t c = {
        .l_h = 124.2e-6f, .k_bridge = 1.894f, .tau_s = 0.0f,
        .i_max_a = 90.0f, .i_ch_trip_a = 46.5f,
        .ramp_aps = 5.0f, .ramp_max_aps = 20.0f, .accel_aps2 = 200.0f,
        .track_a = 5.0f, .track_ms = 300, .imbalance_a = 5.0f,
        .vq_trip_v = 2.0e-3f, .vq_hold_ms = 10,
        .v_crit_v = 0.55e-3f, .stair_stop = 1.5f, .stair_hold_ms = 2000,
        .heater_max_ms = 2000, .heater_max_a = 80.0f, .burst_max_ms = 5000,
        .step_max_a = 20.0f,
        .host_timeout_ms = 3000,
        .t_hs_trip_c = 70.0f, .t_hs_arm_c = 50.0f, .t_coil_max_k = 85.0f,
        .vbat_trip_v = 2.8f, .vbat_arm_v = 3.0f,
        .vref_lo_v = 2.45f, .vref_hi_v = 2.55f,
        .hall_t_per_a = 0.230e-3f,
    };
    return c;
}

static bool energised(const hc_t *c)
{
    return c->state == HC_ARMED || c->state == HC_RAMP || c->state == HC_HOLD;
}

static void end_test(hc_t *c, const char *why)
{
    if (c->test == HC_T_NONE)
        return;
    c->test = HC_T_NONE;
    c->test_end = why;
    c->heater_until = c->now;
    c->rate_lim = c->cfg.ramp_aps;
}

static void trip(hc_t *c, hc_fault_t f)
{
    end_test(c, "trip");
    c->state = HC_TRIP;
    c->fault = f;
    c->trip_at = c->now;
    c->target = c->i_cmd = c->rate = 0.0f;
}

void hc_init(hc_t *c, const hc_config_t *cfg, bool abnormal, uint32_t now)
{
    memset(c, 0, sizeof(*c));
    c->cfg = *cfg;
    c->now = c->last_host = c->kick_next = now;
    c->rate_lim = cfg->ramp_aps;
    c->test_end = "";
    c->state = HC_SAFE;
    if (abnormal)
        trip(c, HC_F_REBOOT);
}

bool hc_bursting(const hc_t *c)
{
    return (int32_t)(c->burst_until - c->now) > 0;
}

/* Filters, dI/dt of the inductive branch, and the two detector voltages. */
static void measure(hc_t *c)
{
    const hc_inputs_t *in = &c->in;

    /* A missing reading holds the filters where they were rather than
     * poisoning them with NaN; check_limits and arm see adc_ok. */
    c->adc_ok = isfinite(in->i1) && isfinite(in->i2)
             && isfinite(in->v_full) && isfinite(in->v_half);
    if (!c->adc_ok) {
        c->i_meas = NAN;    /* unknown: reset refuses, the fan runs */
        return;
    }
    c->i_meas = in->i1 + in->i2;
    if (!c->primed) {
        c->i_lp = c->il_lp = c->i_meas;
        c->vf_lp = in->v_full;
        c->vh_lp = in->v_half;
        for (int i = 0; i < HC_HIST; i++) {
            c->il_hist[i] = c->il_lp;
            c->vf_hist[i] = c->vf_lp;
            c->vh_hist[i] = c->vh_lp;
        }
        for (int i = 0; i < HC_BOX; i++) {
            c->vf_box[i] = in->v_full;
            c->vh_box[i] = in->v_half;
        }
        c->primed = true;
    }
    c->i_lp += LP_ALPHA * (c->i_meas - c->i_lp);
    c->vf_lp += LP_ALPHA * (in->v_full - c->vf_lp);
    c->vh_lp += LP_ALPHA * (in->v_half - c->vh_lp);
    c->bidx = (c->bidx + 1) % HC_BOX;
    c->vf_box[c->bidx] = in->v_full;
    c->vh_box[c->bidx] = in->v_half;
    /* An NI coil is L in parallel with its turn-to-turn resistance: the
     * current in L follows the terminal current with delay tau. */
    if (c->cfg.tau_s > DT)
        c->il_lp += (c->i_lp - c->il_lp) * (DT / c->cfg.tau_s);
    else
        c->il_lp = c->i_lp;

    c->hidx = (c->hidx + 1) % HC_HIST;
    c->il_hist[c->hidx] = c->il_lp;
    c->vf_hist[c->hidx] = c->vf_lp;
    c->vh_hist[c->hidx] = c->vh_lp;

    unsigned back = (c->hidx + HC_HIST - D_SPAN) % HC_HIST;
    unsigned mid = (c->hidx + HC_HIST - D_LAG) % HC_HIST;
    c->didt = (c->il_hist[c->hidx] - c->il_hist[back]) / (D_SPAN * DT);
    c->vc = c->vf_hist[mid] - c->cfg.l_h * c->didt;
    c->vb = c->vf_hist[mid] - c->cfg.k_bridge * c->vh_hist[mid];
}

static bool held(uint32_t *ms, bool over, uint32_t hold)
{
    *ms = over ? *ms + 1 : 0;
    return *ms >= hold;
}

/* The first limit broken while energised, or HC_F_NONE. */
static hc_fault_t check_limits(hc_t *c)
{
    const hc_inputs_t *in = &c->in;
    const hc_config_t *k = &c->cfg;

    if (in->tripped) {
        /* The comparator flags are sticky (captured on their edge). Once the
         * circuit opens, the dump through the diode always crosses the coil
         * window, so the coil flag is read last. */
        if (in->cmp_oc)
            return HC_F_HW_OC;
        if (in->cmp_ot)
            return HC_F_HW_OT;
        if (!in->loop_ok)
            return HC_F_LOOP_OPEN;
        if (in->cmp_coil)
            return HC_F_HW_COIL;
        return HC_F_HW_LATCH;   /* watchdog, the TRIP button, or a glitch */
    }
    if (!in->loop_ok)
        return HC_F_LOOP_OPEN;
    if (!c->adc_ok)
        return HC_F_ADC;    /* blind: no current or quench check can run */
    if (!in->sw_on)
        return HC_F_SWITCH;
    if (in->i1 > k->i_ch_trip_a || in->i2 > k->i_ch_trip_a)
        return HC_F_OC;
    if (!(in->t_hs_c < k->t_hs_trip_c))
        return HC_F_OT;
    if (!(in->vbat > k->vbat_trip_v))
        return HC_F_VBAT;
    if (!(in->vref > k->vref_lo_v && in->vref < k->vref_hi_v))
        return HC_F_VREF;
    if (isnan(in->t_coil_k))
        return HC_F_RTD;
    if (in->t_coil_k > k->t_coil_max_k)
        return HC_F_COIL_WARM;

    /* A quench shows as resistive voltage. The bridge sees it in either half
     * (so either sign); the compensated voltage sees it as positive only. */
    bool qb = held(&c->vb_ms, fabsf(c->vb) > k->vq_trip_v, k->vq_hold_ms);
    /* The step test measures tau and cal measures L, and until each is known
     * a wrong value reads as resistance: the compensated check sits both out
     * and the bridge and the hardware window guard alone (cal stays at 10 A,
     * the step test at most 20 A away from a held current). */
    bool comp = c->test != HC_T_STEP && c->test != HC_T_CAL;
    bool qc = held(&c->vc_ms, comp && c->vc > k->vq_trip_v, k->vq_hold_ms);
    if (qb)
        return HC_F_QUENCH_BRIDGE;
    if (qc)
        return HC_F_QUENCH_COMP;

    if (held(&c->track_ms, fabsf(c->i_lp - c->i_cmd) > k->track_a, k->track_ms))
        return HC_F_TRACK;
    if (held(&c->imb_ms, fabsf(in->i1 - in->i2) > k->imbalance_a, k->track_ms))
        return HC_F_IMBALANCE;
    if ((c->i_cmd > 0.0f || c->i_meas > I_ZERO_A)
        && c->now - c->last_host > k->host_timeout_ms)
        return HC_F_HOST_LOST;
    return HC_F_NONE;
}

static void emit_point(hc_t *c, int n, float i, float v, float vb)
{
    c->pt = (hc_point_t){ .n = n, .i = i, .v = v, .vb = vb,
                          .l_h = c->cfg.l_h, .k = c->cfg.k_bridge };
    c->pt_new = true;
}

static void finish_staircase(hc_t *c, const char *why)
{
    end_test(c, why);
    c->target = 0.0f;
}

static void run_staircase(hc_t *c)
{
    const hc_config_t *k = &c->cfg;

    if (!c->st_holding) {
        if (c->state == HC_HOLD && c->i_cmd == c->st_level) {
            c->st_holding = true;
            c->st_t0 = c->now;
            c->st_sv = c->st_si = c->st_sb = 0.0;
            c->st_cnt = 0;
        }
        return;
    }
    uint32_t el = c->now - c->st_t0;
    if (el >= c->st_hold / 2) {     /* the second half: dI/dt has settled */
        c->st_sv += c->vf_lp;
        c->st_si += c->i_lp;
        c->st_sb += c->vb;
        c->st_cnt++;
    }
    if (el < c->st_hold)
        return;
    float v = (float)(c->st_sv / c->st_cnt);
    emit_point(c, c->st_n++, (float)(c->st_si / c->st_cnt), v,
               (float)(c->st_sb / c->st_cnt));
    if (v > k->stair_stop * k->v_crit_v) {
        finish_staircase(c, "v_crit");
    } else if (c->st_level + c->st_step > c->st_max + 1e-3f) {
        finish_staircase(c, "max");
    } else {
        c->st_level += c->st_step;
        c->target = c->st_level;
        c->st_holding = false;
    }
}

static void run_cal(hc_t *c)
{
    if (fabsf(c->didt) > CAL_MIN_DIDT) {
        unsigned mid = (c->hidx + HC_HIST - D_LAG) % HC_HIST;
        double vf = c->vf_hist[mid], vh = c->vh_hist[mid], d = c->didt;
        c->cal_dd += d * d;
        c->cal_vd += vf * d;
        c->cal_fh += vf * vh;
        c->cal_hh += vh * vh;
        c->cal_cnt++;
    }
    switch (c->cal_phase) {
    case 0:
        if (c->state == HC_HOLD) {
            c->cal_phase = 1;
            c->st_t0 = c->now;
        }
        break;
    case 1:
        if (c->now - c->st_t0 >= 300) {
            c->cal_phase = 2;
            c->target = 0.0f;
        }
        break;
    default:
        if (c->state != HC_ARMED)
            break;
        float l = c->cal_dd > 0 ? (float)(c->cal_vd / c->cal_dd) : 0.0f;
        float kb = c->cal_hh > 0 ? (float)(c->cal_fh / c->cal_hh) : 0.0f;
        if (c->cal_cnt < 200 || l < 50e-6f || l > 500e-6f || kb < 1.0f || kb > 4.0f) {
            end_test(c, "cal_failed");
            break;
        }
        c->cfg.l_h = l;
        c->cfg.k_bridge = kb;
        emit_point(c, -1, 0.0f, 0.0f, 0.0f);
        end_test(c, "done");
        break;
    }
}

static void run_test(hc_t *c)
{
    switch (c->test) {
    case HC_T_STAIR:
        run_staircase(c);
        break;
    case HC_T_STEP:
    case HC_T_HEATER:
        if (!hc_bursting(c))
            end_test(c, "done");
        break;
    case HC_T_CAL:
        run_cal(c);
        break;
    default:
        break;
    }
}

/* Move i_cmd toward target with a rate limit and an acceleration limit, so
 * dI/dt never jumps and L dI/dt never spikes the detectors. */
static void profile(hc_t *c)
{
    float acc = c->cfg.accel_aps2 * DT;
    float err = c->target - c->i_cmd;

    if (fabsf(err) < 0.002f && fabsf(c->rate) <= acc) {
        c->i_cmd = c->target;
        c->rate = 0.0f;
        return;
    }
    float stop = sqrtf(2.0f * c->cfg.accel_aps2 * fabsf(err));
    float want = copysignf(fminf(c->rate_lim, stop), err);
    if (want > c->rate + acc)
        want = c->rate + acc;
    if (want < c->rate - acc)
        want = c->rate - acc;
    c->rate = want;
    c->i_cmd += c->rate * DT;
    if (c->i_cmd < 0.0f) {
        c->i_cmd = 0.0f;
        c->rate = 0.0f;
    }
}

static void outputs(hc_t *c, hc_outputs_t *out)
{
    bool on = energised(c);

    out->i_set = on ? c->i_cmd : 0.0f;
    out->trip_req = c->state == HC_TRIP;
    out->heater_on = on && c->test == HC_T_HEATER
        && (int32_t)(c->heater_until - c->now) > 0;
    if ((int32_t)(c->now - c->kick_next) >= 0) {
        c->kick = !c->kick;
        c->kick_next = c->now + KICK_MS;
    }
    out->wdog_kick = c->kick;
    float t = c->in.t_hs_c;
    float fan = isnan(t) ? 1.0f : fminf(fmaxf((t - 25.0f) / 25.0f, 0.3f), 1.0f);
    out->fan = (on || !(c->i_meas <= I_ZERO_A) || !(t < 35.0f)) ? fan : 0.0f;
    c->out = *out;
}

void hc_step(hc_t *c, uint32_t now, const hc_inputs_t *in, hc_outputs_t *out)
{
    c->now = now;
    c->in = *in;
    measure(c);

    if (energised(c)) {
        hc_fault_t f = check_limits(c);
        if (f != HC_F_NONE)
            trip(c, f);
    }
    if (energised(c)) {
        run_test(c);
        profile(c);
        if (c->i_cmd == c->target && c->rate == 0.0f)
            c->state = c->target > 0.0f ? HC_HOLD : HC_ARMED;
        else
            c->state = HC_RAMP;
    }
    outputs(c, out);
}

static const char *arm(hc_t *c)
{
    const hc_inputs_t *in = &c->in;
    const hc_config_t *k = &c->cfg;

    if (c->state != HC_SAFE)
        return c->state == HC_TRIP ? "tripped: send reset" : "already armed";
    if (in->tripped)
        return "latch tripped: press RESET on the board";
    if (!in->loop_ok)
        return "key or lid loop open";
    if (!in->sw_on)
        return "series switch reads off";
    if (!c->adc_ok)
        return "precision ADC not reading";
    if (!(in->vref > k->vref_lo_v && in->vref < k->vref_hi_v))
        return "reference out of range";
    if (isnan(in->t_coil_k))
        return "coil thermometer fault";
    if (in->t_coil_k > k->t_coil_max_k)
        return "coil not in liquid nitrogen";
    if (!(in->t_hs_c < k->t_hs_arm_c))
        return "heatsink hot";
    if (!(in->vbat > k->vbat_arm_v))
        return "cell low";
    if (fabsf(c->i_meas) > I_ZERO_A)
        return "current flowing";
    c->state = HC_ARMED;
    c->fault = HC_F_NONE;
    c->target = c->i_cmd = c->rate = 0.0f;
    c->rate_lim = k->ramp_aps;
    c->vb_ms = c->vc_ms = c->track_ms = c->imb_ms = 0;
    c->test_end = "";
    return NULL;
}

static const char *settled(const hc_t *c)
{
    if (!energised(c))
        return "not armed";
    if (c->test != HC_T_NONE)
        return "a test is running: stop first";
    return NULL;
}

static const char *cal(hc_t *c, const hc_cmd_t *m)
{
    hc_config_t *k = &c->cfg;

    if (m->has) {
        if (c->test != HC_T_NONE || c->state == HC_RAMP)
            return "busy";
        if ((m->has & HC_K_K) && !(m->k >= 1.0f && m->k <= 4.0f))
            return "k out of range 1..4";
        if ((m->has & HC_K_LUH) && !(m->l_uh >= 50.0f && m->l_uh <= 500.0f))
            return "l_uh out of range 50..500";
        if ((m->has & HC_K_TAUMS) && !(m->tau_ms >= 0.0f && m->tau_ms <= 2000.0f))
            return "tau_ms out of range 0..2000";
        if (m->has & HC_K_K)
            k->k_bridge = m->k;
        if (m->has & HC_K_LUH)
            k->l_h = m->l_uh * 1e-6f;
        if (m->has & HC_K_TAUMS) {
            k->tau_s = m->tau_ms * 1e-3f;
            c->il_lp = c->i_lp;
        }
        return NULL;
    }
    const char *e = settled(c);
    if (e)
        return e;
    if (c->state != HC_ARMED)
        return "cal starts from zero current";
    c->test = HC_T_CAL;
    c->cal_phase = 0;
    c->cal_dd = c->cal_vd = c->cal_fh = c->cal_hh = 0.0;
    c->cal_cnt = 0;
    c->target = fminf(CAL_A, k->i_max_a);
    c->rate_lim = fminf(CAL_APS, k->ramp_max_aps);
    return NULL;
}

const char *hc_command(hc_t *c, const hc_cmd_t *m, uint32_t now)
{
    const hc_config_t *k = &c->cfg;
    const char *e;

    c->now = now;
    c->last_host = now;
    switch (m->type) {
    case HC_CMD_PING:
    case HC_CMD_STATUS:
        return NULL;
    case HC_CMD_ARM:
        return arm(c);
    case HC_CMD_DISARM:
        if (c->state == HC_SAFE)
            return NULL;
        if (c->state != HC_ARMED)
            return c->state == HC_TRIP ? "tripped: send reset" : "ramp to zero first";
        c->state = HC_SAFE;
        return NULL;
    case HC_CMD_SET:
    case HC_CMD_RAMP:
        if ((e = settled(c)))
            return e;
        if (!(m->a >= 0.0f && m->a <= k->i_max_a))
            return "current out of range";
        if ((m->has & HC_K_APS) && !(m->aps > 0.0f && m->aps <= k->ramp_max_aps))
            return "rate out of range";
        c->target = m->a;
        c->rate_lim = (m->has & HC_K_APS) ? m->aps : k->ramp_aps;
        return NULL;
    case HC_CMD_STOP:
        if (!energised(c))
            return NULL;
        end_test(c, "stopped");
        c->target = 0.0f;
        c->rate_lim = k->ramp_aps;
        return NULL;
    case HC_CMD_STAIRCASE:
        if ((e = settled(c)))
            return e;
        if (c->state == HC_RAMP)
            return "wait for the ramp to finish";
        if (!(m->step > 0.0f && m->step <= 20.0f))
            return "step out of range 0..20 A";
        if (!(m->a > c->i_cmd && m->a <= k->i_max_a))
            return "top current out of range";
        if ((m->has & HC_K_MS) && !(m->ms >= 200.0f && m->ms <= 60000.0f))
            return "hold out of range 200..60000 ms";
        c->test = HC_T_STAIR;
        c->st_step = m->step;
        c->st_max = m->a;
        c->st_hold = (m->has & HC_K_MS) ? (uint32_t)m->ms : k->stair_hold_ms;
        c->st_level = fminf(c->i_cmd + m->step, m->a);
        c->st_holding = false;
        c->st_n = 0;
        c->target = c->st_level;
        c->rate_lim = k->ramp_aps;
        return NULL;
    case HC_CMD_STEP: {
        if ((e = settled(c)))
            return e;
        if (c->state == HC_RAMP)
            return "wait for the ramp to finish";
        float d = fabsf(m->a - c->i_cmd);
        if (!(m->a >= 0.0f && m->a <= k->i_max_a))
            return "current out of range";
        if (!(d > 0.0f && d <= k->step_max_a))
            return "step size out of range";
        float hold = (m->has & HC_K_MS) ? m->ms : 1000.0f;
        if (!(hold >= 0.0f))
            return "bad hold";
        float span = d / k->ramp_max_aps * 1000.0f + 200.0f + hold;
        if (span > (float)k->burst_max_ms)
            return "too long for one burst";
        c->test = HC_T_STEP;
        c->target = m->a;
        c->rate_lim = k->ramp_max_aps;
        c->burst_until = now + (uint32_t)span;
        return NULL;
    }
    case HC_CMD_HEATER:
        if ((e = settled(c)))
            return e;
        if (c->state != HC_HOLD)
            return "hold a current first";
        if (c->i_cmd > k->heater_max_a)
            return "current above the heater test limit";
        if (!(m->ms > 0.0f && m->ms <= (float)k->heater_max_ms))
            return "pulse out of range";
        c->test = HC_T_HEATER;
        c->heater_until = now + (uint32_t)m->ms;
        c->burst_until = now + (uint32_t)m->ms + 2000;
        return NULL;
    case HC_CMD_TRIP:
        if (c->state != HC_TRIP)
            trip(c, HC_F_OPERATOR);
        return NULL;
    case HC_CMD_RESET:
        if (c->state != HC_TRIP)
            return "not tripped";
        if (!c->in.tripped)
            return "latch does not read tripped: check the board";
        if (!c->adc_ok)
            return "precision ADC not reading: current unknown";
        if (fabsf(c->i_meas) > I_ZERO_A || now - c->trip_at < DUMP_MS)
            return "current still flowing";
        c->state = HC_SAFE;
        c->fault = HC_F_NONE;
        return NULL;
    case HC_CMD_CAL:
        return cal(c, m);
    default:
        return "unknown cmd";
    }
}
