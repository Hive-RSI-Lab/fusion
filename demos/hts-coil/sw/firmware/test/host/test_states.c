// fw-src: components/hts_core/src/hc_core.c components/hts_core/src/hc_proto.c
// fw-src: components/hts_plant/src/hp_plant.c components/hts_core/src/hc_conv.c
// fw-inc: components/hts_core/include components/hts_plant/include
/* Normal operation: power-up, arming, ramps, the profile, reset. */
#include <math.h>
#include "rig.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void test_boots_safe_with_the_latch_tripped(void)
{
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("SAFE", hc_state_name(r.c.state));
    TEST_ASSERT_TRUE(r.in.tripped);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.i_set);
    TEST_ASSERT_FALSE(r.out.heater_on);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.fan);
}

static void test_abnormal_reboot_starts_in_trip(void)
{
    hc_init(&r.c, &r.cfg, true, r.now);
    TEST_ASSERT_EQUAL_STRING("TRIP", hc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("reboot", hc_fault_name(r.c.fault));
    TEST_ASSERT_EQUAL_STRING("tripped: send reset", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 10);
    TEST_ASSERT_EQUAL_STRING("current still flowing", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 1000);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_arm(&r);
}

static void test_arm_needs_the_button_first(void)
{
    TEST_ASSERT_EQUAL_STRING("latch tripped: press RESET on the board",
                             rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_arm(&r);
    TEST_ASSERT_TRUE(r.in.sw_on);
    TEST_ASSERT_EQUAL_STRING("already armed", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_arm_refuses_each_bad_condition(void)
{
    rig_button(&r);
    r.pl.loop_open = true;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("latch tripped: press RESET on the board",
                             rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.loop_open = false;
    rig_button(&r);

    r.pl.rtd_fault = true;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("coil thermometer fault", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.rtd_fault = false;

    r.pl.t_coil = 200.0f;
    r.pl.out_of_bath = true;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("coil not in liquid nitrogen", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.out_of_bath = false;
    r.pl.t_coil = r.pl.t_zone = r.pl.t_bath_k;

    r.pl.vref_v = 2.6f;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("reference out of range", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.vref_v = 2.5f;

    r.pl.t_hs = 55.0f;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("heatsink hot", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.t_hs = 22.0f;

    r.pl.vbat_offset_v = -0.35f;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("cell low", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.vbat_offset_v = 0.0f;

    r.pl.sw_stuck_off = true;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("series switch reads off", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.sw_stuck_off = false;

    rig_run(&r, 2);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_set_needs_arming(void)
{
    TEST_ASSERT_EQUAL_STRING("not armed", rig_cmd(&r, "{\"cmd\":\"set\",\"a\":10}"));
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING("current out of range", rig_cmd(&r, "{\"cmd\":\"set\",\"a\":91}"));
    TEST_ASSERT_EQUAL_STRING("current out of range", rig_cmd(&r, "{\"cmd\":\"set\",\"a\":-1}"));
    TEST_ASSERT_EQUAL_STRING("rate out of range",
                             rig_cmd(&r, "{\"cmd\":\"ramp\",\"a\":10,\"aps\":25}"));
    TEST_ASSERT_EQUAL_STRING("rate out of range",
                             rig_cmd(&r, "{\"cmd\":\"ramp\",\"a\":10,\"aps\":0}"));
}

static void test_ramp_holds_and_comes_back_to_armed(void)
{
    rig_arm(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"a\":40}"));
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("RAMP", hc_state_name(r.c.state));
    TEST_ASSERT_TRUE(rig_until(&r, HC_HOLD, 10000));   /* 40 A at 5 A/s: 8 s */
    TEST_ASSERT_UINT32_WITHIN(400, 1000 + 5 + 8000 + 130, r.now - 5);
    rig_run(&r, 500);
    TEST_ASSERT_FLOAT_WITHIN(0.2f, 40.0f, r.c.i_lp);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 40.0f * 0.230e-3f / 1e-3f, r.in.hall_t * 1e3f);
    TEST_ASSERT_TRUE(r.out.fan > 0.0f);
    TEST_ASSERT_EQUAL_STRING("ramp to zero first", rig_cmd(&r, "{\"cmd\":\"disarm\"}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"a\":0}"));
    TEST_ASSERT_TRUE(rig_until(&r, HC_ARMED, 10000));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"disarm\"}"));
    TEST_ASSERT_EQUAL_STRING("SAFE", hc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.i_set);
}

/* The setpoint never changes rate faster than the acceleration limit, so
 * L dI/dt has no steps for the detectors to see. */
static void test_profile_is_rate_and_acceleration_limited(void)
{
    rig_arm(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ramp\",\"a\":30,\"aps\":20}"));
    float prev = r.out.i_set, prate = 0.0f, max_rate = 0.0f, max_acc = 0.0f;
    for (int i = 0; i < 4000; i++) {
        rig_step(&r);
        float rate = (r.out.i_set - prev) / 1e-3f;
        max_rate = fmaxf(max_rate, fabsf(rate));
        if (r.c.state == HC_RAMP)   /* not the sub-mA snap onto the target */
            max_acc = fmaxf(max_acc, fabsf(rate - prate) / 1e-3f);
        prev = r.out.i_set;
        prate = rate;
    }
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 20.0f, max_rate);
    TEST_ASSERT_TRUE_MESSAGE(max_acc <= 201.0f, "acceleration over 200 A/s2");
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_FLOAT(30.0f, r.out.i_set);
    TEST_ASSERT_EQUAL_STRING("none", hc_fault_name(r.c.fault));
}

static void test_ramp_to_90_a_and_back_without_a_false_trip(void)
{
    rig_arm(&r);
    /* above Ic the coil is resistive: the plant's coil is replaced by a
     * better one so the full range can be checked for false trips */
    r.pl.ic77_a = 200.0f;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ramp\",\"a\":90,\"aps\":20}"));
    TEST_ASSERT_TRUE(rig_until(&r, HC_HOLD, 10000));
    rig_run(&r, 2000);
    /* the plant decodes the DAC code with the board's own divider, so a
     * wrong full scale in the firmware shows up here as a low current */
    TEST_ASSERT_EQUAL_STRING("none", hc_fault_name(r.c.fault));
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 45.2f, r.in.i1);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ramp\",\"a\":0,\"aps\":20}"));
    TEST_ASSERT_TRUE(rig_until(&r, HC_ARMED, 10000));
    TEST_ASSERT_EQUAL_STRING("none", hc_fault_name(r.c.fault));
}

static void test_stop_ramps_down_and_ends_a_test(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":20}");
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"staircase\",\"step\":2,\"a\":30}"));
    rig_run(&r, 300);
    TEST_ASSERT_EQUAL_STRING("a test is running: stop first",
                             rig_cmd(&r, "{\"cmd\":\"set\",\"a\":5}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    TEST_ASSERT_EQUAL_STRING("stopped", r.c.test_end);
    TEST_ASSERT_TRUE(rig_until(&r, HC_ARMED, 10000));
}

static void test_operator_trip_and_reset(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":20}");
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"trip\"}"));
    rig_expect_trip(&r, HC_F_OPERATOR, 5);
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL_STRING("current still flowing", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_expect_empty(&r, 1000);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_STRING("SAFE", hc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("not tripped", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    /* the latch still needs the button */
    TEST_ASSERT_EQUAL_STRING("latch tripped: press RESET on the board",
                             rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_arm(&r);
}

/* A firmware trip opens the latch, and the firmware cannot close it. */
static void test_trip_request_holds_the_latch(void)
{
    rig_arm(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"trip\"}"));
    rig_run(&r, 5);
    TEST_ASSERT_TRUE(r.pl.latch_tripped);
    hp_plant_reset_button(&r.pl, &r.out);
    rig_run(&r, 2);
    TEST_ASSERT_TRUE(r.pl.latch_tripped);   /* trip_req still high */
}

static void test_watchdog_kicks_every_10_ms(void)
{
    int edges = 0;
    bool last = r.out.wdog_kick;
    for (int i = 0; i < 1000; i++) {
        rig_step(&r);
        if (r.out.wdog_kick != last)
            edges++;
        last = r.out.wdog_kick;
    }
    TEST_ASSERT_INT_WITHIN(1, 100, edges);
}

static void test_clock_wrap_does_not_trip(void)
{
    rig_init_at(&r, 0xFFFFFFFFu - 6000);
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    rig_run(&r, 10000);
    TEST_ASSERT_TRUE(r.now < 10000);
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"step\",\"a\":15,\"ms\":500}"));
    rig_run(&r, 100);
    TEST_ASSERT_TRUE(hc_bursting(&r.c));
    TEST_ASSERT_TRUE(rig_until_idle(&r, 5000));
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
}

static void test_fan_follows_the_heatsink(void)
{
    rig_run(&r, 10);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.fan);
    r.pl.t_hs = 40.0f;
    rig_run(&r, 5);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.6f, r.out.fan);
    r.pl.t_hs = 22.0f;
    rig_arm(&r);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.3f, r.out.fan);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_boots_safe_with_the_latch_tripped);
    RUN_TEST(test_abnormal_reboot_starts_in_trip);
    RUN_TEST(test_arm_needs_the_button_first);
    RUN_TEST(test_arm_refuses_each_bad_condition);
    RUN_TEST(test_set_needs_arming);
    RUN_TEST(test_ramp_holds_and_comes_back_to_armed);
    RUN_TEST(test_profile_is_rate_and_acceleration_limited);
    RUN_TEST(test_ramp_to_90_a_and_back_without_a_false_trip);
    RUN_TEST(test_stop_ramps_down_and_ends_a_test);
    RUN_TEST(test_operator_trip_and_reset);
    RUN_TEST(test_trip_request_holds_the_latch);
    RUN_TEST(test_watchdog_kicks_every_10_ms);
    RUN_TEST(test_clock_wrap_does_not_trip);
    RUN_TEST(test_fan_follows_the_heatsink);
    return UNITY_END();
}
