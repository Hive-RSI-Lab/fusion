// fw-src: components/hts_core/src/hc_core.c components/hts_core/src/hc_proto.c
// fw-src: components/hts_plant/src/hp_plant.c components/hts_core/src/hc_conv.c
// fw-inc: components/hts_core/include components/hts_plant/include
/* The measurement sequences against the plant: the staircase that finds Ic,
 * the step test, the heater pulse, the calibration, and what each refuses. */
#include <math.h>
#include <stdio.h>
#include "rig.h"

void setUp(void) {}
void tearDown(void) {}

/* Ramp to 50 A, then 2 A stairs held 1 s: the stairs stop one past the
 * criterion, and a power-law fit to the points gives Ic and n back. */
static void test_staircase_finds_ic(void)
{
    rig_t r;
    rig_init(&r);
    rig_hold(&r, "{\"cmd\":\"ramp\",\"a\":50,\"aps\":20}");
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"staircase\",\"step\":2,\"a\":80,\"ms\":1000}"));
    TEST_ASSERT_TRUE_MESSAGE(rig_until_idle(&r, 60000), "staircase never ended");
    TEST_ASSERT_EQUAL_STRING("v_crit", r.c.test_end);
    TEST_ASSERT_EQUAL_INT(HC_F_NONE, r.c.fault);

    /* The bath is at 77.3 K, so the true Ic is 68.6 A: 52, 54, ... 70 A, and
     * 70 A gives 0.9 mV, past 1.5 x 0.55 mV. */
    TEST_ASSERT_EQUAL_INT(10, r.points);
    for (int i = 0; i < r.points; i++) {
        TEST_ASSERT_EQUAL_INT(i, r.pts[i].n);
        TEST_ASSERT_FLOAT_WITHIN(0.1f, 52.0f + 2.0f * (float)i, r.pts[i].i);
    }

    /* Fit log v = n log i + c over the points above 50 uV. */
    double sx = 0, sy = 0, sxx = 0, sxy = 0;
    int m = 0;
    for (int i = 0; i < r.points; i++) {
        if (r.pts[i].v < 50e-6f)
            continue;
        double x = log(r.pts[i].i), y = log(r.pts[i].v);
        sx += x; sy += y; sxx += x * x; sxy += x * y; m++;
    }
    TEST_ASSERT_GREATER_OR_EQUAL_INT(4, m);
    double n = (m * sxy - sx * sy) / (m * sxx - sx * sx);
    double c0 = (sy - n * sx) / m;
    double ic = exp((log(0.55e-3) - c0) / n);
    TEST_ASSERT_GREATER_THAN_FLOAT(1.5f * 0.55e-3f, r.pts[r.points - 1].v);
    TEST_ASSERT_LESS_THAN_FLOAT(1.5f * 0.55e-3f, r.pts[r.points - 2].v);
    float ic_true = r.pl.ic77_a * (92.0f - r.pl.t_bath_k) / 15.0f;
    TEST_ASSERT_FLOAT_WITHIN(1.0f, ic_true, (float)ic);
    TEST_ASSERT_FLOAT_WITHIN(3.0f, r.pl.n, (float)n);

    /* It ramps back down after the last stair. */
    TEST_ASSERT_TRUE(rig_until(&r, HC_ARMED, 30000));
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 0.0f, r.c.i_meas);
}

static void test_staircase_to_max_stops_at_max(void)
{
    rig_t r;
    rig_init(&r);
    rig_arm(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"staircase\",\"step\":5,\"a\":20,\"ms\":400}"));
    TEST_ASSERT_TRUE(rig_until_idle(&r, 60000));
    TEST_ASSERT_EQUAL_STRING("max", r.c.test_end);
    TEST_ASSERT_EQUAL_INT(4, r.points);     /* 5, 10, 15, 20 A */
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 20.0f, r.pts[3].i);
    TEST_ASSERT_EQUAL_INT(HC_F_NONE, r.c.fault);
}

/* A 20 A step at the fastest rate: one burst of fast lines covering the
 * ramp and the hold, with the compensated check off and no trip. */
static void test_step_test_bursts(void)
{
    rig_t r;
    rig_init(&r);
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.burst_lines = 0;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"step\",\"a\":30,\"ms\":1000}"));
    TEST_ASSERT_TRUE(rig_until_idle(&r, 10000));
    TEST_ASSERT_EQUAL_STRING("done", r.c.test_end);
    /* 20 A / 20 A/s + 200 ms + 1000 ms */
    TEST_ASSERT_INT_WITHIN(5, 2200, r.burst_lines);
    TEST_ASSERT_EQUAL_INT(HC_F_NONE, r.c.fault);
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
    TEST_ASSERT_FLOAT_WITHIN(0.2f, 30.0f, r.c.i_meas);
    TEST_ASSERT_EQUAL_FLOAT(r.cfg.ramp_aps, r.c.rate_lim);   /* back to normal */

    TEST_ASSERT_EQUAL_STRING("step size out of range",
                             rig_cmd(&r, "{\"cmd\":\"step\",\"a\":55}"));
    TEST_ASSERT_EQUAL_STRING("too long for one burst",
                             rig_cmd(&r, "{\"cmd\":\"step\",\"a\":40,\"ms\":5000}"));
}

/* Cal ramps to 10 A and back and fits L and the bridge ratio from it. */
static void test_cal_recovers_l_and_k(void)
{
    rig_t r;
    rig_init(&r);
    rig_arm(&r);
    /* start from wrong values so the fit has to move them */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"cal\",\"k\":3.5,\"l_uh\":400}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"cal\"}"));
    TEST_ASSERT_TRUE(rig_until_idle(&r, 20000));
    TEST_ASSERT_EQUAL_STRING("done", r.c.test_end);
    TEST_ASSERT_EQUAL_INT(1, r.points);
    TEST_ASSERT_EQUAL_INT(-1, r.last_pt.n);
    TEST_ASSERT_FLOAT_WITHIN(0.05f * r.pl.l_h, r.pl.l_h, r.c.cfg.l_h);
    TEST_ASSERT_FLOAT_WITHIN(0.05f / r.pl.f_half, 1.0f / r.pl.f_half, r.c.cfg.k_bridge);
    TEST_ASSERT_FLOAT_WITHIN(1e-9f, r.c.cfg.l_h, r.last_pt.l_h);
    TEST_ASSERT_EQUAL_STRING("ARMED", hc_state_name(r.c.state));

    char line[HC_RECORD_MAX];
    TEST_ASSERT_GREATER_THAN_size_t(0, hc_point(&r.c, line, sizeof(line)));
    TEST_ASSERT_EQUAL_STRING_LEN("{\"cal\":1,", line, 9);

    /* Not from a held current. */
    rig_cmd(&r, "{\"cmd\":\"set\",\"a\":5}");
    rig_until(&r, HC_HOLD, 10000);
    TEST_ASSERT_EQUAL_STRING("cal starts from zero current", rig_cmd(&r, "{\"cmd\":\"cal\"}"));
}

/* A coil with no current change gives no fit: cal fails, values unchanged. */
static void test_cal_fails_without_a_signal(void)
{
    rig_t r;
    rig_init(&r);
    r.pl.sw_stuck_off = false;
    rig_arm(&r);
    r.pl.f_half = 0.1f;     /* bridge ratio 10: outside 1..4 */
    float l0 = r.c.cfg.l_h, k0 = r.c.cfg.k_bridge;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"cal\"}"));
    rig_until_idle(&r, 20000);
    TEST_ASSERT_EQUAL_STRING("cal_failed", r.c.test_end);
    TEST_ASSERT_EQUAL_INT(0, r.points);
    TEST_ASSERT_EQUAL_FLOAT(l0, r.c.cfg.l_h);
    TEST_ASSERT_EQUAL_FLOAT(k0, r.c.cfg.k_bridge);
}

static void test_heater_rules(void)
{
    rig_t r;
    rig_init(&r);
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING("hold a current first",
                             rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":200}"));
    rig_cmd(&r, "{\"cmd\":\"set\",\"a\":10}");
    TEST_ASSERT_TRUE(rig_until(&r, HC_HOLD, 10000));
    TEST_ASSERT_EQUAL_STRING("pulse out of range", rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":0}"));
    TEST_ASSERT_EQUAL_STRING("pulse out of range",
                             rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":2001}"));
    r.c.cfg.heater_max_a = 5.0f;
    TEST_ASSERT_EQUAL_STRING("current above the heater test limit",
                             rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":200}"));
    r.c.cfg.heater_max_a = r.cfg.heater_max_a;

    /* A short pulse at low current: the heater is on for the pulse only,
     * the burst runs 2 s past it, and nothing trips. */
    r.burst_lines = 0;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":100}"));
    int on = 0;
    for (int i = 0; i < 3000 && r.c.test != HC_T_NONE; i++) {
        rig_step(&r);
        on += r.out.heater_on;
    }
    TEST_ASSERT_INT_WITHIN(2, 100, on);
    TEST_ASSERT_INT_WITHIN(5, 2100, r.burst_lines);
    TEST_ASSERT_EQUAL_STRING("done", r.c.test_end);
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
}

/* STOP ends the heater at once. */
static void test_stop_ends_the_heater(void)
{
    rig_t r;
    rig_init(&r);
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":1500}"));
    rig_run(&r, 50);
    TEST_ASSERT_TRUE(r.out.heater_on);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_step(&r);
    TEST_ASSERT_FALSE(r.out.heater_on);
    TEST_ASSERT_EQUAL_STRING("stopped", r.c.test_end);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.c.target);
}

/* While a test runs, everything that moves the current is refused, and STOP
 * ramps down. */
static void test_commands_refused_while_a_test_runs(void)
{
    rig_t r;
    rig_init(&r);
    rig_arm(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"staircase\",\"step\":2,\"a\":20}"));
    rig_run(&r, 300);
    static const char *const moves[] = {
        "{\"cmd\":\"set\",\"a\":5}", "{\"cmd\":\"ramp\",\"a\":5}",
        "{\"cmd\":\"staircase\",\"step\":2,\"a\":20}", "{\"cmd\":\"step\",\"a\":5}",
        "{\"cmd\":\"heater\",\"ms\":100}", "{\"cmd\":\"cal\"}",
    };
    for (unsigned i = 0; i < sizeof(moves) / sizeof(moves[0]); i++)
        TEST_ASSERT_EQUAL_STRING_MESSAGE("a test is running: stop first",
                                         rig_cmd(&r, moves[i]), moves[i]);
    TEST_ASSERT_EQUAL_STRING("busy", rig_cmd(&r, "{\"cmd\":\"cal\",\"k\":2}"));
    TEST_ASSERT_EQUAL_STRING("ramp to zero first", rig_cmd(&r, "{\"cmd\":\"disarm\"}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"status\"}"));

    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    TEST_ASSERT_EQUAL_INT(HC_T_NONE, r.c.test);
    TEST_ASSERT_EQUAL_STRING("stopped", r.c.test_end);
    TEST_ASSERT_TRUE(rig_until(&r, HC_ARMED, 10000));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"disarm\"}"));
    TEST_ASSERT_EQUAL_STRING("SAFE", hc_state_name(r.c.state));
}

static void test_staircase_needs_a_settled_start(void)
{
    rig_t r;
    rig_init(&r);
    TEST_ASSERT_EQUAL_STRING("not armed",
                             rig_cmd(&r, "{\"cmd\":\"staircase\",\"step\":2,\"a\":20}"));
    rig_arm(&r);
    rig_cmd(&r, "{\"cmd\":\"ramp\",\"a\":20}");
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("wait for the ramp to finish",
                             rig_cmd(&r, "{\"cmd\":\"staircase\",\"step\":2,\"a\":30}"));
    TEST_ASSERT_EQUAL_STRING("wait for the ramp to finish",
                             rig_cmd(&r, "{\"cmd\":\"step\",\"a\":10}"));
    TEST_ASSERT_TRUE(rig_until(&r, HC_HOLD, 10000));
    TEST_ASSERT_EQUAL_STRING("top current out of range",
                             rig_cmd(&r, "{\"cmd\":\"staircase\",\"step\":2,\"a\":20}"));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_staircase_finds_ic);
    RUN_TEST(test_staircase_to_max_stops_at_max);
    RUN_TEST(test_step_test_bursts);
    RUN_TEST(test_cal_recovers_l_and_k);
    RUN_TEST(test_cal_fails_without_a_signal);
    RUN_TEST(test_heater_rules);
    RUN_TEST(test_stop_ends_the_heater);
    RUN_TEST(test_commands_refused_while_a_test_runs);
    RUN_TEST(test_staircase_needs_a_settled_start);
    return UNITY_END();
}
