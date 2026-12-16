#include <math.h>
#include <string.h>
#include "fc_core.h"

enum { PH_GAS, PH_RAMP, PH_BACKOFF, PH_HOLD };

#define RESIDUAL_KV     2.0f    /* HV must be below this before enabling */
#define MIN_CEILING_KV  5.0f
/* Every enable starts here, not at zero: a dead HV_MON leaves the analog loop
 * at full output from the first volt of setpoint, so the monitor must be asked
 * for an answer at once. Below the discharge's strike voltage. */
#define ENABLE_STEP_KV  2.0f
#define GAS_BAND        0.20f
#define GAS_BAND_MS     2000
#define GAUGE_MS        100
#define PRESSURE_MS     100
#define OVERVOLT_MS     10
#define OVERCUR_MS      50
#define TRACK_MS        2000
#define HV_MON_MS       300
#define HV_MON_I_MS     50
#define DISAGREE_MS     2000
#define MAX_DT_MS       10      /* ramp and integrator never jump */
#define BLIND_MTORR     1.0f    /* with the valve wide open */
#define BLIND_MS        5000
/* HV_MON, I_MON and FAULT are read through the inverter's 12 V, which comes up
 * some time after the loop closes. Until then they are not readings. */
#define RD_SETTLE_MS    500
/* Loop-side switch test: EN_READBACK must stay low while the loop is open. It
 * can only be looked at while the inverter's 12 V is still up, 20 to 200 ms
 * after the loop opens. */
#define EN_OPEN_FROM_MS 20
#define EN_OPEN_TO_MS   200
#define EN_MISMATCH_MS  50

static bool hv_state(fc_state_t s)
{
    return s == FC_HV_RAMP || s == FC_RUN;
}

/* True once cond has held for ms. *since == 0 means not active. */
static bool held(uint32_t *since, bool cond, uint32_t now, uint32_t ms)
{
    if (!cond) {
        *since = 0;
        return false;
    }
    if (*since == 0)
        *since = now ? now : 1;
    return now - *since >= ms;
}

static void arc_history_clear(fc_t *c)
{
    c->hist_n = 0;
    c->hist_i = 0;
}

static void hv_off(fc_t *c)
{
    c->out.hv_enable = false;
    c->out.set_kv = 0.0f;
    c->out.lim_ma = 0.0f;
    c->out.valve = 0.0f;
    c->out.hv_warn = false;
    c->valve_i = 0.0f;
    c->in_band = false;
    arc_history_clear(c);
}

static void enter_fault(fc_t *c, fc_fault_t f)
{
    if (c->state == FC_FAULT)
        return;                     /* the first cause stays */
    c->state = FC_FAULT;
    c->fault = f;
    c->armed = false;
    hv_off(c);
}

/* End HV without a fault. The pump keeps running. */
static void stop_hv(fc_t *c, const char *why)
{
    hv_off(c);
    c->state = FC_PUMPDOWN;
    c->armed = false;
    c->t_ready = 0;
    c->note = why;
}

void fc_init(fc_t *c, const fc_config_t *cfg, bool abnormal_reset)
{
    memset(c, 0, sizeof(*c));
    c->cfg = *cfg;
    if (!(c->cfg.kv_max <= FC_KV_HARD_MAX))
        c->cfg.kv_max = FC_KV_HARD_MAX;
    /* a target at or above the trip could only end in an over-voltage fault */
    if (c->cfg.kv_max > fc_kv_trip(&c->cfg) - 1.0f)
        c->cfg.kv_max = fc_kv_trip(&c->cfg) - 1.0f;
    if (!(c->cfg.ma_max <= FC_MA_HARD_MAX))
        c->cfg.ma_max = FC_MA_HARD_MAX;
    c->state = FC_SAFE;
    c->p1 = c->p2 = -1.0f;
    c->p1_st = c->p2_st = FC_GAUGE_UNDER;
    c->note = "";
    if (abnormal_reset) {
        c->state = FC_FAULT;
        c->fault = FC_F_RESET;
    }
}

/* ---- counts ------------------------------------------------------------ */

static void count_pulses(fc_t *c, uint32_t now, uint32_t n, uint32_t gm)
{
    if (!c->stepped) {
        c->bkt_id = FC_BUCKETS;     /* so that "id - i" cannot go below 0 */
        c->bkt_ms = now;
        c->gm_ms = now;
    }
    uint32_t d = (now - c->bkt_ms) / 100;   /* correct across the ms wrap */
    if (d) {
        c->bkt_id += d;
        c->bkt_ms += d * 100;
        if (d > FC_BUCKETS)
            d = FC_BUCKETS;
        for (uint32_t k = 0; k < d; k++) {
            c->n_bkt[(c->bkt_id - k) % FC_BUCKETS] = 0;
            c->gm_bkt[(c->bkt_id - k) % FC_BUCKETS] = 0;
        }
    }
    uint32_t id = c->bkt_id;
    c->n_bkt[id % FC_BUCKETS] += n;
    c->gm_bkt[id % FC_BUCKETS] += gm;
    c->n_tot += n;
    c->gm_tot += gm;
    if (gm) {
        c->gm_seen = true;
        c->gm_ms = now;
    }
}

/* Sum of the last k complete 100 ms buckets. */
static uint32_t bucket_sum(const uint32_t *b, uint32_t id, uint32_t k)
{
    uint32_t s = 0;
    for (uint32_t i = 1; i <= k; i++)
        s += b[(id - i) % FC_BUCKETS];
    return s;
}

float fc_n_cps(const fc_t *c)
{
    return (float)bucket_sum(c->n_bkt, c->bkt_id, 10);
}

float fc_gm_cps(const fc_t *c)
{
    return (float)bucket_sum(c->gm_bkt, c->bkt_id, 10);
}

static float gm_cps_2s(const fc_t *c)
{
    return (float)bucket_sum(c->gm_bkt, c->bkt_id, 20) / 2.0f;
}

/* ---- arcs -------------------------------------------------------------- */

static bool arc_detect(fc_t *c, const fc_inputs_t *in)
{
    bool arc = false;

    if (!c->out.hv_enable) {
        arc_history_clear(c);
        return false;
    }
    if (in->fault_in)
        arc = true;
    if (c->hist_n) {
        float kv_top = 0.0f, ma_low = 1e9f;
        for (int i = 0; i < c->hist_n; i++)
            if (c->kv_hist[i] > kv_top)
                kv_top = c->kv_hist[i];
        /* current: compare with the previous two samples only */
        for (int k = 1; k <= 2 && k <= c->hist_n; k++) {
            float m = c->ma_hist[(c->hist_i + FC_ARC_HIST - k) % FC_ARC_HIST];
            if (m < ma_low)
                ma_low = m;
        }
        float drop = kv_top - in->kv;
        if (kv_top > c->cfg.arc_min_kv && drop > 5.0f &&
            drop > c->cfg.arc_drop_frac * kv_top)
            arc = true;
        if (in->ma - ma_low > c->cfg.arc_dma)
            arc = true;
    }
    if (in->ma >= c->cfg.ma_trip - 1.0f)
        arc = true;

    c->kv_hist[c->hist_i] = in->kv;
    c->ma_hist[c->hist_i] = in->ma;
    c->hist_i = (uint8_t)((c->hist_i + 1) % FC_ARC_HIST);
    if (c->hist_n < FC_ARC_HIST)
        c->hist_n++;
    return arc;
}

static void on_arc(fc_t *c, uint32_t now)
{
    float at_kv = c->out.set_kv;
    uint32_t recent = 0;

    c->arcs++;
    c->arc_times[c->arc_log_i] = now;
    c->arc_log_i = (uint8_t)((c->arc_log_i + 1) % FC_ARC_LOG);
    if (c->arc_log_n < FC_ARC_LOG)
        c->arc_log_n++;
    for (int i = 0; i < c->arc_log_n; i++)
        if (now - c->arc_times[i] < c->cfg.arc_window_ms)
            recent++;

    float ceiling = at_kv - c->cfg.arc_stepdown_kv;
    if (ceiling < c->ceiling_kv)
        c->ceiling_kv = ceiling;

    /* drop HV first, then decide */
    c->out.hv_enable = false;
    c->out.set_kv = 0.0f;
    c->out.lim_ma = 0.0f;
    arc_history_clear(c);

    if (recent > c->cfg.arc_retry_max || c->ceiling_kv < MIN_CEILING_KV) {
        enter_fault(c, FC_F_ARC);
        return;
    }
    c->state = FC_HV_RAMP;
    c->phase = PH_BACKOFF;
    c->phase_ms = now;
}

/* ---- gas --------------------------------------------------------------- */

static void valve_loop(fc_t *c, float dt_s)
{
    if (c->p2_st != FC_GAUGE_OK) {
        c->out.valve = 0.0f;
        return;
    }
    float err = c->p_sp - c->p2;
    c->valve_i += c->cfg.valve_ki * err * dt_s;
    c->valve_i = fminf(fmaxf(c->valve_i, 0.0f), c->cfg.valve_max);
    float duty = c->cfg.valve_kp * err + c->valve_i;
    c->out.valve = fminf(fmaxf(duty, 0.0f), c->cfg.valve_max);
}

/* ---- faults ------------------------------------------------------------ */

static void check_faults(fc_t *c, uint32_t now, uint32_t gap)
{
    const fc_config_t *k = &c->cfg;
    const fc_inputs_t *in = &c->in;
    bool hv = hv_state(c->state);
    bool watched = c->state != FC_SAFE && c->state != FC_FAULT;
    bool live = c->state != FC_FAULT;

    if (hv && gap > k->loop_max_gap_ms)
        enter_fault(c, FC_F_LOOP);
    if (hv && !in->interlock_closed)
        enter_fault(c, FC_F_INTERLOCK);

    /* EN_READBACK against the drive. Loop open: it must be low, and this is the
     * only time a shorted loop-side switch can be seen. Loop closed: it must be
     * the opposite of HV_ENABLE. */
    uint32_t open_ms = now - c->il_since;
    bool in_window = !in->interlock_closed && c->il_changed &&
                     open_ms >= EN_OPEN_FROM_MS && open_ms <= EN_OPEN_TO_MS;
    if (held(&c->t_en_open, in_window && in->en_readback, now, EN_MISMATCH_MS)) {
        c->en_open_bad = true;
        enter_fault(c, FC_F_EN_READBACK);
    }
    /* The window test passes when the readback was low for 50 ms inside the
     * window, never high in it, the closure before had shown it high, and the
     * window then ended with the loop still open and no short seen. Only
     * that, since the restart, lets the fusor arm. */
    if (held(&c->t_en_low, in_window && !in->en_readback, now, EN_MISMATCH_MS))
        c->en_win_low = true;
    if (in_window && in->en_readback)
        c->en_win_high = true;
    /* A low reading proves nothing unless the readback could have read high:
     * the closure before this opening must have shown it high with HV_ENABLE
     * low (12 V up, J_HV plugged in, loop-side switch closed). */
    if (in->interlock_closed && c->rd_valid && in->en_readback && !c->out.hv_enable)
        c->en_hi_seen = true;
    if (!in->interlock_closed && c->il_changed && open_ms > EN_OPEN_TO_MS &&
        c->en_win_low && !c->en_win_high && c->en_hi_seen && !c->en_open_bad)
        c->en_open_ok = true;
    c->en_drive_bad = false;
    if (c->rd_valid && in->en_readback == c->out.hv_enable)
        c->en_drive_bad = true;
    if (held(&c->t_en_drive, c->en_drive_bad, now, EN_MISMATCH_MS))
        enter_fault(c, FC_F_EN_READBACK);

    /* FAULT, HV_MON and I_MON are not readings while the loop is open or has
     * only just closed: the conditions below then see no condition. */
    bool rd = c->rd_valid;
    if (held(&c->t_faultline, live && rd && in->fault_in, now, k->inverter_fault_ms))
        enter_fault(c, FC_F_INVERTER);

    /* a NaN monitor reading counts as over */
    if (held(&c->t_overvolt, live && rd && !(in->kv <= fc_kv_trip(k)), now, OVERVOLT_MS))
        enter_fault(c, FC_F_OVERVOLT);
    if (held(&c->t_overcur, live && rd && !(in->ma <= k->ma_trip), now, OVERCUR_MS))
        enter_fault(c, FC_F_OVERCURRENT);
    if (held(&c->t_track, rd && c->out.hv_enable &&
             in->kv > c->out.set_kv + k->kv_track_margin, now, TRACK_MS))
        enter_fault(c, FC_F_OVERVOLT);
    if (held(&c->t_stuck, live && rd && !c->out.hv_enable && in->kv > k->stuck_kv,
             now, k->stuck_ms))
        enter_fault(c, FC_F_HV_STUCK);
    /* no voltage while asking for some: a broken monitor or a dead short */
    if (held(&c->t_mon, rd && c->out.hv_enable && c->out.set_kv > 1.0f &&
             in->kv < 0.5f, now, HV_MON_MS))
        enter_fault(c, FC_F_HV_MON);
    /* A glow discharge needs kilovolts, so current with none read means the
     * divider is not telling the truth, whatever the setpoint says. */
    if (held(&c->t_mon_i, rd && c->out.hv_enable && in->ma > 2.0f && in->kv < 1.0f,
             now, HV_MON_I_MS))
        enter_fault(c, FC_F_HV_MON);

    /* Gauges. While pumping down from air the P2 gauge is above full scale,
     * which is normal unless P1 already reads a good vacuum. */
    bool p1_bad = c->p1_st != FC_GAUGE_OK;
    bool p2_bad = c->p2_st != FC_GAUGE_OK;
    if (c->state == FC_PUMPDOWN && c->p2_st == FC_GAUGE_OVER &&
        !(c->p1_st == FC_GAUGE_OK && c->p1 < k->p_rough_ready * 0.5f))
        p2_bad = false;
    if (held(&c->t_gauge, watched && (p1_bad || p2_bad), now, GAUGE_MS))
        enter_fault(c, FC_F_GAUGE);
    if (held(&c->t_disagree,
             watched && c->p1_st == FC_GAUGE_OK && c->p2_st == FC_GAUGE_OK &&
             c->p2 < 1.0f && c->p1 > 500.0f, now, DISAGREE_MS))
        enter_fault(c, FC_F_GAUGE_DISAGREE);

    hv = hv_state(c->state);
    bool runaway = (c->p2_st == FC_GAUGE_OK && c->p2 > k->p_run_max) ||
                   (c->p1_st == FC_GAUGE_OK && c->p1 > k->p1_run_max);
    if (held(&c->t_press, hv && runaway, now, PRESSURE_MS))
        enter_fault(c, FC_F_PRESSURE);
    /* The valve is never wide open in normal running, so staying there means
     * an empty bottle, a blocked line or a gauge that no longer follows. A
     * gauge reading nothing while gas flows is caught sooner. */
    bool wide = hv && c->out.valve >= k->valve_max - 0.001f;
    if (held(&c->t_blind, wide && c->p2 < BLIND_MTORR, now, BLIND_MS))
        enter_fault(c, FC_F_GAS_FEED);
    if (held(&c->t_starve, wide, now, k->gas_starve_ms))
        enter_fault(c, FC_F_GAS_FEED);

    if (c->state != FC_FAULT && gm_cps_2s(c) > k->gm_trip_cps)
        enter_fault(c, FC_F_XRAY);
    if ((c->state == FC_READY || hv_state(c->state)) &&
        now - c->gm_ms >= k->gm_dead_ms)
        enter_fault(c, FC_F_GM_DEAD);

    if (hv_state(c->state) &&
        (int32_t)(now - c->host_ms) > (int32_t)k->host_timeout_ms)
        enter_fault(c, FC_F_HOST_LOST);
}

/* ---- states ------------------------------------------------------------ */

static bool vacuum_ready(const fc_t *c, float slack)
{
    return c->p1_st == FC_GAUGE_OK && c->p2_st == FC_GAUGE_OK &&
           c->p1 <= c->cfg.p_rough_ready * slack &&
           c->p2 <= c->cfg.p_ready * slack;
}

static void run_hv(fc_t *c, uint32_t now, float dt_s)
{
    const fc_config_t *k = &c->cfg;

    if (now - c->run_ms >= k->max_run_ms) {
        stop_hv(c, "max run time");
        return;
    }
    if (arc_detect(c, &c->in)) {
        on_arc(c, now);
        if (c->state == FC_FAULT)
            return;
    }
    valve_loop(c, dt_s);

    switch (c->phase) {
    case PH_GAS: {
        bool band = c->p2_st == FC_GAUGE_OK &&
                    fabsf(c->p2 - c->p_sp) <= GAS_BAND * c->p_sp;
        if (!band)
            c->in_band = false;
        else if (!c->in_band) {
            c->in_band = true;
            c->band_since = now;
        }
        if (c->in_band && now - c->band_since >= GAS_BAND_MS &&
            now - c->run_ms >= k->warn_ms &&
            c->in.kv < RESIDUAL_KV && !c->in.fault_in) {
            c->phase = PH_RAMP;
            c->phase_ms = now;
            c->out.hv_warn = false;
            c->out.hv_enable = true;
            c->out.lim_ma = c->target_ma;
            c->out.set_kv = ENABLE_STEP_KV;
        } else if (now - c->phase_ms >= k->gas_timeout_ms) {
            enter_fault(c, FC_F_GAS_FEED);
        }
        break;
    }
    case PH_BACKOFF:
        if (now - c->phase_ms >= k->arc_backoff_ms && c->in.kv < MIN_CEILING_KV &&
            !c->in.fault_in) {
            c->phase = PH_RAMP;
            c->phase_ms = now;
            c->out.hv_enable = true;
            c->out.lim_ma = c->target_ma;
            c->out.set_kv = ENABLE_STEP_KV;
        }
        break;
    case PH_RAMP:
    case PH_HOLD: {
        float goal = fminf(c->target_kv, c->ceiling_kv);
        c->out.lim_ma = c->target_ma;
        if (c->out.set_kv < goal) {
            c->out.set_kv = fminf(goal, c->out.set_kv + k->ramp_up_kv_s * dt_s);
            c->phase = PH_RAMP;
            c->state = FC_HV_RAMP;
        } else if (c->out.set_kv > goal) {
            c->out.set_kv = fmaxf(goal, c->out.set_kv - k->ramp_down_kv_s * dt_s);
        }
        if (c->out.set_kv == goal) {
            c->phase = PH_HOLD;
            c->state = FC_RUN;
        }
        break;
    }
    }
}

void fc_step(fc_t *c, uint32_t now, const fc_inputs_t *in, fc_outputs_t *out)
{
    uint32_t gap = c->stepped ? now - c->now : 0;
    float dt_s = (float)(gap > MAX_DT_MS ? MAX_DT_MS : gap) / 1000.0f;

    c->in = *in;
    c->now = now;
    c->p1_st = fc_gauge_read(&c->cfg.p1, in->p1_v, &c->p1);
    c->p2_st = fc_gauge_read(&c->cfg.p2, in->p2_v, &c->p2);
    count_pulses(c, now, in->n_pulses, in->gm_pulses);
    c->stepped = true;

    /* loop state: readings are valid once it has been closed for RD_SETTLE_MS */
    if (c->il_since == 0) {
        c->il_prev = in->interlock_closed;
        c->il_since = now ? now : 1;
    } else if (in->interlock_closed != c->il_prev) {
        c->il_prev = in->interlock_closed;
        c->il_since = now ? now : 1;
        c->il_changed = true;
        c->en_win_low = false;
        c->en_win_high = false;
        if (in->interlock_closed)
            c->en_hi_seen = false;
    }
    /* Sticky once settled: the elapsed time wraps after 49.7 days of uptime,
     * and readings must not drop out while the loop stays closed. */
    if (!in->interlock_closed)
        c->rd_valid = false;
    else if (!c->rd_valid && now - c->il_since >= RD_SETTLE_MS)
        c->rd_valid = true;

    if (c->armed && (now - c->armed_ms >= c->cfg.arm_timeout_ms ||
                     !in->interlock_closed || c->state != FC_READY))
        c->armed = false;

    check_faults(c, now, gap);

    switch (c->state) {
    case FC_SAFE:
    case FC_FAULT:
        hv_off(c);
        break;
    case FC_PUMPDOWN:
        hv_off(c);
        if (held(&c->t_ready, vacuum_ready(c, 1.0f), now, c->cfg.ready_hold_ms)) {
            c->state = FC_READY;
            c->t_ready = 0;
        }
        break;
    case FC_READY:
        hv_off(c);
        if (!vacuum_ready(c, 2.0f)) {
            c->state = FC_PUMPDOWN;
            c->armed = false;
        }
        break;
    case FC_HV_RAMP:
    case FC_RUN:
        run_hv(c, now, dt_s);
        break;
    }
    *out = c->out;
}

void fc_outputs(const fc_t *c, fc_outputs_t *out)
{
    *out = c->out;
}

/* ---- commands ---------------------------------------------------------- */

static const char *check_setpoints(const fc_t *c, const fc_cmd_t *cmd)
{
    /* written so that NaN is rejected */
    if (cmd->has_kv && !(cmd->kv >= MIN_CEILING_KV && cmd->kv <= c->cfg.kv_max))
        return "kv out of range";
    if (cmd->has_ma && !(cmd->ma > 0.0f && cmd->ma <= c->cfg.ma_max))
        return "ma out of range";
    if (cmd->has_mtorr &&
        !(cmd->mtorr >= c->cfg.p_sp_min && cmd->mtorr <= c->cfg.p_sp_max))
        return "mtorr out of range";
    return NULL;
}

/* Why arming, starting and reset must wait, or NULL. */
static const char *en_blocks(const fc_t *c)
{
    if (c->en_open_bad)
        return "enable switch shorted";
    if (c->en_drive_bad)
        return "enable readback mismatch";
    if (!c->rd_valid)
        return "readings invalid";
    return NULL;
}

/* Arming and starting also need the loop-open test passed since the restart,
 * which is the only look at a loop-side switch shorted before power-up. */
static const char *en_arm_blocks(const fc_t *c)
{
    const char *en = en_blocks(c);
    if (en)
        return en;
    if (!c->en_open_ok)
        return "open the interlock loop once";
    return NULL;
}

static const char *start(fc_t *c, const fc_cmd_t *cmd, uint32_t now)
{
    if (c->state != FC_READY)
        return "not ready";
    if (!c->armed || now - c->armed_ms >= c->cfg.arm_timeout_ms)
        return "not armed";
    if (!c->in.interlock_closed)
        return "interlock open";
    const char *en = en_arm_blocks(c);
    if (en)
        return en;
    if (c->in.fault_in)
        return "inverter fault line active";
    if (!vacuum_ready(c, 2.0f))
        return "vacuum not ready";
    if (!c->gm_seen || now - c->gm_ms >= c->cfg.gm_dead_ms)
        return "no GM pulses";
    if (!cmd->has_kv)
        return "kv required";
    const char *e = check_setpoints(c, cmd);
    if (e)
        return e;

    c->target_kv = cmd->kv;
    c->target_ma = cmd->has_ma ? cmd->ma : c->cfg.ma_default;
    c->p_sp = cmd->has_mtorr ? cmd->mtorr : c->cfg.p_sp_default;
    c->ceiling_kv = c->cfg.kv_max;
    c->state = FC_HV_RAMP;
    c->phase = PH_GAS;
    c->out.hv_warn = true;
    c->phase_ms = now;
    c->run_ms = now;
    c->in_band = false;
    c->valve_i = 0.0f;
    c->armed = false;
    c->note = "";
    return NULL;
}

static const char *reset_fault(fc_t *c)
{
    if (c->state != FC_FAULT)
        return "not in fault";
    /* with the loop open HV_MON reads 0 whatever the HV is */
    const char *en = en_blocks(c);
    if (en)
        return en;
    if (c->in.fault_in)
        return "inverter fault line active";
    if (!(c->in.kv < c->cfg.stuck_kv))
        return "HV still present";
    if (gm_cps_2s(c) > c->cfg.gm_trip_cps)
        return "radiation still high";
    c->fault = FC_F_NONE;
    c->state = c->out.pump_on ? FC_PUMPDOWN : FC_SAFE;
    c->arc_log_n = c->arc_log_i = 0;
    c->t_ready = 0;
    c->gm_ms = c->now;      /* a dead monitor faults again after the timeout */
    c->gm_seen = false;     /* and start needs a fresh pulse */
    c->note = "";
    return NULL;
}

const char *fc_command(fc_t *c, const fc_cmd_t *cmd, fc_src_t src, uint32_t now)
{
    if (src == FC_SRC_USB) {
        c->host_seen = true;
        c->host_ms = now;
    } else if (cmd->type != FC_CMD_STOP && cmd->type != FC_CMD_OFF &&
               cmd->type != FC_CMD_PING) {
        return "read-only over TCP";
    }

    switch (cmd->type) {
    case FC_CMD_PING:
        return NULL;
    case FC_CMD_STOP:
        c->armed = false;
        if (hv_state(c->state))
            stop_hv(c, "stop command");
        return NULL;
    case FC_CMD_OFF:
        hv_off(c);
        c->armed = false;
        c->out.pump_on = false;
        if (c->state != FC_FAULT)
            c->state = FC_SAFE;
        return NULL;
    case FC_CMD_PUMP:
        if (cmd->on) {
            if (c->state == FC_FAULT)
                return "in fault";
            if (c->state == FC_SAFE) {
                c->state = FC_PUMPDOWN;
                c->t_ready = 0;
            }
            c->out.pump_on = true;
        } else {
            if (hv_state(c->state))
                return "stop first";
            c->out.pump_on = false;
            c->armed = false;
            if (c->state != FC_FAULT)
                c->state = FC_SAFE;
        }
        return NULL;
    case FC_CMD_ARM:
        if (c->state != FC_READY)
            return "not ready";
        if (!c->in.interlock_closed)
            return "interlock open";
        const char *en = en_arm_blocks(c);
        if (en)
            return en;
        c->armed = true;
        c->armed_ms = now;
        return NULL;
    case FC_CMD_START:
        return start(c, cmd, now);
    case FC_CMD_SET: {
        if (!hv_state(c->state))
            return "HV is off";
        const char *e = check_setpoints(c, cmd);
        if (e)
            return e;
        if (cmd->has_kv)
            c->target_kv = cmd->kv;
        if (cmd->has_ma)
            c->target_ma = cmd->ma;
        if (cmd->has_mtorr)
            c->p_sp = cmd->mtorr;
        return NULL;
    }
    case FC_CMD_RESET:
        return reset_fault(c);
    }
    return "unknown command";
}

const char *fc_state_name(fc_state_t s)
{
    static const char *const n[] = {
        "SAFE", "PUMPDOWN", "READY", "HV_RAMP", "RUN", "FAULT",
    };
    return (unsigned)s < sizeof(n) / sizeof(n[0]) ? n[s] : "?";
}

const char *fc_fault_name(fc_fault_t f)
{
    static const char *const n[] = {
        "none", "reset", "interlock", "arc", "inverter", "overvolt",
        "overcurrent", "hv_stuck", "hv_monitor", "gauge", "gauge_disagree",
        "pressure", "gas_feed", "xray", "gm_dead", "host_lost", "loop",
        "en_readback",
    };
    return (unsigned)f < sizeof(n) / sizeof(n[0]) ? n[f] : "?";
}
