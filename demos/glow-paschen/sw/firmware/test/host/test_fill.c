// fw-src: components/glow_core/src/gc_core.c components/glow_core/src/gc_proto.c
// fw-src: components/glow_plant/src/gp_plant.c
// fw-inc: components/glow_core/include components/glow_plant/include
/* Fill limits: pulse length, spacing, the 3 kPa ceiling, the pulse cap. */
#include <math.h>
#include <string.h>
#include "rig.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void test_fill_pulse_length_and_spacing(void)
{
    r.pl.p_pa = 5.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":60,\"ms\":50,\"gap_ms\":1500}"));
    TEST_ASSERT_EQUAL_STRING("FILL", gc_state_name(r.c.state));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 60000));
    TEST_ASSERT_TRUE(r.n_pulses >= 2);
    TEST_ASSERT_TRUE(r.pulse_ms >= 49 && r.pulse_ms <= 52);
    for (int i = 1; i < r.n_pulses && i < 64; i++)
        TEST_ASSERT_TRUE(r.pulse_t[i] - r.pulse_t[i - 1] >= 1500);
    TEST_ASSERT_EQUAL(GC_EV_FILL, r.ev[0].kind);
    TEST_ASSERT_EQUAL_STRING("target", r.ev[0].end);
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
    TEST_ASSERT_FALSE(r.out.sol1 || r.out.sol2);
}

static void test_fill_refuses_short_spacing_and_long_pulses(void)
{
    r.pl.p_pa = 5.0f;
    TEST_ASSERT_EQUAL_STRING("gap_ms must be at least 1000",
        rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":60,\"gap_ms\":500}"));
    TEST_ASSERT_EQUAL_STRING("ms must be 1-200",
        rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":60,\"ms\":250}"));
    TEST_ASSERT_EQUAL_STRING("ms must be 1-200",
        rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":60,\"ms\":0}"));
    rig_run(&r, 500);
    TEST_ASSERT_EQUAL_INT(0, r.n_pulses);
}

static void test_fill_refuses_target_over_3kpa(void)
{
    r.pl.p_pa = 5.0f;
    TEST_ASSERT_EQUAL_STRING("pa over 3 kPa", rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3001}"));
    TEST_ASSERT_EQUAL_STRING("pa over 3 kPa", rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":0}"));
    rig_run(&r, 500);
    TEST_ASSERT_EQUAL_INT(0, r.n_pulses);
}

static void test_fill_refused_when_already_at_3kpa(void)
{
    r.pl.p_pa = 3100.0f;
    rig_run(&r, 800);
    TEST_ASSERT_EQUAL_STRING("pressure already at 3 kPa", rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3000}"));
}

static void test_fill_refused_with_bad_gauge(void)
{
    r.pl.pir_fault = 1;
    rig_run(&r, 800);
    /* the gauge fault trips the core, and a fill is refused either way */
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":100}"));
    rig_run(&r, 500);
    TEST_ASSERT_EQUAL_INT(0, r.n_pulses);
}

static void test_fill_stops_at_3kpa_with_large_pulses(void)
{
    r.pl.p_pa = 2000.0f;
    rig_run(&r, 800);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3000,\"ms\":200,\"gap_ms\":1000}"));
    float pmax = 0;
    for (int i = 0; i < 60000 && r.c.state == GC_FILL; i++) {
        rig_step(&r);
        if (r.pl.p_pa > pmax)
            pmax = r.pl.p_pa;
    }
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
    TEST_ASSERT_TRUE(pmax >= 2900.0f);
    TEST_ASSERT_TRUE_MESSAGE(pmax < 3300.0f, "overshoot is under one pulse");
    TEST_ASSERT_TRUE(r.n_pulses <= 50);
    TEST_ASSERT_TRUE(!strcmp(r.ev[0].end, "target") || !strcmp(r.ev[0].end, "limit"));
}

static void test_fill_cap_of_50_pulses(void)
{
    r.pl.p_pa = 5.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3000,\"ms\":10,\"gap_ms\":1000}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 70000));
    TEST_ASSERT_EQUAL_INT(50, r.n_pulses);
    TEST_ASSERT_EQUAL_STRING("pulses", r.ev[0].end);
    TEST_ASSERT_EQUAL_INT(50, r.ev[0].n);
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_INT(50, r.n_pulses);
    /* a new command starts a new count */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3000,\"ms\":10,\"gap_ms\":1000}"));
}

static void test_fill_in_argon_uses_the_corrected_gauge(void)
{
    /* the Pirani under-reads in argon; the fill must stop before the true pressure passes 3 kPa */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"gas\":\"ar\"}"));
    r.pl.gas = GC_GAS_AR;
    r.pl.p_pa = 1500.0f;
    rig_run(&r, 800);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3000,\"ms\":200,\"gap_ms\":1000}"));
    float pmax = 0;
    for (int i = 0; i < 60000 && r.c.state == GC_FILL; i++) {
        rig_step(&r);
        if (r.pl.p_pa > pmax)
            pmax = r.pl.p_pa;
    }
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
    TEST_ASSERT_TRUE_MESSAGE(pmax < 3300.0f, "true pressure stays near the 3 kPa ceiling");
}

static void test_fill_stops_when_the_host_is_lost(void)
{
    r.pl.p_pa = 5.0f;
    rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3000,\"ms\":10,\"gap_ms\":1000}");
    rig_run(&r, 1500);
    r.ping = false;
    rig_run(&r, 6000);
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
    TEST_ASSERT_FALSE(r.out.sol1 || r.out.sol2);
    TEST_ASSERT_EQUAL_STRING("host", r.ev[0].end);
}

static void test_fill_stops_on_the_stop_command(void)
{
    r.pl.p_pa = 5.0f;
    rig_cmd(&r, "{\"cmd\":\"fill\",\"pa\":3000,\"ms\":10,\"gap_ms\":1000}");
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_run(&r, 300);
    TEST_ASSERT_FALSE(r.out.sol1 || r.out.sol2);
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_fill_pulse_length_and_spacing);
    RUN_TEST(test_fill_refuses_short_spacing_and_long_pulses);
    RUN_TEST(test_fill_refuses_target_over_3kpa);
    RUN_TEST(test_fill_refused_when_already_at_3kpa);
    RUN_TEST(test_fill_refused_with_bad_gauge);
    RUN_TEST(test_fill_stops_at_3kpa_with_large_pulses);
    RUN_TEST(test_fill_cap_of_50_pulses);
    RUN_TEST(test_fill_in_argon_uses_the_corrected_gauge);
    RUN_TEST(test_fill_stops_when_the_host_is_lost);
    RUN_TEST(test_fill_stops_on_the_stop_command);
    return UNITY_END();
}
