// fw-src: components/glow_core/src/gc_core.c components/glow_core/src/gc_proto.c
// fw-src: components/glow_plant/src/gp_plant.c
// fw-inc: components/glow_core/include components/glow_plant/include
/* Shots, series, glow, decay, the breakdown detector, the section 1 table,
 * and a negative-polarity module. */
#include <math.h>
#include <string.h>
#include "rig.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void test_section1_voltage_table(void)
{
    /* DESIGN.md section 1: V_b in volts. 0 marks a dash: no breakdown, or above 2 kV. */
    static const float p_pa[6] = { 10, 30, 100, 300, 1000, 3000 };
    static const struct { int gas; float gap; float v[6]; } row[6] = {
        { GC_GAS_AIR, 10, { 0, 1080, 210, 350, 760, 1750 } },
        { GC_GAS_AIR, 20, { 0, 210, 280, 530, 1280, 0 } },
        { GC_GAS_AR, 10, { 0, 0, 170, 210, 430, 960 } },
        { GC_GAS_AR, 20, { 0, 260, 180, 310, 710, 1650 } },
        { GC_GAS_HE, 10, { 0, 0, 0, 180, 160, 280 } },
        { GC_GAS_HE, 20, { 0, 0, 0, 140, 220, 450 } },
    };
    for (int i = 0; i < 6; i++)
        for (int j = 0; j < 6; j++) {
            float v = gp_paschen(row[i].gas, p_pa[j], row[i].gap);
            if (row[i].v[j] == 0) {
                TEST_ASSERT_TRUE_MESSAGE(v > 2000.0f, "a dash must be none or over 2 kV");
            } else {
                char m[64];
                snprintf(m, sizeof m, "row %d col %d: %.0f vs %.0f", i, j, v, row[i].v[j]);
                TEST_ASSERT_FLOAT_WITHIN_MESSAGE(0.035f * row[i].v[j], row[i].v[j], v, m);
            }
        }
}

static void test_section1_minimum_matches_theory(void)
{
    /* V_min = e B ln(1+1/g) / A at pd = e ln(1+1/g) / A */
    static const float A[3] = { 15, 12, 3 }, B[3] = { 365, 180, 34 }, G[3] = { 0.046f, 0.019f, 0.012f };
    for (int g = 0; g < 3; g++) {
        float l = logf(1.0f + 1.0f / G[g]);
        float vmin = 2.71828f * B[g] * l / A[g];
        float pd = 2.71828f * l / A[g];            /* Torr cm */
        float pa = pd * 133.322f;                  /* 10 mm = 1 cm */
        TEST_ASSERT_FLOAT_WITHIN(0.01f * vmin, vmin, gp_paschen(g, pa, 10.0f));
        TEST_ASSERT_TRUE(gp_paschen(g, pa * 0.7f, 10.0f) > vmin);
        TEST_ASSERT_TRUE(gp_paschen(g, pa * 1.4f, 10.0f) > vmin);
    }
}

static void test_shot_finds_breakdown(void)
{
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":25,\"vmax\":600}"));
    TEST_ASSERT_EQUAL_STRING("RAMP", gc_state_name(r.c.state));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 30000));
    TEST_ASSERT_EQUAL_STRING("breakdown", r.ev[0].end);
    TEST_ASSERT_EQUAL(GC_EV_SHOT, r.ev[0].kind);
    float vb = gp_paschen(GC_GAS_AIR, 100.0f, 10.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.05f * vb, vb, r.ev[0].vb);
    TEST_ASSERT_FLOAT_WITHIN(5.0f, 100.0f, r.ev[0].p_pa);
    rig_run(&r, 400);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
    TEST_ASSERT_FALSE_MESSAGE(r.out.dump_en, "dump closed after the shot");
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.ctrl_v);
    TEST_ASSERT_TRUE(r.bursts >= 150 && r.bursts <= 260);
    rig_run(&r, 3000);
    TEST_ASSERT_TRUE(r.pl.v < 50.0);
    TEST_ASSERT_EQUAL_INT(1, r.c.shots);
}

static void test_shot_without_breakdown_ends_at_vmax(void)
{
    rig_arm(&r);
    r.pl.p_pa = 10.0f;      /* air at 10 Pa: no breakdown below 2 kV */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":100,\"vmax\":500}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 30000));
    TEST_ASSERT_EQUAL_STRING("no_breakdown", r.ev[0].end);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 500.0f, r.ev[0].vb);
    rig_until_idle(&r, 2000);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
}

static void test_shot_refused_unless_armed_and_with_bad_numbers(void)
{
    TEST_ASSERT_EQUAL_STRING("not armed",
        rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":25,\"vmax\":600}"));
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING("rate must be positive",
        rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":0,\"vmax\":600}"));
    TEST_ASSERT_EQUAL_STRING("vstart must be below vmax",
        rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":700,\"rate\":25,\"vmax\":600}"));
}

static void test_series_runs_n_shots_and_waits_for_deionising(void)
{
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"series\",\"n\":3,\"vstart\":100,\"rate\":100,\"vmax\":600}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 3, 120000));
    TEST_ASSERT_TRUE(rig_until_idle(&r, 30000));
    TEST_ASSERT_EQUAL_INT(3, r.n_ev);
    for (int i = 0; i < 3; i++) {
        TEST_ASSERT_EQUAL_STRING("breakdown", r.ev[i].end);
        TEST_ASSERT_EQUAL_INT(i + 1, r.ev[i].n);
    }
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_INT(3, r.c.shots);
}

static void test_deion_time_blocks_the_next_test(void)
{
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":100,\"vmax\":600}");
    rig_until_events(&r, 1, 30000);
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("deionising, wait",
        rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":100,\"vmax\":600}"));
    rig_run(&r, 6000);
    TEST_ASSERT_EQUAL_STRING(NULL,
        rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":100,\"vmax\":600}"));
}

static void test_stop_ends_the_test_and_stays_armed(void)
{
    rig_arm(&r);
    r.pl.p_pa = 10.0f;
    rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":10,\"vmax\":1500}");
    rig_run(&r, 2000);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.ctrl_v);
    TEST_ASSERT_TRUE(r.pl.v < 50.0);
}

/* The detector wants a current over 100 uA on two samples in a row and a drop. */
static float g_drop;
static int g_n;
static void drop_hook(gc_inputs_t *in, uint32_t now)
{
    (void)now;
    if (g_n > 0)
        for (int k = 0; k < in->n; k++) {
            in->s[k].anode *= 1.0f - g_drop;
        }
    if (g_n > 0 && in->n > 0)
        g_n -= 1;
}

static void run_detector(int ticks, float drop)
{
    rig_arm(&r);
    r.pl.p_pa = 10.0f;      /* the plant never breaks down by itself */
    rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":400,\"rate\":1,\"vmax\":600}");
    rig_run(&r, 1500);
    g_drop = drop;
    g_n = ticks;
    r.hook = drop_hook;
    rig_run(&r, 200);
    r.hook = NULL;
}

static void test_detector_fires_on_a_sustained_drop(void)
{
    run_detector(20, 0.3f);
    TEST_ASSERT_TRUE(r.n_ev >= 1);
    TEST_ASSERT_EQUAL_STRING("breakdown", r.ev[0].end);
}

static void test_detector_ignores_a_single_sample(void)
{
    /* one tick has up to 4 samples: take one tick, and drop only the first sample of it */
    rig_arm(&r);
    r.pl.p_pa = 10.0f;
    rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":400,\"rate\":1,\"vmax\":600}");
    rig_run(&r, 1500);
    r.now++;
    gp_step(&r.pl, &r.out, &r.in);
    r.in.s[0].anode *= 0.5f;
    gc_step(&r.c, r.now, &r.in, &r.out);
    rig_run(&r, 200);
    TEST_ASSERT_EQUAL_INT(0, r.n_ev);
    TEST_ASSERT_EQUAL_STRING("RAMP", gc_state_name(r.c.state));
}

static void test_detector_ignores_a_small_drop(void)
{
    run_detector(100, 0.05f);   /* 5 percent is under the 15 percent threshold */
    TEST_ASSERT_EQUAL_INT(0, r.n_ev);
}

static void test_glow_holds_the_current_and_ends_at_s(void)
{
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"glow\",\"i_ma\":1,\"s\":4}"));
    TEST_ASSERT_TRUE(rig_until(&r, GC_GLOW, 30000));
    rig_until_events(&r, 2, 30000);
    TEST_ASSERT_TRUE(r.n_ev >= 2);
    gc_event_t g = r.ev[r.n_ev - 1];
    for (int i = 0; i < r.n_ev; i++)
        if (r.ev[i].kind == GC_EV_GLOW)
            g = r.ev[i];
    TEST_ASSERT_EQUAL(GC_EV_GLOW, g.kind);
    TEST_ASSERT_EQUAL_STRING("time", g.end);
    TEST_ASSERT_FLOAT_WITHIN(0.3f, 1.0f, g.i_ma);
    TEST_ASSERT_TRUE(g.v_glow > 150.0f && g.v_glow < 600.0f);
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
}

static void test_glow_refuses_over_limits(void)
{
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING("i_ma must be 0.05 up to the current limit",
        rig_cmd(&r, "{\"cmd\":\"glow\",\"i_ma\":8,\"s\":4}"));
    TEST_ASSERT_EQUAL_STRING("s over the glow limit",
        rig_cmd(&r, "{\"cmd\":\"glow\",\"i_ma\":1,\"s\":61}"));
}

static void test_decay_logs_the_discharge(void)
{
    rig_arm(&r);
    r.pl.p_pa = 10.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"decay\",\"v\":300}"));
    TEST_ASSERT_EQUAL_STRING("RAMP", gc_state_name(r.c.state));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 40000));
    TEST_ASSERT_EQUAL(GC_EV_DECAY, r.ev[0].kind);
    TEST_ASSERT_EQUAL_STRING("done", r.ev[0].end);
    TEST_ASSERT_TRUE(r.bursts > 8000);
    rig_until_idle(&r, 10000);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
}

static void test_set_values_checked_and_busy(void)
{
    TEST_ASSERT_EQUAL_STRING("ilim_ma must be 0-10", rig_cmd(&r, "{\"cmd\":\"set\",\"ilim_ma\":11}"));
    TEST_ASSERT_EQUAL_STRING("glow_s must be 0-300", rig_cmd(&r, "{\"cmd\":\"set\",\"glow_s\":301}"));
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"ilim_ma\":2,\"glow_s\":20}"));
    TEST_ASSERT_EQUAL_FLOAT(0.002f, r.c.cfg.ilim_a);
    TEST_ASSERT_EQUAL_FLOAT(20.0f, r.c.cfg.glow_s);
}

/* Polarity -1: the module's output is negative, firmware works on magnitudes. */
static void test_polarity_set_only_while_safe(void)
{
    TEST_ASSERT_EQUAL_STRING("polarity must be 1 or -1", rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":2}"));
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}"));
    TEST_ASSERT_EQUAL_FLOAT(-1.0f, r.c.cfg.polarity);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":1}"));
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING("polarity can only be set while SAFE",
        rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}"));
    TEST_ASSERT_EQUAL_FLOAT(1.0f, r.c.cfg.polarity);
    rig_cmd(&r, "{\"cmd\":\"disarm\"}");
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}"));
    /* and in TRIP */
    rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":1}");
    rig_arm(&r);
    rig_cmd(&r, "{\"cmd\":\"trip\"}");
    TEST_ASSERT_EQUAL_STRING("polarity can only be set while SAFE",
        rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}"));
}

static void test_polarity_negative_module_shot(void)
{
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}"));
    r.pl.polarity = -1.0f;
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":25,\"vmax\":600}"));
    float seen_min = 0;
    for (int i = 0; i < 30000 && r.n_ev < 1; i++) {
        rig_step(&r);
        if (r.in.s[0].out < seen_min)
            seen_min = r.in.s[0].out;
    }
    TEST_ASSERT_TRUE(r.n_ev >= 1);
    TEST_ASSERT_EQUAL_STRING("breakdown", r.ev[0].end);
    float vb = gp_paschen(GC_GAS_AIR, 100.0f, 10.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.05f * vb, vb, r.ev[0].vb);
    TEST_ASSERT_TRUE_MESSAGE(r.ev[0].vb > 0.0f, "reported magnitude is positive");
    TEST_ASSERT_TRUE_MESSAGE(seen_min < -0.05f, "the ADC pins really went negative");
    rig_run(&r, 4000);
    TEST_ASSERT_TRUE(r.c.out_v >= -5.0f);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
}

static void test_polarity_negative_module_glow_current_positive(void)
{
    rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}");
    r.pl.polarity = -1.0f;
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"glow\",\"i_ma\":1,\"s\":3}"));
    TEST_ASSERT_TRUE(rig_until(&r, GC_GLOW, 30000));
    rig_run(&r, 1500);
    TEST_ASSERT_FLOAT_WITHIN(0.4e-3f, 1e-3f, r.c.i_a);
    TEST_ASSERT_TRUE(r.c.out_v > 100.0f);
}

static void test_polarity_wrong_sign_never_reports_a_breakdown(void)
{
    /* configured +1 against a negative module: the readings are negative, the core must
     * not invent a breakdown; it ends with a trip or no breakdown */
    r.pl.polarity = -1.0f;
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":100,\"vmax\":500}");
    rig_run(&r, 15000);
    for (int i = 0; i < r.n_ev && i < 16; i++)
        TEST_ASSERT_TRUE(strcmp(r.ev[i].end, "breakdown") != 0);
    TEST_ASSERT_TRUE(r.c.state == GC_TRIP || r.c.state == GC_ARMED);
}

/* Calibration moves every voltage and current the trips use: SAFE only, narrow ranges. */
static void test_calibration_set_only_while_safe_and_in_range(void)
{
    TEST_ASSERT_EQUAL_STRING("ballast must be 180000-230000 ohm", rig_cmd(&r, "{\"cmd\":\"set\",\"ballast\":100000}"));
    TEST_ASSERT_EQUAL_STRING("ballast must be 180000-230000 ohm", rig_cmd(&r, "{\"cmd\":\"set\",\"ballast\":240000}"));
    TEST_ASSERT_EQUAL_STRING("div_out must be 1800-2200", rig_cmd(&r, "{\"cmd\":\"set\",\"div_out\":1000}"));
    TEST_ASSERT_EQUAL_STRING("div_anode must be 1800-2200", rig_cmd(&r, "{\"cmd\":\"set\",\"div_anode\":2300}"));
    TEST_ASSERT_EQUAL_FLOAT(204e3f, r.c.cfg.ballast);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"ballast\":205000,\"div_out\":1990,\"div_anode\":2010}"));
    TEST_ASSERT_EQUAL_FLOAT(205e3f, r.c.cfg.ballast);
    TEST_ASSERT_EQUAL_FLOAT(1990.0f, r.c.cfg.div_out);
    TEST_ASSERT_EQUAL_FLOAT(2010.0f, r.c.cfg.div_anode);
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING("calibration can only be set while SAFE",
        rig_cmd(&r, "{\"cmd\":\"set\",\"ballast\":200000}"));
    TEST_ASSERT_EQUAL_STRING("calibration can only be set while SAFE",
        rig_cmd(&r, "{\"cmd\":\"set\",\"div_out\":2001}"));
    TEST_ASSERT_EQUAL_FLOAT(205e3f, r.c.cfg.ballast);
    TEST_ASSERT_EQUAL_FLOAT(1990.0f, r.c.cfg.div_out);
    /* the operating limits stay settable while armed */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"ilim_ma\":4}"));
}

/* The Pirani model: the plant's gauge and the firmware's correction are one model, so
 * the corrected reading is the true pressure in every gas and at every pressure. */
static void test_pirani_correction_inverts_the_gauge_model(void)
{
    static const float ps[] = { 2.0f, 10.0f, 50.0f, 300.0f, 1000.0f, 3000.0f };
    static const gc_gas_t gs[] = { GC_GAS_AIR, GC_GAS_AR, GC_GAS_HE };
    for (size_t g = 0; g < 3; g++)
        for (size_t i = 0; i < sizeof ps / sizeof ps[0]; i++) {
            float rd = ps[i] / gc_pirani_factor(gs[g], ps[i]);
            TEST_ASSERT_FLOAT_WITHIN(0.002f * ps[i], ps[i], gc_pirani_true(gs[g], rd));
        }
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 1.6f, gc_pirani_factor(GC_GAS_AR, 10.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 2.59f, gc_pirani_factor(GC_GAS_AR, 3000.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.75f, gc_pirani_factor(GC_GAS_HE, 3000.0f));
    /* the fill ceiling factor stays on the safe side of the model at 3 kPa */
    TEST_ASSERT_TRUE(gc_gas_fill_factor(GC_GAS_AR) >= gc_pirani_factor(GC_GAS_AR, 3000.0f));
    TEST_ASSERT_TRUE(gc_gas_fill_factor(GC_GAS_HE) >= gc_pirani_factor(GC_GAS_HE, 3000.0f));
}

static void check_reported_pressure(const char *set, gc_gas_t gas, float p)
{
    rig_init(&r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, set));
    r.pl.gas = gas;
    r.pl.p_pa = p;
    rig_run(&r, 1000);
    TEST_ASSERT_FLOAT_WITHIN(0.04f * p, p, r.c.p_pa);
}

static void test_reported_pressure_is_the_true_pressure(void)
{
    check_reported_pressure("{\"cmd\":\"set\",\"gas\":\"ar\"}", GC_GAS_AR, 20.0f);
    check_reported_pressure("{\"cmd\":\"set\",\"gas\":\"ar\"}", GC_GAS_AR, 1000.0f);
    check_reported_pressure("{\"cmd\":\"set\",\"gas\":\"ar\"}", GC_GAS_AR, 2800.0f);
    check_reported_pressure("{\"cmd\":\"set\",\"gas\":\"he\"}", GC_GAS_HE, 1000.0f);
    check_reported_pressure("{\"cmd\":\"set\",\"gas\":\"air\"}", GC_GAS_AIR, 300.0f);
}

/* Lines the app did not take in time are counted, not lost silently. */
static void test_burst_overrun_is_counted(void)
{
    rig_arm(&r);
    r.pl.p_pa = 10.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"decay\",\"v\":300}"));
    TEST_ASSERT_EQUAL_UINT32(0, r.c.drops);
    r.stall_bursts = true;
    for (int i = 0; i < 40000 && r.c.burst_left <= 0; i++)
        rig_step(&r);
    TEST_ASSERT_TRUE_MESSAGE(r.c.burst_left > 0, "the decay log started");
    rig_run(&r, 2000);
    r.stall_bursts = false;
    rig_step(&r);
    TEST_ASSERT_UINT32_WITHIN(5, 2000 - GC_RING, r.c.drops);
    TEST_ASSERT_TRUE(r.bursts <= GC_RING);
    rig_until_idle(&r, 20000);
    TEST_ASSERT_EQUAL(GC_EV_DECAY, r.ev[0].kind);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
}

static void test_result_queue_overflow_is_counted(void)
{
    /* with nobody taking results, the ninth and tenth are dropped and counted */
    rig_cmd(&r, "{\"cmd\":\"set\",\"deion_s\":0}");
    rig_arm(&r);
    r.pl.p_pa = 10.0f;      /* no breakdown: each shot ends at vmax */
    r.stall_events = true;
    for (int k = 0; k < GC_EVQ + 2; k++) {
        TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":100,\"vmax\":150}"));
        TEST_ASSERT_TRUE(rig_until_idle(&r, 20000));
        rig_run(&r, 200);
    }
    TEST_ASSERT_EQUAL_UINT32(2, r.c.drops);
    r.stall_events = false;
    rig_step(&r);
    TEST_ASSERT_EQUAL_INT(GC_EVQ, r.n_ev);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_section1_voltage_table);
    RUN_TEST(test_section1_minimum_matches_theory);
    RUN_TEST(test_shot_finds_breakdown);
    RUN_TEST(test_shot_without_breakdown_ends_at_vmax);
    RUN_TEST(test_shot_refused_unless_armed_and_with_bad_numbers);
    RUN_TEST(test_series_runs_n_shots_and_waits_for_deionising);
    RUN_TEST(test_deion_time_blocks_the_next_test);
    RUN_TEST(test_stop_ends_the_test_and_stays_armed);
    RUN_TEST(test_detector_fires_on_a_sustained_drop);
    RUN_TEST(test_detector_ignores_a_single_sample);
    RUN_TEST(test_detector_ignores_a_small_drop);
    RUN_TEST(test_glow_holds_the_current_and_ends_at_s);
    RUN_TEST(test_glow_refuses_over_limits);
    RUN_TEST(test_decay_logs_the_discharge);
    RUN_TEST(test_set_values_checked_and_busy);
    RUN_TEST(test_polarity_set_only_while_safe);
    RUN_TEST(test_polarity_negative_module_shot);
    RUN_TEST(test_polarity_negative_module_glow_current_positive);
    RUN_TEST(test_polarity_wrong_sign_never_reports_a_breakdown);
    RUN_TEST(test_calibration_set_only_while_safe_and_in_range);
    RUN_TEST(test_pirani_correction_inverts_the_gauge_model);
    RUN_TEST(test_reported_pressure_is_the_true_pressure);
    RUN_TEST(test_burst_overrun_is_counted);
    RUN_TEST(test_result_queue_overflow_is_counted);
    return UNITY_END();
}
