#include "gc_core.h"

#include <math.h>
#include <string.h>

enum { PH_NONE, PH_RAMP, PH_HOLD, PH_GLOW, PH_DRAMP, PH_DSETTLE, PH_DLOG };

static const char *const STATE_NAMES[] = { "SAFE", "ARMING", "ARMED", "RAMP", "GLOW", "FILL", "TRIP" };
static const char *const FAULT_NAMES[GC_F_COUNT] = {
    "none", "reboot", "operator", "loop_open", "vin", "vps", "adc", "host_lost",
    "gauge", "dump", "track", "overcurrent", "glow_time", "setpoint", "ramp",
    "polarity", "div_open",
};
static const char *const TEST_NAMES[] = { "none", "shot", "series", "glow", "fill", "decay" };
static const char *const GAS_NAMES[] = { "air", "ar", "he" };

const char *gc_state_name(gc_state_t s) { return s <= GC_TRIP ? STATE_NAMES[s] : "?"; }
const char *gc_fault_name(gc_fault_t f) { return f < GC_F_COUNT ? FAULT_NAMES[f] : "?"; }
const char *gc_test_name(gc_test_t t) { return t <= GC_T_DECAY ? TEST_NAMES[t] : "?"; }
const char *gc_gas_name(gc_gas_t g) { return g < GC_GAS_COUNT ? GAS_NAMES[g] : "?"; }

gc_config_t gc_config_default(void)
{
    gc_config_t c = {
        .ilim_a = GC_ILIM_DEF_A,
        .glow_s = GC_GLOW_S_DEF,
        .ballast = 204e3f,
        .div_out = 2001.0f,
        .div_anode = 2001.0f,
        .deion_s = GC_DEION_DEF_S,
        .polarity = 1.0f,
        .g2_fs_pa = GC_G2_FS_PA_DEF,
        .gauge2 = false,
        .gas = GC_GAS_AIR,
    };
    return c;
}

/* Pirani: p[mbar] = 10^(U - 5.5), so p[Pa] = 10^(U - 3.5). */
float gc_pirani_pa(float pin_v)
{
    return powf(10.0f, pin_v * GC_PIR_PIN_GAIN - 3.5f);
}

/* The gauge's gas model, shared with the plant and the host (glow_host/gauge.py):
 * an air-calibrated Pirani reads true / factor. The factor is taken flat below
 * 10 Pa and follows log10 of the true pressure above it: argon reads low (1.6 at
 * 10 Pa, about 2.6 at 3 kPa), helium reads high (1.0 at 10 Pa, about 0.75 at
 * 3 kPa). Above 10 Pa these are rough (about 30 %). */
float gc_pirani_factor(gc_gas_t g, float p_true)
{
    float x = p_true > 10.0f ? log10f(p_true / 10.0f) : 0.0f;
    if (g == GC_GAS_AR)
        return 1.6f + 0.4f * x;
    if (g == GC_GAS_HE)
        return 1.0f - 0.1f * x;
    return 1.0f;
}

/* True pressure from an air-calibrated reading: solve p = reading x factor(p).
 * The fixed point contracts (slope under 0.2) and settles in a few rounds. */
float gc_pirani_true(gc_gas_t g, float p_reading)
{
    if (!(p_reading > 0.0f))
        return p_reading;
    float p = p_reading * gc_pirani_factor(g, p_reading);
    for (int k = 0; k < 8; k++)
        p = p_reading * gc_pirani_factor(g, p);
    return p;
}

/* The fill limit multiplies the reading by this. Argon's Pirani under-reads
 * above 10 Pa (about 2.6 at 3 kPa), so the limit uses a larger factor than the
 * record does. Helium reads high, which is the safe side. */
float gc_gas_fill_factor(gc_gas_t g)
{
    return g == GC_GAS_AR ? 2.6f : 1.0f;
}

static bool fin(float x) { return isfinite(x) != 0; }
static float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

/* ---- helpers ---------------------------------------------------------- */

static void push_event(gc_t *c, const gc_event_t *e)
{
    if (c->ev_n >= GC_EVQ) {
        c->drops++;             /* the app fell behind: a result line lost */
        return;
    }
    c->ev[(c->ev_head + c->ev_n) % GC_EVQ] = *e;
    c->ev_n++;
}

bool gc_event_pop(gc_t *c, gc_event_t *e)
{
    if (!c->ev_n)
        return false;
    *e = c->ev[c->ev_head];
    c->ev_head = (c->ev_head + 1) % GC_EVQ;
    c->ev_n--;
    return true;
}

bool gc_burst_pop(gc_t *c, gc_bline_t *b)
{
    if (c->burst_left <= 0)
        return false;
    if ((int32_t)(c->ring_wr - c->ring_rd) > GC_RING) {
        uint32_t lost = c->ring_wr - c->ring_rd - GC_RING;   /* the app fell behind */
        c->drops += lost;
        c->burst_left -= (int)lost;
        c->ring_rd = c->ring_wr - GC_RING;
        if (c->burst_left <= 0)
            return false;
    }
    if (c->ring_rd == c->ring_wr)
        return false;
    *b = c->ring[c->ring_rd % GC_RING];
    c->ring_rd++;
    c->burst_left--;
    return true;
}

static void trigger_burst(gc_t *c, uint32_t pre, int total)
{
    if (pre > c->ring_wr)
        pre = c->ring_wr;
    if (pre > GC_RING - 8)
        pre = GC_RING - 8;
    c->ring_rd = c->ring_wr - pre;
    c->burst_left = total;
}

static void beep(gc_t *c, uint32_t ms) { c->buzz_until = c->now + ms; }

/* Close the dump. A dump test runs when OUT is high at that moment. */
static void close_dump(gc_t *c)
{
    if (!c->dump_open)
        return;
    c->dump_open = false;
    if (c->out_v > GC_DUMP_TEST_V) {
        c->dump_chk = true;
        c->dump_chk_at = c->now + GC_DUMP_TEST_MS;
    }
}

static void trip(gc_t *c, gc_fault_t f)
{
    if (c->state == GC_TRIP) {
        if (f == GC_F_DUMP) {
            c->fault = f;
            c->dump_latched = true;
        }
        return;
    }
    c->state = GC_TRIP;
    c->fault = f;
    if (f == GC_F_DUMP)
        c->dump_latched = true;
    c->test = GC_T_NONE;
    c->phase = PH_NONE;
    c->next_shot_pending = false;
    c->armed = false;
    c->sdn = true;
    c->ctrl = 0;
    c->sp_v = 0;
    c->pulse_on = false;
    c->burst_left = 0;
    c->dump_hold = false;
    close_dump(c);
    beep(c, 500);
}

static float p_fill_now(const gc_t *c)
{
    float p = c->p_raw_pa * gc_gas_fill_factor(c->cfg.gas);
    if (c->cfg.gauge2 && fin(c->p2_pa) && c->p2_pa > p)
        p = c->p2_pa;
    return p;
}

static void ev_common(const gc_t *c, gc_event_t *e)
{
    memset(e, 0, sizeof(*e));
    e->p_pa = c->p_pa;
    e->pir_v = c->pir_v;
    e->vb = NAN;
    e->v_glow = NAN;
    e->i_ma = NAN;
    e->t_s = NAN;
    e->rate = NAN;
}

/* The module is off, the dump closes, and the next test waits out the
 * deionisation time. */
static void finish_hw(gc_t *c)
{
    c->sdn = true;
    c->ctrl = 0;
    c->sp_v = 0;
    c->phase = PH_NONE;
    close_dump(c);
    c->dump_hold = true;
    c->deion_until = c->now + (uint32_t)(c->cfg.deion_s * 1000.0f);
    c->oc_blank_until = c->now + GC_OC_BLANK_MS;
    c->state = GC_ARMED;
}

static void end_shot(gc_t *c, const char *end, float vb)
{
    gc_event_t e;
    ev_common(c, &e);
    e.kind = GC_EV_SHOT;
    e.n = ++c->cur_shot;
    e.end = end;
    e.vb = vb;
    e.t_s = (c->now - c->t_test) / 1000.0f;
    e.rate = c->rate;
    push_event(c, &e);
    c->shots++;
    bool stopped = strcmp(end, "stopped") == 0;
    finish_hw(c);
    if (c->test == GC_T_SERIES && !stopped && c->cur_shot < c->series_n) {
        c->next_shot_pending = true;
    } else {
        c->test = GC_T_NONE;
        c->next_shot_pending = false;
    }
}

static void end_glow(gc_t *c, const char *end)
{
    gc_event_t e;
    ev_common(c, &e);
    e.kind = GC_EV_GLOW;
    e.end = end;
    e.vb = c->bd_vb;
    e.v_glow = c->an_f;
    e.i_ma = c->i_f * 1000.0f;
    e.t_s = c->phase == PH_GLOW ? (c->now - c->t_phase) / 1000.0f : NAN;
    push_event(c, &e);
    finish_hw(c);
    c->test = GC_T_NONE;
}

static void end_decay(gc_t *c, const char *end, float vb)
{
    gc_event_t e;
    ev_common(c, &e);
    e.kind = GC_EV_DECAY;
    e.end = end;
    e.vb = vb;
    e.v_glow = c->decay_v;
    e.t_s = (c->now - c->t_test) / 1000.0f;
    push_event(c, &e);
    c->burst_left = 0;
    finish_hw(c);
    c->test = GC_T_NONE;
}

static void end_fill(gc_t *c, const char *end)
{
    gc_event_t e;
    ev_common(c, &e);
    e.kind = GC_EV_FILL;
    e.end = end;
    e.n = c->fill_pulses;
    push_event(c, &e);
    c->pulse_on = false;
    c->test = GC_T_NONE;
    c->state = c->fill_from_armed ? GC_ARMED : GC_SAFE;
}

/* Stop whatever test is running (a stop, a disarm). */
static void abort_test(gc_t *c)
{
    if (c->state == GC_RAMP || c->state == GC_GLOW) {
        if (c->test == GC_T_DECAY)
            end_decay(c, "stopped", NAN);
        else if (c->test == GC_T_GLOW && c->state == GC_GLOW)
            end_glow(c, "stopped");
        else
            end_shot(c, "stopped", NAN);
    } else if (c->state == GC_FILL) {
        end_fill(c, "stopped");
    }
    c->test = GC_T_NONE;
    c->next_shot_pending = false;
}

static void begin_ramp(gc_t *c, gc_test_t t, float vstart, float vmax, float rate)
{
    c->test = t;
    c->state = GC_RAMP;
    c->phase = t == GC_T_DECAY ? PH_DRAMP : PH_RAMP;
    c->sp_v = vstart;
    c->vstart = vstart;
    c->vmax = vmax;
    c->rate = rate;
    c->sdn = false;
    c->ctrl = vstart / GC_V_PER_CTRL;
    c->t_test = c->t_phase = c->now;
    c->t_track = c->t_oc = c->t_pol = 0;
    c->win_n = c->win_i = c->bd_hits = c->bd_drops = 0;
    c->bd_vb = NAN;
    beep(c, 100);
}

/* ---- breakdown -------------------------------------------------------- */

static void on_breakdown(gc_t *c, float vb)
{
    c->oc_blank_until = c->now + GC_OC_BLANK_MS;
    c->bd_vb = vb;
    if (c->test == GC_T_DECAY) {
        end_decay(c, "breakdown", vb);
        return;
    }
    trigger_burst(c, GC_BURST_PRE_MS, GC_BURST_TOTAL);
    if (c->test == GC_T_GLOW) {
        gc_event_t e;
        ev_common(c, &e);
        e.kind = GC_EV_SHOT;
        e.n = ++c->cur_shot;
        e.end = "breakdown";
        e.vb = vb;
        e.t_s = (c->now - c->t_test) / 1000.0f;
        e.rate = c->rate;
        push_event(c, &e);
        c->shots++;
        c->state = GC_GLOW;
        c->phase = PH_GLOW;
        c->t_phase = c->now;
        c->t_glow_ext = 0;
        c->t_track = 0;
        float v0 = GC_V_SUSTAIN + c->glow_i * (c->cfg.ballast + GC_R_SRC_OHM);
        c->glow_ctrl_i = clampf(v0 / GC_V_PER_CTRL, 0, GC_CTRL_FS);
        c->ctrl = c->glow_ctrl_i;
        return;
    }
    end_shot(c, "breakdown", vb);
}

static bool detecting(const gc_t *c)
{
    return c->state == GC_RAMP && (c->phase == PH_RAMP || c->phase == PH_HOLD ||
                                   c->phase == PH_DRAMP || c->phase == PH_DSETTLE);
}

/* One ADC sample at 4 kSPS. */
static void sample(gc_t *c, const gc_sample_t *s, float *i_out)
{
    float out = s->out * c->cfg.div_out * c->cfg.polarity - c->off_out;
    float an = s->anode * c->cfg.div_anode * c->cfg.polarity - c->off_an;
    float r_div = 100e3f * c->cfg.div_anode;
    float i = (out - an) / c->cfg.ballast - an / r_div;
    *i_out = i;
    if (!detecting(c))
        return;

    c->an_win[c->win_i] = an;
    c->win_i = (c->win_i + 1) % GC_BD_WIN;
    if (c->win_n < GC_BD_WIN)
        c->win_n++;
    float mx = -1e9f;
    for (int k = 0; k < c->win_n; k++)
        if (c->an_win[k] > mx)
            mx = c->an_win[k];

    c->bd_hits = i > GC_BD_I_A ? c->bd_hits + 1 : 0;
    bool hit = c->bd_hits >= GC_BD_I_N;
    bool dropped = mx >= GC_BD_MIN_V && an < mx * (1.0f - GC_BD_DROP);
    c->bd_drops = dropped ? c->bd_drops + 1 : 0;
    if (c->bd_drops >= GC_BD_I_N)
        hit = true;
    if (hit)
        on_breakdown(c, mx);
}

/* ---- fill ------------------------------------------------------------- */

static void fill_step(gc_t *c)
{
    if (c->p_fill >= GC_P_FILL_LIMIT_PA || !c->pir_valid ||
        (c->cfg.gauge2 && c->g2_bad)) {
        end_fill(c, c->p_fill >= GC_P_FILL_LIMIT_PA ? "limit" : "gauge");
        return;
    }
    if ((int32_t)(c->now - c->last_host) > GC_HOST_LOST_MS) {
        end_fill(c, "host");
        return;
    }
    if (c->pulse_on) {
        if (c->now - c->t_pulse >= (uint32_t)c->fill_ms)
            c->pulse_on = false;
        return;
    }
    if (c->now - c->t_pulse < (uint32_t)c->fill_gap)
        return;
    if (c->p_fill >= c->fill_target) {
        end_fill(c, "target");
    } else if (c->fill_pulses >= GC_FILL_MAX_PULSES) {
        end_fill(c, "pulses");
    } else {
        c->pulse_on = true;
        c->t_pulse = c->now;
        c->fill_pulses++;
    }
}

/* ---- the tick --------------------------------------------------------- */

static void measure(gc_t *c, const gc_inputs_t *in)
{
    float so = 0, sa = 0, si = 0, sp = 0, sg = 0, sph = 0, rso = 0, rsa = 0;
    int n = 0;
    for (int k = 0; k < in->n && k < GC_MAX_SAMPLES; k++) {
        const gc_sample_t *s = &in->s[k];
        if (!fin(s->out) || !fin(s->anode) || !fin(s->pir) ||
            !fin(s->photo) || !fin(s->g2))
            continue;
        float i;
        sample(c, s, &i);
        so += s->out * c->cfg.div_out * c->cfg.polarity - c->off_out;
        sa += s->anode * c->cfg.div_anode * c->cfg.polarity - c->off_an;
        rso += s->out * c->cfg.div_out * c->cfg.polarity;
        rsa += s->anode * c->cfg.div_anode * c->cfg.polarity;
        si += i;
        sp += s->pir;
        sg += s->g2;
        sph += s->photo;
        n++;
    }
    c->adc_ok = n > 0;
    if (!n)
        return;
    c->last_samples = c->now;
    c->out_v = so / n;
    c->an_v = sa / n;
    c->raw_out = rso / n;
    c->raw_an = rsa / n;
    c->i_a = si / n;
    c->ph_v = sph / n;

    float gv = sp / n * GC_PIR_PIN_GAIN;
    float g2v = sg / n * GC_PIR_PIN_GAIN;
    c->pir_bad = gv < GC_PIR_FAULT_MIN_V || gv > GC_PIR_FAULT_MAX_V;
    c->g2_bad = g2v < 0.0f || g2v > GC_PIR_FAULT_MAX_V;
    float a = 1.0f / GC_PIR_FILT_MS;
    c->pir_v = c->pir_v == 0 ? gv : c->pir_v + a * (gv - c->pir_v);
    c->p2_pa = c->p2_pa == 0 ? g2v / 10.0f * c->cfg.g2_fs_pa
                             : c->p2_pa + a * (g2v / 10.0f * c->cfg.g2_fs_pa - c->p2_pa);
    c->pir_valid = c->pir_v >= GC_PIR_VALID_MIN_V && c->pir_v <= GC_PIR_VALID_MAX_V;
    c->p_raw_pa = gc_pirani_pa(c->pir_v / GC_PIR_PIN_GAIN);
    c->p_pa = gc_pirani_true(c->cfg.gas, c->p_raw_pa);
    c->p_fill = p_fill_now(c);

    const float af = 0.0198f;   /* 50 ms */
    c->out_f += af * (c->out_v - c->out_f);
    c->an_f += af * (c->an_v - c->an_f);
    c->i_f += af * (c->i_a - c->i_f);
}

static void supervise(gc_t *c, const gc_inputs_t *in)
{
    uint32_t now = c->now;

    if (c->dump_chk) {
        if (c->out_v < GC_OUT_SAFE_V && fabsf(c->an_v) < GC_OUT_SAFE_V)
            c->dump_chk = false;
        else if ((int32_t)(now - c->dump_chk_at) >= 0) {
            c->dump_chk = false;
            trip(c, GC_F_DUMP);
        }
    }

    if (now > GC_ADC_GRACE_MS && !c->adc_ok && now - c->last_samples > GC_ADC_STALE_MS)
        trip(c, GC_F_ADC);

    c->t_gauge = c->pir_bad ? c->t_gauge + 1 : 0;
    if (c->t_gauge >= GC_PIR_DEB_MS)
        trip(c, GC_F_GAUGE);

    if (c->armed) {
        if (!in->loop_ok)
            trip(c, GC_F_LOOP_OPEN);
        bool vin_ok = fin(in->vin) && in->vin >= GC_VIN_MIN && in->vin <= GC_VIN_MAX;
        c->t_vin = vin_ok ? 0 : c->t_vin + 1;
        if (c->t_vin >= GC_VIN_DEB_MS)
            trip(c, GC_F_VIN);
        if (c->state != GC_ARMING && c->state != GC_TRIP) {
            bool vps_ok = fin(in->vps) && in->vps >= GC_VPS_MIN;
            c->t_vpsdb = vps_ok ? 0 : c->t_vpsdb + 1;
            if (c->t_vpsdb >= GC_VIN_DEB_MS)
                trip(c, GC_F_VPS);
        }
    }

    if (!c->sdn && (int32_t)(now - c->last_host) > GC_HOST_LOST_MS)
        trip(c, GC_F_HOST_LOST);

    if (c->armed && c->state != GC_ARMING) {
        c->t_oc = (c->i_a > c->cfg.ilim_a && (int32_t)(now - c->oc_blank_until) >= 0)
                      ? c->t_oc + 1 : 0;
        if (c->t_oc >= GC_OC_MS)
            trip(c, GC_F_OVERCURRENT);
    }

    /* Open OUT divider. OUT would read about 0 V while the supply is up, so every
     * check that trusts OUT (the dump test, arm and reset at < 50 V, the dump
     * reopening after a test) would be fooled. ANODE sits behind the ballast and
     * can only read below OUT, so ANODE well above OUT means OUT is wrong.
     * Magnitudes, so it works with either polarity. Watched in every state. */
    float an = fabsf(c->an_v), out = fabsf(c->out_v);
    c->t_div = (an > GC_DIV_AN_V && out < GC_DIV_OUT_V) ? c->t_div + 1 : 0;
    c->t_divp = (an > GC_DIV_AN_V && an - out > GC_DIVP_V + GC_DIVP_FRAC * an)
                    ? c->t_divp + 1 : 0;
    if (c->t_div >= GC_DIV_MS || c->t_divp >= GC_DIVP_MS)
        trip(c, GC_F_DIV_OPEN);
}

static void idle_dump(gc_t *c)
{
    if (c->dump_hold && (int32_t)(c->now - c->deion_until) >= 0 &&
        c->out_v < GC_OUT_SAFE_V && fabsf(c->an_v) < GC_OUT_SAFE_V) {
        c->dump_hold = false;
        c->dump_open = true;
    }
}

static void track_check(gc_t *c)
{
    bool on = c->state == GC_RAMP &&
              (c->phase == PH_RAMP || c->phase == PH_HOLD ||
               c->phase == PH_DRAMP || c->phase == PH_DSETTLE);
    /* A module of the other sign (an unlabelled swap, or polarity left at
     * the wrong value) drives OUT the wrong way: trip on it by name, before
     * the tracking error would. */
    bool driven = on || c->state == GC_GLOW;
    c->t_pol = (driven && c->out_v < -GC_POL_WRONG_V) ? c->t_pol + 1 : 0;
    if (c->t_pol >= GC_POL_MS) {
        trip(c, GC_F_POLARITY);
        return;
    }
    if (!on || fabsf(c->out_v - c->sp_v) <= GC_TRACK_V) {
        c->t_track = 0;
        return;
    }
    if (++c->t_track >= GC_TRACK_MS)
        trip(c, GC_F_TRACK);
}

static void run_test(gc_t *c)
{
    const float dt = 1.0f / GC_TICK_HZ;
    if (c->sp_v > GC_V_MAX + 0.5f) {
        trip(c, GC_F_SETPOINT);
        return;
    }
    if (c->state == GC_RAMP && c->rate > GC_RATE_MAX + 0.5f) {
        trip(c, GC_F_RAMP);
        return;
    }
    switch (c->phase) {
    case PH_RAMP:
        c->sp_v += c->rate * dt;
        if (c->sp_v >= c->vmax) {
            c->sp_v = c->vmax;
            c->phase = PH_HOLD;
            c->t_phase = c->now;
        }
        c->ctrl = c->sp_v / GC_V_PER_CTRL;
        break;
    case PH_HOLD:
        if (c->now - c->t_phase >= GC_NOBD_HOLD_MS) {
            if (c->test == GC_T_GLOW) {
                gc_event_t e;
                ev_common(c, &e);
                e.kind = GC_EV_SHOT;
                e.n = ++c->cur_shot;
                e.end = "no_breakdown";
                e.vb = c->vmax;
                e.t_s = (c->now - c->t_test) / 1000.0f;
                e.rate = c->rate;
                push_event(c, &e);
                c->shots++;
                finish_hw(c);
                c->test = GC_T_NONE;
            } else {
                end_shot(c, "no_breakdown", c->vmax);
            }
        }
        break;
    case PH_GLOW: {
        uint32_t t = c->now - c->t_phase;
        if (t >= (uint32_t)(c->glow_t_s * 1000.0f)) {
            end_glow(c, "time");
            break;
        }
        if (t > (uint32_t)(c->cfg.glow_s * 1000.0f) + GC_GLOW_BACKSTOP_MS) {
            trip(c, GC_F_GLOW_TIME);
            break;
        }
        if ((int32_t)(c->now - c->oc_blank_until) >= 0) {
            float e = c->glow_i - c->i_a;
            c->glow_ctrl_i = clampf(c->glow_ctrl_i + GC_GLOW_KI * e * dt, 0, GC_CTRL_FS);
            c->ctrl = clampf(c->glow_ctrl_i + GC_GLOW_KP * e, 0, GC_CTRL_FS);
            c->t_glow_ext = c->i_a < GC_GLOW_EXT_I_A ? c->t_glow_ext + 1 : 0;
            if (c->t_glow_ext >= GC_GLOW_EXT_MS)
                end_glow(c, "extinguished");
        } else {
            c->ctrl = c->glow_ctrl_i;
        }
        break;
    }
    case PH_DRAMP:
        c->sp_v += c->rate * dt;
        if (c->sp_v >= c->decay_v) {
            c->sp_v = c->decay_v;
            c->phase = PH_DSETTLE;
            c->t_phase = c->now;
        }
        c->ctrl = c->sp_v / GC_V_PER_CTRL;
        break;
    case PH_DSETTLE:
        if (fabsf(c->out_v - c->decay_v) <= GC_DECAY_SETTLE_V ||
            c->now - c->t_phase >= GC_DECAY_SETTLE_MS) {
            c->phase = PH_DLOG;
            c->t_phase = c->now;
            c->sdn = true;
            c->ctrl = 0;
            c->sp_v = 0;
            trigger_burst(c, 0, GC_DECAY_MS);
        }
        break;
    case PH_DLOG:
        if (c->now - c->t_phase >= GC_DECAY_MS)
            end_decay(c, "done", NAN);
        break;
    default:
        break;
    }
}

static void arming_step(gc_t *c)
{
    uint32_t now = c->now;
    if (!c->vps_seen) {
        if (fin(c->in.vps) && c->in.vps >= GC_VPS_MIN) {
            c->vps_seen = true;
            c->t_vps = now;
        } else if (now - c->t_state >= GC_VPS_WAIT_MS) {
            trip(c, GC_F_VPS);
        }
        return;
    }
    if (!c->dump_open) {
        if (now - c->t_vps >= GC_DUMP_OPEN_MS) {
            c->dump_open = true;
            c->t_cal = now;
            c->cal_n = 0;
            c->cal_out = c->cal_an = 0;
        }
        return;
    }
    if (c->adc_ok) {
        c->cal_out += c->raw_out;
        c->cal_an += c->raw_an;
        c->cal_n++;
    }
    if (now - c->t_cal >= GC_CAL_MS) {
        if (c->cal_n < GC_CAL_MS / 5) {
            trip(c, GC_F_ADC);
            return;
        }
        float oo = (float)(c->cal_out / c->cal_n), oa = (float)(c->cal_an / c->cal_n);
        if (fabsf(oo) > GC_CAL_MAX_V || fabsf(oa) > GC_CAL_MAX_V) {
            trip(c, GC_F_ADC);
            return;
        }
        c->off_out = oo;
        c->off_an = oa;
        c->state = GC_ARMED;
        c->dump_hold = false;
        beep(c, 200);
    }
}

void gc_init(gc_t *c, const gc_config_t *cfg, bool abnormal, uint32_t now)
{
    memset(c, 0, sizeof(*c));
    c->cfg = cfg ? *cfg : gc_config_default();
    c->now = now;
    c->last_host = now;
    c->last_samples = now;
    c->sdn = true;
    c->kick_next = now;
    c->state = GC_SAFE;
    c->fault = GC_F_NONE;
    c->bd_vb = NAN;
    if (abnormal) {
        c->state = GC_TRIP;
        c->fault = GC_F_REBOOT;
    }
}

void gc_step(gc_t *c, uint32_t now, const gc_inputs_t *in, gc_outputs_t *out)
{
    c->now = now;
    c->in = *in;
    if ((int32_t)(now - c->kick_next) >= 0) {
        c->kick = !c->kick;
        c->kick_next = now + 10;
    }

    measure(c, in);
    supervise(c, in);

    switch (c->state) {
    case GC_ARMING:
        arming_step(c);
        break;
    case GC_ARMED:
        idle_dump(c);
        if (c->next_shot_pending && !c->dump_hold && c->test == GC_T_SERIES) {
            c->next_shot_pending = false;
            begin_ramp(c, GC_T_SERIES, c->vstart, c->vmax, c->rate);
        }
        break;
    case GC_RAMP:
    case GC_GLOW:
        track_check(c);
        if (c->state == GC_RAMP || c->state == GC_GLOW)
            run_test(c);
        break;
    case GC_FILL:
        if (c->fill_from_armed)
            idle_dump(c);
        fill_step(c);
        break;
    default:
        break;
    }

    if (c->state == GC_TRIP) {
        c->sdn = true;
        c->ctrl = 0;
        c->armed = false;
    }

    /* ring, 1 kHz */
    gc_bline_t *b = &c->ring[c->ring_wr % GC_RING];
    b->out = c->out_v;
    b->an = c->an_v;
    b->i_ma = c->i_a * 1000.0f;
    b->ph = c->ph_v;
    b->t = now;
    c->ring_wr++;

    memset(&c->out, 0, sizeof(c->out));
    c->out.ctrl_v = clampf(c->ctrl, 0, GC_CTRL_FS);
    c->out.arm_en = c->armed;
    c->out.dump_en = c->dump_open && c->armed;
    c->out.sdn_hold = c->sdn;
    c->out.wdog_kick = c->kick;
    c->out.sol1 = c->pulse_on;
    c->out.buzzer = (int32_t)(c->buzz_until - now) > 0;
    c->out.led_armed = c->state == GC_ARMED || c->state == GC_RAMP || c->state == GC_GLOW;
    c->out.led_fault = c->state == GC_TRIP;
    *out = c->out;
}

/* ---- commands --------------------------------------------------------- */

static const char *check_ramp(const gc_cmd_t *m, float *rate, float *vmax, float *vstart)
{
    *rate = (m->has & GC_K_RATE) ? m->rate : GC_RATE_DEF;
    *vmax = (m->has & GC_K_VMAX) ? m->vmax : GC_V_MAX;
    *vstart = (m->has & GC_K_VSTART) ? m->vstart : 0.0f;
    if (!(*rate > 0))
        return "rate must be positive";
    if (*rate > GC_RATE_MAX)
        return "rate over 100 V/s";
    if (!(*vmax > 0) || *vmax > GC_V_MAX)
        return "vmax over 2000 V";
    if (!(*vstart >= 0) || *vstart >= *vmax)
        return "vstart must be below vmax";
    return NULL;
}

static const char *test_ready(const gc_t *c)
{
    if (c->state == GC_TRIP)
        return "tripped, reset first";
    if (c->state != GC_ARMED)
        return c->state == GC_SAFE ? "not armed" : "busy";
    if (c->test != GC_T_NONE)
        return "busy, stop first";
    if (c->dump_hold)
        return "deionising, wait";
    if (!c->pir_valid)
        return "gauge invalid";
    return NULL;
}

static const char *cmd_set(gc_t *c, const gc_cmd_t *m)
{
    if ((m->has & GC_K_POL) && c->state != GC_SAFE)
        return "polarity can only be set while SAFE";
    if ((m->has & GC_K_POL) && m->polarity != 1.0f && m->polarity != -1.0f)
        return "polarity must be 1 or -1";
    /* the calibration feeds the current, track and div_open checks: SAFE only */
    if ((m->has & (GC_K_BALLAST | GC_K_DIVOUT | GC_K_DIVAN)) && c->state != GC_SAFE)
        return "calibration can only be set while SAFE";
    if (c->state == GC_RAMP || c->state == GC_GLOW || c->state == GC_FILL || c->test != GC_T_NONE)
        return "busy, stop first";
    if (!m->has)
        return "nothing to set";
    if ((m->has & GC_K_ILIM) && !(m->ilim_ma > 0 && m->ilim_ma <= GC_ILIM_MAX_A * 1000.0f))
        return "ilim_ma must be 0-10";
    if ((m->has & GC_K_GLOWS) && !(m->glow_s > 0 && m->glow_s <= GC_GLOW_S_MAX))
        return "glow_s must be 0-300";
    if ((m->has & GC_K_BALLAST) && !(m->ballast >= GC_BALLAST_MIN && m->ballast <= GC_BALLAST_MAX))
        return "ballast must be 180000-230000 ohm";
    if ((m->has & GC_K_DIVOUT) && !(m->div_out >= GC_DIV_MIN && m->div_out <= GC_DIV_MAX))
        return "div_out must be 1800-2200";
    if ((m->has & GC_K_DIVAN) && !(m->div_anode >= GC_DIV_MIN && m->div_anode <= GC_DIV_MAX))
        return "div_anode must be 1800-2200";
    if ((m->has & GC_K_DEION) && !(m->deion_s >= 0 && m->deion_s <= 600))
        return "deion_s must be 0-600";
    if ((m->has & GC_K_GAUGE2) && m->gauge2 != 0 && m->gauge2 != 1)
        return "gauge2 must be 0 or 1";
    if ((m->has & GC_K_GAS) && (m->gas < 0 || m->gas >= GC_GAS_COUNT))
        return "gas must be air, ar or he";
    if (m->has & GC_K_ILIM) c->cfg.ilim_a = m->ilim_ma / 1000.0f;
    if (m->has & GC_K_GLOWS) c->cfg.glow_s = m->glow_s;
    if (m->has & GC_K_BALLAST) c->cfg.ballast = m->ballast;
    if (m->has & GC_K_DIVOUT) c->cfg.div_out = m->div_out;
    if (m->has & GC_K_DIVAN) c->cfg.div_anode = m->div_anode;
    if (m->has & GC_K_DEION) c->cfg.deion_s = m->deion_s;
    if (m->has & GC_K_POL) c->cfg.polarity = m->polarity;
    if (m->has & GC_K_GAUGE2) c->cfg.gauge2 = m->gauge2 != 0;
    if (m->has & GC_K_GAS) c->cfg.gas = (gc_gas_t)m->gas;
    return NULL;
}

static const char *cmd_arm(gc_t *c)
{
    if (c->state == GC_TRIP)
        return "tripped, reset first";
    if (c->state != GC_SAFE)
        return "already armed or busy";
    if (c->fault != GC_F_NONE)
        return "fault present";
    if (c->dump_latched)
        return "dump fault latched, power cycle";
    if (!c->in.loop_ok)
        return "loop open";
    if (!(fin(c->in.vin) && c->in.vin >= GC_VIN_ARM_MIN && c->in.vin <= GC_VIN_ARM_MAX))
        return "VIN outside 23-25 V";
    if (!c->adc_ok)
        return "ADC not reading";
    if (!c->pir_valid)
        return "gauge invalid";
    if (!c->in.wdog_ok)
        return "watchdog not running";
    if (fabsf(c->out_v) >= GC_OUT_SAFE_V)
        return "OUT not discharged";
    if (fabsf(c->an_v) >= GC_OUT_SAFE_V)
        return "ANODE not discharged";
    c->state = GC_ARMING;
    c->armed = true;
    c->sdn = true;
    c->ctrl = 0;
    c->dump_open = false;
    c->vps_seen = false;
    c->off_out = c->off_an = 0;
    c->t_state = c->now;
    c->t_vin = c->t_adc = c->t_vpsdb = 0;
    c->deion_until = 0;
    c->dump_hold = false;
    beep(c, 200);
    return NULL;
}

static const char *cmd_reset(gc_t *c)
{
    if (c->state != GC_TRIP)
        return "not tripped";
    /* the dump test failed: OUT may still hold charge; only a power cycle clears it */
    if (c->dump_latched)
        return "dump fault latched, power cycle";
    if (fabsf(c->out_v) >= GC_OUT_SAFE_V)
        return "OUT above 50 V";
    if (fabsf(c->an_v) >= GC_OUT_SAFE_V)
        return "ANODE above 50 V";
    if (!c->adc_ok && c->now - c->last_samples > GC_ADC_STALE_MS)
        return "ADC not reading";
    if (c->pir_bad)
        return "gauge still faulty";
    if (c->fault == GC_F_LOOP_OPEN && !c->in.loop_ok)
        return "loop still open";
    if (c->fault == GC_F_VIN &&
        !(fin(c->in.vin) && c->in.vin >= GC_VIN_MIN && c->in.vin <= GC_VIN_MAX))
        return "VIN still out of range";
    c->state = GC_SAFE;
    c->fault = GC_F_NONE;
    c->test = GC_T_NONE;
    c->armed = false;
    c->sdn = true;
    c->ctrl = 0;
    c->dump_open = false;
    c->dump_hold = false;
    c->t_gauge = 0;
    c->t_oc = 0;
    return NULL;
}

const char *gc_command(gc_t *c, const gc_cmd_t *m, uint32_t now)
{
    c->last_host = now;
    const char *e;
    float rate, vmax, vstart;
    switch (m->type) {
    case GC_CMD_PING:
        return NULL;
    case GC_CMD_STATUS:
        c->status_req = true;
        return NULL;
    case GC_CMD_ARM:
        return cmd_arm(c);
    case GC_CMD_DISARM:
        if (c->state == GC_TRIP)
            return "tripped, reset first";
        if (c->state == GC_SAFE)
            return "not armed";
        abort_test(c);
        c->state = GC_SAFE;
        c->armed = false;
        c->sdn = true;
        c->ctrl = 0;
        c->dump_hold = false;
        close_dump(c);
        return NULL;
    case GC_CMD_STOP:
        abort_test(c);
        return NULL;
    case GC_CMD_TRIP:
        trip(c, GC_F_OPERATOR);
        return NULL;
    case GC_CMD_RESET:
        return cmd_reset(c);
    case GC_CMD_SET:
        return cmd_set(c, m);
    case GC_CMD_SHOT:
    case GC_CMD_SERIES:
        if ((e = test_ready(c)) != NULL)
            return e;
        if ((e = check_ramp(m, &rate, &vmax, &vstart)) != NULL)
            return e;
        c->series_n = 1;
        if (m->type == GC_CMD_SERIES) {
            float n = (m->has & GC_K_N) ? m->n : GC_SERIES_N_DEF;
            if (!(n >= 1 && n <= GC_SERIES_N_MAX) || n != floorf(n))
                return "n must be a whole number 1-100";
            c->series_n = (int)n;
        }
        c->cur_shot = 0;
        begin_ramp(c, m->type == GC_CMD_SERIES ? GC_T_SERIES : GC_T_SHOT, vstart, vmax, rate);
        return NULL;
    case GC_CMD_GLOW:
        if ((e = test_ready(c)) != NULL)
            return e;
        if ((e = check_ramp(m, &rate, &vmax, &vstart)) != NULL)
            return e;
        c->glow_i = ((m->has & GC_K_IMA) ? m->i_ma : GC_GLOW_I_DEF_A * 1000.0f) / 1000.0f;
        if (!(c->glow_i >= 50e-6f) || c->glow_i > c->cfg.ilim_a)
            return "i_ma must be 0.05 up to the current limit";
        c->glow_t_s = (m->has & GC_K_S) ? m->s : c->cfg.glow_s;
        if (!(c->glow_t_s > 0) || c->glow_t_s > c->cfg.glow_s)
            return "s over the glow limit";
        c->cur_shot = 0;
        begin_ramp(c, GC_T_GLOW, vstart, vmax, rate);
        return NULL;
    case GC_CMD_DECAY:
        if ((e = test_ready(c)) != NULL)
            return e;
        if (!(m->v > 0) || m->v > GC_DECAY_V_MAX)
            return "v must be 0-1000";
        rate = (m->has & GC_K_RATE) ? m->rate : GC_RATE_DEF;
        if (!(rate > 0) || rate > GC_RATE_MAX)
            return "rate over 100 V/s";
        c->decay_v = m->v;
        c->cur_shot = 0;
        begin_ramp(c, GC_T_DECAY, 0, m->v, rate);
        return NULL;
    case GC_CMD_FILL: {
        if (c->state == GC_TRIP)
            return "tripped, reset first";
        bool from_armed = c->state == GC_ARMED && c->test == GC_T_NONE;
        if (c->state != GC_SAFE && !from_armed)
            return c->state == GC_ARMING ? "arming, wait" : "busy, stop first";
        if (!c->adc_ok || !c->pir_valid)
            return "gauge invalid";
        if (c->cfg.gauge2 && c->g2_bad)
            return "second gauge invalid";
        float ms = (m->has & GC_K_MS) ? m->ms : GC_FILL_MS_DEF;
        float gap = (m->has & GC_K_GAPMS) ? m->gap_ms : GC_FILL_GAP_DEF_MS;
        if (!(ms >= 1 && ms <= GC_FILL_MS_MAX))
            return "ms must be 1-200";
        if (!(gap >= GC_FILL_GAP_MIN_MS))
            return "gap_ms must be at least 1000";
        if (!(m->pa > 0) || m->pa > GC_P_FILL_LIMIT_PA)
            return "pa over 3 kPa";
        if (c->p_fill >= GC_P_FILL_LIMIT_PA)
            return "pressure already at 3 kPa";
        c->test = GC_T_FILL;
        c->state = GC_FILL;
        c->fill_from_armed = from_armed;
        c->fill_target = m->pa;
        c->fill_ms = (int)ms;
        c->fill_gap = (int)gap;
        c->fill_pulses = 0;
        c->pulse_on = false;
        c->t_pulse = c->now - (uint32_t)c->fill_gap;    /* first pulse at once */
        return NULL;
    }
    default:
        return "unknown cmd";
    }
}
