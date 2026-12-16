// fw-src: components/probe_core/src/pc_core.c components/probe_core/src/pc_proto.c
// fw-src: components/probe_plant/src/pp_plant.c
// fw-inc: components/probe_core/include components/probe_plant/include
/* Every trip in DESIGN.md section 5, plus SAFE at reset and the self-test. */
#include "rig.h"

static rig_t r;
void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void hook_oc(pc_inputs_t *in, uint32_t now) { (void)now; in->i_high_a = 9.0e-3f; }
static uint32_t t_burst;
static void hook_oc_short(pc_inputs_t *in, uint32_t now)
{
    if (now - t_burst < 3)
        in->i_high_a = 9.0e-3f;
}
static void hook_hwtrip(pc_inputs_t *in, uint32_t now) { (void)now; in->hwtrip_ok = false; }
static void hook_vp(pc_inputs_t *in, uint32_t now) { (void)now; in->v_probe = 40.0f; }

static void test_safe_at_reset(void)
{
    TEST_ASSERT_EQUAL(PC_SAFE, r.c.state);
    TEST_ASSERT_FALSE(r.out.neg_en);
    TEST_ASSERT_FALSE(r.out.drv_en);
    rig_run(&r, 500);
    TEST_ASSERT_EQUAL(PC_SAFE, r.c.state);
    TEST_ASSERT_FALSE(r.out.neg_en);
    TEST_ASSERT_FALSE(r.out.drv_en);
    TEST_ASSERT_FALSE(r.drv_while_unsafe);
}

static void test_abnormal_reset_trips(void)
{
    rig_init_at(&r, 1000, true);
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL(PC_TRIP, r.c.state);
    TEST_ASSERT_EQUAL(PC_F_REBOOT, r.c.fault);
    TEST_ASSERT_FALSE(r.out.drv_en);
    TEST_ASSERT_FALSE(r.out.neg_en);
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"ready\"}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL(PC_SAFE, r.c.state);
}

static void test_ready_brings_up_rail(void)
{
    rig_ready(&r);
    TEST_ASSERT_TRUE(r.out.neg_en);
    TEST_ASSERT_TRUE(r.out.drv_en);
}

static void test_no_sweep_before_selftest(void)
{
    rig_ready(&r);
    TEST_ASSERT_EQUAL_STRING("self-test first", rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
}

static void test_no_ready_with_lid_open(void)
{
    r.pl.loop_open = 1;
    rig_run(&r, 20);
    TEST_ASSERT_EQUAL_STRING("lid open", rig_cmd(&r, "{\"cmd\":\"ready\"}"));
    TEST_ASSERT_FALSE(r.out.neg_en);
}

static void test_selftest_pass(void)
{
    rig_tested(&r);
    TEST_ASSERT_TRUE(r.c.selftest_ok);
    TEST_ASSERT_EQUAL(PC_READY, r.c.state);
}

static void test_selftest_fails_on_leakage(void)
{
    rig_ready(&r);
    r.pl.open = 1;
    r.pl.leak_s = 2.0e-7f;          /* 5 Mohm to ground, beside a 10.12 Mohm divider */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"selftest\"}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 3000));
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL(PC_EV_SELFTEST, r.last.type);
    TEST_ASSERT_FALSE(r.last.pass);
    TEST_ASSERT_FALSE(r.c.selftest_ok);
    TEST_ASSERT_NOT_EQUAL(PC_TRIP, r.c.state);
    TEST_ASSERT_EQUAL_STRING("self-test first", rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
}

static void test_selftest_fails_with_plasma_on(void)
{
    rig_ready(&r);                  /* the probe is not open */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"selftest\"}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 3000));
    TEST_ASSERT_FALSE(r.last.pass);
}

static void test_selftest_fails_when_vprobe_misses(void)
{
    rig_ready(&r);
    r.pl.open = 1;
    r.pl.v24_v = 24.0f;
    r.hook = hook_vp;               /* VPROBE stuck at +40 V */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"selftest\"}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 3000));
    TEST_ASSERT_FALSE(r.last.pass);
}

static void test_trip_overcurrent(void)
{
    rig_sweeping(&r);
    r.hook = hook_oc;
    rig_expect_trip(&r, PC_F_OVERCURRENT, 20);
    TEST_ASSERT_EQUAL(PC_EV_TRIP, r.last.type);
}

static void test_overcurrent_needs_the_time(void)
{
    rig_sweeping(&r);
    r.hook = hook_oc_short;
    t_burst = r.now + 1;
    rig_run(&r, 50);
    /* a 3 ms excursion must not trip (the limit is 5 ms) */
    TEST_ASSERT_NOT_EQUAL(PC_F_OVERCURRENT, r.c.fault);
    TEST_ASSERT_EQUAL(PC_SWEEP, r.c.state);
}

static void hook_oc_gaps(pc_inputs_t *in, uint32_t now)
{
    in->i_high_a = 9.0e-3f;
    if (now % 3 == 0) {             /* the ring had nothing new: zeros */
        in->adc_n = 0;
        in->i_high_a = in->i_low_a = in->v_probe = 0.0f;
    }
}

static void test_overcurrent_with_empty_adc_ticks(void)
{
    rig_sweeping(&r);
    r.hook = hook_oc_gaps;
    rig_expect_trip(&r, PC_F_OVERCURRENT, 20);
}

static void test_selftest_stores_the_line(void)
{
    rig_tested(&r);
    /* what is left of the divider line at 0 V, plus the amplifier offset */
    float at0 = -PC_DIV_S * PC_VMID_V;
    TEST_ASSERT_FLOAT_WITHIN(2.0e-9f, PC_DIV_S, r.c.cal.leak_s);
    TEST_ASSERT_FLOAT_WITHIN(0.05e-6f, at0 + r.pl.off_lo_a, r.c.cal.ilo_off_a);
    TEST_ASSERT_FLOAT_WITHIN(0.05e-6f, at0 + r.pl.off_hi_a, r.c.cal.ihi_off_a);
    TEST_ASSERT_FLOAT_WITHIN(1e-9f, r.c.cal.ilo_off_a, r.last.off_a);
}

static void test_selftest_fails_on_offset(void)
{
    rig_ready(&r);
    r.pl.open = 1;
    r.pl.off_lo_a = 70.0e-6f;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"selftest\"}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 3000));
    TEST_ASSERT_FALSE(r.last.pass);
    TEST_ASSERT_FLOAT_WITHIN(0.2e-6f, 69.9e-6f, r.last.off_a);  /* reported */
    TEST_ASSERT_FLOAT_WITHIN(0.2e-6f, 0.0f, r.c.cal.ilo_off_a); /* not kept */
}

/* The worst offset a good board can show (about 48 uA, both channels) passes
 * and is subtracted. */
static void test_selftest_passes_a_worst_case_offset(void)
{
    rig_ready(&r);
    r.pl.open = 1;
    r.pl.off_lo_a = 48.0e-6f;
    r.pl.off_hi_a = -48.0e-6f;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"selftest\"}"));
    TEST_ASSERT_TRUE(rig_until_events(&r, 1, 3000));
    TEST_ASSERT_TRUE(r.last.pass);
    TEST_ASSERT_FLOAT_WITHIN(0.2e-6f, 48.0e-6f - PC_DIV_S * PC_VMID_V, r.c.cal.ilo_off_a);
}

static void test_gain_change_needs_a_new_selftest(void)
{
    rig_tested(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"ilo_gain\":1.01}"));
    TEST_ASSERT_EQUAL_STRING("self-test first", rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
}

static void test_sweep_refused_on_low_supply(void)
{
    rig_tested(&r);
    r.pl.v24_v = 22.0f;
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL(PC_READY, r.c.state);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"vstart\":18.2,\"vstop\":20}"));
    TEST_ASSERT_EQUAL_STRING("24 V input too low for this sweep", rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
}

static void test_trip_probe_hv_measured(void)
{
    rig_sweeping(&r);
    r.hook = hook_vp;
    rig_expect_trip(&r, PC_F_PROBE_HV, 20);
}

static void test_trip_probe_hv_plant(void)
{
    rig_sweeping(&r);
    r.pl.fault_hv = 1;
    rig_expect_trip(&r, PC_F_PROBE_HV, 50);
    rig_run(&r, 200);
    TEST_ASSERT_FALSE(r.out.drv_en);
}

static void test_trip_probe_hv_hwtrip(void)
{
    rig_sweeping(&r);
    r.hook = hook_hwtrip;
    rig_expect_trip(&r, PC_F_PROBE_HV, 20);
}

static void test_trip_rail(void)
{
    rig_sweeping(&r);
    r.pl.rail_offset_v = 12.0f;
    rig_expect_trip(&r, PC_F_RAIL, 200);
}

static void test_trip_driver_flag(void)
{
    rig_sweeping(&r);
    r.pl.drv_flag_low = 1;
    rig_expect_trip(&r, PC_F_DRIVER, 50);
}

static void test_trip_lid_in_ready(void)
{
    rig_tested(&r);
    r.pl.loop_open = 1;
    rig_expect_trip(&r, PC_F_LID, 50);
}

static void test_trip_lid_in_sweep(void)
{
    rig_sweeping(&r);
    r.pl.loop_open = 1;
    rig_expect_trip(&r, PC_F_LID, 50);
}

static void test_trip_host_lost(void)
{
    rig_tested(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"n\":16}"));   /* a long sweep */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL(PC_SWEEP, r.c.state);
    r.ping = false;
    rig_expect_trip(&r, PC_F_HOST_LOST, 4000);
}

static void test_ready_without_host_goes_safe(void)
{
    rig_tested(&r);
    r.ping = false;
    rig_run(&r, 8000);              /* no trip, and not at once */
    TEST_ASSERT_EQUAL(PC_READY, r.c.state);
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL(PC_SAFE, r.c.state);
    TEST_ASSERT_FALSE(r.out.neg_en);
    TEST_ASSERT_FALSE(r.out.drv_en);
    TEST_ASSERT_EQUAL(PC_F_NONE, r.c.fault);
    TEST_ASSERT_EQUAL(PC_EV_STOPPED, r.last.type);
    /* the self-test still counts when the host comes back */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ready\"}"));
    TEST_ASSERT_TRUE(rig_until(&r, PC_READY, 1000));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
}

static void test_trip_adc_stall(void)
{
    rig_sweeping(&r);
    r.pl.adc_stall = 1;
    rig_expect_trip(&r, PC_F_ADC_STALL, 100);
}

static void test_trip_operator(void)
{
    rig_sweeping(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"trip\"}"));
    rig_expect_trip(&r, PC_F_OPERATOR, 10);
}

static void test_trip_needs_reset_and_clears_selftest(void)
{
    rig_sweeping(&r);
    r.pl.drv_flag_low = 1;
    rig_expect_trip(&r, PC_F_DRIVER, 50);
    r.pl.drv_flag_low = 0;
    TEST_ASSERT_EQUAL_STRING("tripped, reset first", rig_cmd(&r, "{\"cmd\":\"ready\"}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL(PC_SAFE, r.c.state);
    TEST_ASSERT_FALSE(r.c.selftest_ok);
    rig_run(&r, 50);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ready\"}"));
    TEST_ASSERT_TRUE(rig_until(&r, PC_READY, 1000));
    TEST_ASSERT_EQUAL_STRING("self-test first", rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
}

static void test_hwtrip_latched_blocks_ready_until_reset(void)
{
    rig_sweeping(&r);
    r.pl.fault_hv = 1;
    rig_expect_trip(&r, PC_F_PROBE_HV, 50);
    r.pl.fault_hv = 0;
    rig_run(&r, 50);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 50);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ready\"}"));
    TEST_ASSERT_TRUE(rig_until(&r, PC_READY, 1000));
}

static void test_rail_never_comes(void)
{
    r.pl.rail_offset_v = 12.0f;
    rig_run(&r, 20);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ready\"}"));
    rig_until(&r, PC_TRIP, 1500);
    TEST_ASSERT_EQUAL(PC_TRIP, r.c.state);
    TEST_ASSERT_EQUAL(PC_F_RAIL, r.c.fault);
    TEST_ASSERT_FALSE(r.out.neg_en);
}

static void test_stop_returns_to_ready(void)
{
    rig_sweeping(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_run(&r, 2);
    TEST_ASSERT_EQUAL(PC_READY, r.c.state);
    TEST_ASSERT_EQUAL(PC_EV_STOPPED, r.last.type);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_safe_at_reset);
    RUN_TEST(test_abnormal_reset_trips);
    RUN_TEST(test_ready_brings_up_rail);
    RUN_TEST(test_no_sweep_before_selftest);
    RUN_TEST(test_no_ready_with_lid_open);
    RUN_TEST(test_selftest_pass);
    RUN_TEST(test_selftest_fails_on_leakage);
    RUN_TEST(test_selftest_fails_with_plasma_on);
    RUN_TEST(test_selftest_fails_when_vprobe_misses);
    RUN_TEST(test_trip_overcurrent);
    RUN_TEST(test_overcurrent_needs_the_time);
    RUN_TEST(test_trip_probe_hv_measured);
    RUN_TEST(test_trip_probe_hv_plant);
    RUN_TEST(test_trip_probe_hv_hwtrip);
    RUN_TEST(test_trip_rail);
    RUN_TEST(test_trip_driver_flag);
    RUN_TEST(test_trip_lid_in_ready);
    RUN_TEST(test_trip_lid_in_sweep);
    RUN_TEST(test_trip_host_lost);
    RUN_TEST(test_ready_without_host_goes_safe);
    RUN_TEST(test_overcurrent_with_empty_adc_ticks);
    RUN_TEST(test_selftest_stores_the_line);
    RUN_TEST(test_selftest_fails_on_offset);
    RUN_TEST(test_selftest_passes_a_worst_case_offset);
    RUN_TEST(test_gain_change_needs_a_new_selftest);
    RUN_TEST(test_sweep_refused_on_low_supply);
    RUN_TEST(test_trip_adc_stall);
    RUN_TEST(test_trip_operator);
    RUN_TEST(test_trip_needs_reset_and_clears_selftest);
    RUN_TEST(test_hwtrip_latched_blocks_ready_until_reset);
    RUN_TEST(test_rail_never_comes);
    RUN_TEST(test_stop_returns_to_ready);
    return UNITY_END();
}
