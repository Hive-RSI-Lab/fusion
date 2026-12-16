#include <math.h>
#include <string.h>
#include "pc_core.h"

enum { PH_IDLE, PH_PARK, PH_STEP, PH_RETURN };

static const char *const STATE_NAMES[] = { "SAFE", "READY", "SWEEP", "TRIP" };
static const char *const FAULT_NAMES[PC_F_COUNT] = {
    "none", "operator", "overcurrent", "probe_hv", "rail", "driver", "lid",
    "host_lost", "adc_stall", "reboot",
};

const char *pc_state_name(pc_state_t s) { return (unsigned)s < 4 ? STATE_NAMES[s] : "?"; }
const char *pc_fault_name(pc_fault_t f) { return (unsigned)f < PC_F_COUNT ? FAULT_NAMES[f] : "?"; }

uint16_t pc_dac_code(float v)
{
    float d;

    if (!(v >= PC_SET_V_MIN))       /* NaN too */
        v = PC_SET_V_MIN;
    if (v > PC_SET_V_MAX)
        v = PC_SET_V_MAX;
    d = (v - PC_DRV_OFFSET_V) / PC_DRV_GAIN;
    if (d < PC_DAC_MIN_V)
        d = PC_DAC_MIN_V;
    return (uint16_t)lroundf(d / PC_DAC_FS_V * PC_DAC_FULL);
}

float pc_dac_volts(uint16_t code)
{
    return PC_DRV_OFFSET_V + PC_DRV_GAIN * PC_DAC_FS_V * (float)code / PC_DAC_FULL;
}

pc_config_t pc_config_default(void)
{
    pc_config_t g = {
        .i_trip_a = PC_I_TRIP_A, .i_trip_ms = PC_I_TRIP_MS,
        .vp_lo = PC_VP_LO, .vp_hi = PC_VP_HI,
        .rail_lo = PC_RAIL_LO, .rail_hi = PC_RAIL_HI,
        .host_lost_ms = PC_HOST_LOST_MS, .host_idle_ms = PC_HOST_IDLE_MS,
        .adc_stall_ms = PC_ADC_STALL_MS,
    };
    return g;
}

static void push_event(pc_t *c, pc_event_type_t type, pc_fault_t f, bool pass, float mi, float mv)
{
    if (c->ev_n == PC_EVQ) {        /* full: the oldest goes */
        c->ev_head = (c->ev_head + 1) % PC_EVQ;
        c->ev_n--;
    }
    pc_event_t *e = &c->ev[(c->ev_head + c->ev_n++) % PC_EVQ];
    e->type = type;
    e->t = c->now;
    e->fault = f;
    e->pass = pass;
    e->max_i_a = mi;
    e->max_dv = mv;
    e->off_a = c->cal.ilo_off_a;
    e->leak_s = c->cal.leak_s;
}

bool pc_event_pop(pc_t *c, pc_event_t *ev)
{
    if (!c->ev_n)
        return false;
    *ev = c->ev[c->ev_head];
    c->ev_head = (c->ev_head + 1) % PC_EVQ;
    c->ev_n--;
    return true;
}

static void to_safe_idle(pc_t *c)
{
    c->pending_ready = false;
    c->testing = false;
    c->phase = PH_IDLE;
    c->v_set = 0.0f;
    c->oc_ms = c->rail_bad_ms = c->flag_bad_ms = 0;
}

static void trip(pc_t *c, pc_fault_t f)
{
    if (c->state == PC_TRIP)
        return;
    to_safe_idle(c);
    c->state = PC_TRIP;
    c->fault = f;
    c->selftest_ok = false;
    push_event(c, PC_EV_TRIP, f, false, 0, 0);
}

void pc_init(pc_t *c, const pc_config_t *cfg, bool abnormal, uint32_t now)
{
    memset(c, 0, sizeof(*c));
    c->cfg = *cfg;
    c->cal.ihi_gain = c->cal.ilo_gain = c->cal.vp_gain = 1.0f;
    c->cal.leak_s = PC_DIV_S;
    c->cal.ilo_off_a = c->cal.ihi_off_a = -PC_DIV_S * PC_VMID_V;
    c->vstart = PC_SWEEP_VSTART;
    c->vstop = PC_SWEEP_VSTOP;
    c->steps = PC_SWEEP_STEPS;
    c->dwell = PC_SWEEP_DWELL_MS;
    c->n_runs = PC_SWEEP_N;
    c->park_v = PC_PARK_V_DEFAULT;
    c->now = now;
    c->t_host = now;
    c->t_adc = now;
    /* clear whatever the comparator latched before the firmware ran */
    c->clr_until = now + PC_CLR_MS;
    c->hw_grace_until = c->clr_until + PC_CLR_GRACE_MS;
    c->state = PC_SAFE;
    if (abnormal) {
        c->state = PC_TRIP;
        c->fault = PC_F_REBOOT;
    }
}

static float step_v(const pc_t *c, int k)
{
    return c->rv0 + (c->rv1 - c->rv0) * (float)k / (float)c->rsteps;
}

/* The highest voltage the driver reaches on the 24 V input it has now. */
static float v_top(const pc_t *c)
{
    if (c->in.v24 >= PC_V24_FULL)
        return PC_SET_V_MAX;
    return fminf(PC_SET_V_MAX_LOW24, c->in.v24 - PC_V24_HEADROOM_V);
}

static void begin_sweep(pc_t *c, bool testing)
{
    c->testing = testing;
    c->rv0 = testing ? PC_SET_V_MIN : c->vstart;
    c->rv1 = fminf(testing ? PC_SET_V_MAX : c->vstop, v_top(c));
    c->rsteps = testing ? PC_ST_STEPS : c->steps;
    c->rdwell = testing ? PC_SWEEP_DWELL_MS : c->dwell;
    c->rn = testing ? 1 : c->n_runs;
    c->run = 0;
    c->k = 0;
    c->tk = 0;
    c->phase = PH_PARK;
    c->v_set = c->rv0;
    c->t_start = c->now;
    c->st_max_dv = 0.0f;
    c->st_clip = false;
    memset(c->acc_hi, 0, sizeof(c->acc_hi));
    memset(c->acc_vp, 0, sizeof(c->acc_vp));
    memset(c->acc_i, 0, sizeof(c->acc_i));
    memset(c->acc_n, 0, sizeof(c->acc_n));
    memset(c->acc_h, 0, sizeof(c->acc_h));
    memset(c->acc_x, 0, sizeof(c->acc_x));
    c->state = PC_SWEEP;
}

/* The sample in this tick's input covers the millisecond before it, so it
 * belongs to the step that was set one tick earlier. */
static void harvest(pc_t *c, int k)
{
    const pc_inputs_t *in = &c->in;
    float i;

    if (in->adc_n <= 0)
        return;
    /* the choice is on the raw channel: that is what clips */
    if (fabsf(c->hold_lo) < PC_LOW_CLAMP_FRAC * PC_I_LOW_FS_A) {
        i = in->i_low_a;
    } else {
        i = in->i_high_a;
        c->acc_h[k]++;
        if (fabsf(c->hold_hi) >= PC_I_OVER_A)
            c->acc_x[k]++;
    }
    if (c->testing) {
        i = c->g_lo;
        c->acc_hi[k] += c->g_hi;
        c->st_clip |= c->acc_h[k] != 0;
    }
    c->acc_vp[k] += in->v_probe;
    c->acc_i[k] += i;
    c->acc_n[k]++;
    if (c->testing) {
        float dv = fabsf(in->v_probe - step_v(c, k));
        if (dv > c->st_max_dv)
            c->st_max_dv = dv;
    }
}

/* Fit LOW = off + leak * VPROBE to the open-probe sweep, judge it, and keep it
 * if it is good. Returns the worst distance from the line. */
static bool fit_open_probe(pc_t *c, float *worst)
{
    double sx = 0, sy = 0, sxx = 0, sxy = 0, sh = 0;
    int n = 0, np = c->rsteps + 1;

    *worst = 0.0f;
    for (int k = 0; k < np; k++) {
        if (!c->acc_n[k])
            continue;
        double x = c->acc_vp[k] / c->acc_n[k], y = c->acc_i[k] / c->acc_n[k];
        sx += x; sy += y; sxx += x * x; sxy += x * y;
        sh += c->acc_hi[k] / c->acc_n[k];
        n++;
    }
    double den = n * sxx - sx * sx;
    if (n < np / 2 || !(den > 1.0)) {
        *worst = INFINITY;
        return false;
    }
    double leak = (n * sxy - sx * sy) / den;
    double off = (sy - leak * sx) / n;
    double off_hi = (sh - leak * sx) / n;
    for (int k = 0; k < np; k++) {
        if (!c->acc_n[k])
            continue;
        float d = fabsf(c->acc_i[k] / c->acc_n[k] - (float)(off + leak * (c->acc_vp[k] / c->acc_n[k])));
        if (d > *worst)
            *worst = d;
    }
    if (!(*worst < PC_ST_I_MAX_A) || fabs(leak - PC_DIV_S) > PC_ST_SLOPE_TOL_S ||
        fabs(off) > PC_ST_OFF_MAX_A || fabs(off_hi) > PC_ST_OFF_HI_MAX_A || c->st_clip) {
        /* report the line that failed, then put the old one back */
        pc_cal_t was = c->cal;
        c->cal.leak_s = (float)leak;
        c->cal.ilo_off_a = (float)off;
        push_event(c, PC_EV_SELFTEST, PC_F_NONE, false, *worst, c->st_max_dv);
        c->cal = was;
        return false;
    }
    c->cal.leak_s = (float)leak;
    c->cal.ilo_off_a = (float)off;
    c->cal.ihi_off_a = (float)off_hi;
    return true;
}

static void finish_all(pc_t *c)
{
    pc_sweep_t *r = &c->res;
    int n = c->rsteps + 1;

    if (c->testing) {
        float worst;
        c->selftest_ok = false;
        if (!fit_open_probe(c, &worst))
            return;
        c->selftest_ok = c->st_max_dv <= PC_ST_V_TOL;
        push_event(c, PC_EV_SELFTEST, PC_F_NONE, c->selftest_ok, worst, c->st_max_dv);
        return;
    }
    r->seq++;
    r->t_ms = c->t_start;
    r->z_mm = c->z_mm;
    r->vstart = c->rv0;
    r->vstop = c->rv1;
    r->n_points = n;
    r->n_runs = c->rn;
    for (int k = 0; k < n; k++) {
        r->v[k] = step_v(c, k);
        if (c->acc_n[k]) {
            r->vp[k] = c->acc_vp[k] / c->acc_n[k];
            r->i[k] = c->acc_i[k] / c->acc_n[k];
            r->rng[k] = c->acc_x[k] ? 'X' : c->acc_h[k] ? 'H' : 'L';
        } else {
            r->vp[k] = NAN;
            r->i[k] = NAN;
            r->rng[k] = '?';
        }
    }
    r->rng[n] = '\0';
}

static void sweep_tick(pc_t *c)
{
    switch (c->phase) {
    case PH_PARK:
        c->v_set = c->rv0;
        if (++c->tk >= PC_PARK_MS) {
            c->phase = PH_STEP;
            c->tk = 0;
            c->k = 0;
        }
        break;
    case PH_STEP:
        if (c->tk == 0) {
            if (c->k > 0)
                harvest(c, c->k - 1);
            if (c->k > c->rsteps) {
                if (++c->run < c->rn) {
                    c->phase = PH_PARK;
                    c->tk = 0;
                    c->v_set = c->rv0;
                } else {
                    finish_all(c);
                    c->phase = PH_RETURN;
                    c->tk = 0;
                    c->v_set = c->testing ? 0.0f : c->park_v;
                }
                break;
            }
            c->v_set = step_v(c, c->k);
        }
        if (++c->tk >= c->rdwell) {
            c->tk = 0;
            c->k++;
        }
        break;
    default:    /* PH_RETURN: back to park (0 V after the self-test) */
        c->v_set = c->testing ? 0.0f : c->park_v;
        if (++c->tk >= PC_PARK_MS) {
            c->phase = PH_IDLE;
            c->testing = false;
            c->state = PC_READY;
        }
        break;
    }
}

static bool neg_on(const pc_t *c)
{
    return c->state == PC_READY || c->state == PC_SWEEP ||
           (c->state == PC_SAFE && c->pending_ready);
}

static bool drv_on(const pc_t *c)
{
    return c->state == PC_READY || c->state == PC_SWEEP;
}

/* Limits act on the readings as the board gave them, not on calibrated ones. */
static void check_limits(pc_t *c, const pc_inputs_t *in, uint32_t now)
{
    const pc_config_t *g = &c->cfg;

    if (in->v_probe < g->vp_lo || in->v_probe > g->vp_hi ||
        (!in->hwtrip_ok && (int32_t)(now - c->hw_grace_until) >= 0)) {
        trip(c, PC_F_PROBE_HV);
        return;
    }
    if (drv_on(c) && fabsf(in->i_high_a) > g->i_trip_a) {
        if (++c->oc_ms >= (int)g->i_trip_ms) {
            trip(c, PC_F_OVERCURRENT);
            return;
        }
    } else {
        c->oc_ms = 0;
    }
    if (neg_on(c)) {
        bool ok = in->v_neg >= g->rail_lo && in->v_neg <= g->rail_hi;
        if (ok) {
            if (!c->rail_ok_seen) {
                c->rail_ok_seen = true;
                c->rail_ok_since = now;
            }
            c->rail_bad_ms = 0;
        } else {
            c->rail_ok_seen = false;
            c->rail_bad_ms++;
        }
        if (drv_on(c) && c->rail_bad_ms >= PC_RAIL_DEBOUNCE_MS) {
            trip(c, PC_F_RAIL);
            return;
        }
        if (!in->loop_ok) {
            trip(c, PC_F_LID);
            return;
        }
    } else {
        c->rail_ok_seen = false;
        c->rail_bad_ms = 0;
    }
    if (drv_on(c) && now - c->drv_since >= 5 && !in->drv_flag_ok) {
        if (++c->flag_bad_ms >= PC_DRV_FLAG_MS) {
            trip(c, PC_F_DRIVER);
            return;
        }
    } else {
        c->flag_bad_ms = 0;
    }
    if (c->state == PC_SWEEP && now - c->t_host > g->host_lost_ms) {
        trip(c, PC_F_HOST_LOST);
        return;
    }
    if (c->state == PC_READY && now - c->t_host > g->host_idle_ms) {
        to_safe_idle(c);
        c->state = PC_SAFE;
        push_event(c, PC_EV_STOPPED, PC_F_NONE, false, 0, 0);
    }
    if (now - c->t_adc > g->adc_stall_ms)
        trip(c, PC_F_ADC_STALL);
}

void pc_step(pc_t *c, uint32_t now, const pc_inputs_t *in, pc_outputs_t *out)
{
    pc_inputs_t raw = *in;

    c->now = now;
    if (in->adc_n > 0) {
        c->t_adc = now;
        c->hold_hi = in->i_high_a;
        c->hold_lo = in->i_low_a;
        c->hold_vp = in->v_probe;
    } else {    /* no sample this tick: an over-current count must not restart */
        raw.i_high_a = c->hold_hi;
        raw.i_low_a = c->hold_lo;
        raw.v_probe = c->hold_vp;
    }
    c->in = raw;
    c->in.v_probe = raw.v_probe * c->cal.vp_gain;
    c->g_hi = raw.i_high_a * c->cal.ihi_gain;
    c->g_lo = raw.i_low_a * c->cal.ilo_gain;
    float leak = c->cal.leak_s * c->in.v_probe;
    c->in.i_high_a = c->g_hi - leak - c->cal.ihi_off_a;
    c->in.i_low_a = c->g_lo - leak - c->cal.ilo_off_a;

    check_limits(c, &raw, now);

    if (c->state == PC_SAFE && c->pending_ready) {
        if (c->rail_ok_seen && now - c->rail_ok_since >= PC_RAIL_SETTLE_MS) {
            c->pending_ready = false;
            c->state = PC_READY;
            c->drv_since = now;
            c->v_set = 0.0f;
        } else if (now - c->t_ready_req > PC_RAIL_TIMEOUT_MS) {
            trip(c, PC_F_RAIL);
        }
    } else if (c->state == PC_SWEEP) {
        sweep_tick(c);
    }
    if (c->state == PC_READY)
        c->v_set = c->park_v;
    else if (c->state != PC_SWEEP)
        c->v_set = 0.0f;

    out->neg_en = neg_on(c);
    out->drv_en = drv_on(c);
    out->fault_clr = (int32_t)(now - c->clr_until) < 0;
    out->dac_v = c->v_set;
    out->dac_code = pc_dac_code(c->v_set);
    out->led_fault = c->state == PC_TRIP;
    switch (c->state) {
    case PC_SAFE: out->led_status = (now / 500) & 1; break;
    case PC_READY: out->led_status = true; break;
    case PC_SWEEP: out->led_status = (now / 60) & 1; break;
    default: out->led_status = false; break;
    }
}

static bool is_int(float x, float lo, float hi)
{
    return x >= lo && x <= hi && x == floorf(x);
}

static const char *do_set(pc_t *c, const pc_cmd_t *m)
{
    float v0 = (m->has & PC_K_VSTART) ? m->vstart : c->vstart;
    float v1 = (m->has & PC_K_VSTOP) ? m->vstop : c->vstop;

    if (c->state == PC_SWEEP)
        return "sweep running";
    if (!m->has)
        return "nothing to set";
    if (v0 < PC_SET_V_MIN || v0 > PC_SET_V_MAX)
        return "vstart out of range";
    if (v1 < PC_SET_V_MIN || v1 > PC_SET_V_MAX)
        return "vstop out of range";
    if (v1 - v0 < 1.0f)
        return "vstop must be 1 V or more above vstart";
    if ((m->has & PC_K_STEPS) && !is_int(m->steps, PC_STEPS_MIN, PC_STEPS_MAX))
        return "steps must be a whole number, 10 to 400";
    if ((m->has & PC_K_DWELL) && !is_int(m->dwell, PC_DWELL_MIN_MS, PC_DWELL_MAX_MS))
        return "dwell must be a whole number of ms, 2 to 20";
    if ((m->has & PC_K_N) && !is_int(m->n, PC_N_MIN, PC_N_MAX))
        return "n must be a whole number, 1 to 16";
    if ((m->has & PC_K_Z) && !(m->z_mm >= 0.0f && m->z_mm <= 300.0f))
        return "z_mm out of range";
    if ((m->has & PC_K_IHI_GAIN) && !(m->ihi_gain >= 0.5f && m->ihi_gain <= 2.0f))
        return "ihi_gain out of range";
    if ((m->has & PC_K_ILO_GAIN) && !(m->ilo_gain >= 0.5f && m->ilo_gain <= 2.0f))
        return "ilo_gain out of range";
    if ((m->has & PC_K_VP_GAIN) && !(m->vp_gain >= 0.5f && m->vp_gain <= 2.0f))
        return "vp_gain out of range";
    if ((m->has & PC_K_PARK) && !(m->park >= PC_PARK_V_MIN && m->park <= PC_PARK_V_MAX))
        return "park out of range";

    /* a new gain makes the stored line wrong: test again */
    if (m->has & (PC_K_IHI_GAIN | PC_K_ILO_GAIN | PC_K_VP_GAIN))
        c->selftest_ok = false;
    c->vstart = v0;
    c->vstop = v1;
    if (m->has & PC_K_STEPS) c->steps = (int)m->steps;
    if (m->has & PC_K_DWELL) c->dwell = (int)m->dwell;
    if (m->has & PC_K_N) c->n_runs = (int)m->n;
    if (m->has & PC_K_Z) c->z_mm = m->z_mm;
    if (m->has & PC_K_IHI_GAIN) c->cal.ihi_gain = m->ihi_gain;
    if (m->has & PC_K_ILO_GAIN) c->cal.ilo_gain = m->ilo_gain;
    if (m->has & PC_K_VP_GAIN) c->cal.vp_gain = m->vp_gain;
    if (m->has & PC_K_PARK) c->park_v = m->park;
    return NULL;
}

const char *pc_command(pc_t *c, const pc_cmd_t *m, uint32_t now)
{
    c->t_host = now;
    switch (m->type) {
    case PC_CMD_PING:
        return NULL;
    case PC_CMD_STATUS:
        c->status_req = true;
        return NULL;
    case PC_CMD_TRIP:
        trip(c, PC_F_OPERATOR);
        return NULL;
    case PC_CMD_RESET:
        if (!c->in.loop_ok)
            return "lid open";
        to_safe_idle(c);
        c->state = PC_SAFE;
        c->fault = PC_F_NONE;
        c->selftest_ok = false;
        c->clr_until = now + PC_CLR_MS;
        c->hw_grace_until = c->clr_until + PC_CLR_GRACE_MS;
        return NULL;
    case PC_CMD_READY:
        if (c->state == PC_TRIP)
            return "tripped, reset first";
        if (c->state != PC_SAFE || c->pending_ready)
            return c->state == PC_SAFE ? "already starting" : "not in SAFE";
        if (!c->in.loop_ok)
            return "lid open";
        if (!c->in.hwtrip_ok && (int32_t)(now - c->hw_grace_until) >= 0)
            return "hardware trip latched, reset first";
        c->pending_ready = true;
        c->t_ready_req = now;
        c->rail_ok_seen = false;
        c->clr_until = now + PC_CLR_MS;
        c->hw_grace_until = c->clr_until + PC_CLR_GRACE_MS;
        return NULL;
    case PC_CMD_SELFTEST:
        if (c->state == PC_TRIP)
            return "tripped, reset first";
        if (c->state != PC_READY)
            return "not ready";
        begin_sweep(c, true);
        return NULL;
    case PC_CMD_SWEEP:
        if (c->state == PC_TRIP)
            return "tripped, reset first";
        if (c->state != PC_READY)
            return "not ready";
        if (!c->selftest_ok)
            return "self-test first";
        if (!(v_top(c) - c->vstart >= 1.0f))
            return "24 V input too low for this sweep";
        begin_sweep(c, false);
        return NULL;
    case PC_CMD_STOP:
        if (c->state == PC_SWEEP) {
            to_safe_idle(c);
            c->state = PC_READY;
            push_event(c, PC_EV_STOPPED, PC_F_NONE, false, 0, 0);
        } else if (c->state == PC_SAFE) {
            c->pending_ready = false;
        }
        return NULL;
    case PC_CMD_SET:
        return do_set(c, m);
    default:
        return "unknown cmd";
    }
}
