// fw-src: components/glow_core/src/gc_core.c components/glow_core/src/gc_proto.c
// fw-src: components/glow_plant/src/gp_plant.c
// fw-inc: components/glow_core/include components/glow_plant/include
/* Every trip path, the arming conditions, the watchdog kick, reset. */
#include <math.h>
#include "rig.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void test_boots_safe_and_held_off(void)
{
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
    TEST_ASSERT_TRUE(r.out.sdn_hold);
    TEST_ASSERT_FALSE(r.out.arm_en);
    TEST_ASSERT_FALSE(r.out.dump_en);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.ctrl_v);
}

static void test_abnormal_reboot_starts_in_trip(void)
{
    gc_init(&r.c, &r.cfg, true, r.now);
    TEST_ASSERT_EQUAL_STRING("TRIP", gc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("reboot", gc_fault_name(r.c.fault));
    TEST_ASSERT_EQUAL_STRING("tripped, reset first", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
}

static void test_arm_sequence_closes_relay_after_the_checks(void)
{
    rig_run(&r, 20);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_TRUE(rig_until(&r, GC_ARMED, 2000));
    TEST_ASSERT_TRUE(r.out.arm_en);
    TEST_ASSERT_TRUE(r.out.dump_en);
    TEST_ASSERT_FALSE(r.out.sdn_hold == false && r.c.sdn);
    TEST_ASSERT_TRUE(r.out.led_armed);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"disarm\"}"));
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
    TEST_ASSERT_FALSE(r.out.arm_en);
    TEST_ASSERT_TRUE(r.out.sdn_hold);
}

static void test_arm_refused_loop_open(void)
{
    r.pl.loop_open = 1;
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("loop open", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_arm_refused_vin_out_of_window(void)
{
    r.pl.vin = 22.5f;
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("VIN outside 23-25 V", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.vin = 25.5f;
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("VIN outside 23-25 V", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_arm_refused_gauge_invalid(void)
{
    r.pl.p_pa = 1e-4f;      /* below the gauge's valid range */
    rig_run(&r, 300);
    TEST_ASSERT_EQUAL_STRING("gauge invalid", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_arm_refused_adc_silent(void)
{
    rig_run(&r, 100);
    r.pl.adc_dead = 1;
    rig_run(&r, 100);
    const char *e = rig_cmd(&r, "{\"cmd\":\"arm\"}");
    TEST_ASSERT_NOT_NULL(e);
}

static void test_arm_refused_while_wdog_low(void)
{
    rig_run(&r, 100);
    r.in.wdog_ok = false;
    r.c.in.wdog_ok = false;
    TEST_ASSERT_EQUAL_STRING("watchdog not running", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_arm_refused_when_out_not_discharged(void)
{
    rig_run(&r, 100);
    r.pl.v = 300.0;
    r.pl.va = 300.0;
    rig_step(&r);
    TEST_ASSERT_EQUAL_STRING("OUT not discharged", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_arm_fails_without_vps(void)
{
    /* the module supply never comes up: fault vps within 200 ms of the relay */
    rig_run(&r, 20);
    r.vps_force = 0.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_expect_trip(&r, GC_F_VPS, 400);
}

static void test_arm_fails_when_offset_too_large(void)
{
    rig_run(&r, 20);
    r.pl.off_out = 0.05f;           /* 100 V of offset at 2001:1 */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_until(&r, GC_TRIP, 2000);
    TEST_ASSERT_EQUAL_STRING("adc", gc_fault_name(r.c.fault));
}

static void test_trip_operator(void)
{
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"trip\"}"));
    rig_expect_trip(&r, GC_F_OPERATOR, 10);
}

static void test_trip_loop_open(void)
{
    rig_arm(&r);
    r.pl.loop_open = 1;
    rig_expect_trip(&r, GC_F_LOOP_OPEN, 50);
}

static void test_trip_vin_low_and_high(void)
{
    rig_arm(&r);
    r.pl.vin = 21.0f;
    rig_expect_trip(&r, GC_F_VIN, 100);
    rig_init(&r);
    rig_arm(&r);
    r.pl.vin = 27.0f;
    rig_expect_trip(&r, GC_F_VIN, 100);
}

static void test_trip_vps_lost(void)
{
    rig_arm(&r);
    r.vps_force = 5.0f;         /* the module's supply collapses */
    rig_expect_trip(&r, GC_F_VPS, 100);
}

static void test_trip_adc_silent(void)
{
    rig_arm(&r);
    r.pl.adc_dead = 1;
    rig_expect_trip(&r, GC_F_ADC, 200);
}

static void test_trip_host_lost_only_while_module_runs(void)
{
    r.ping = false;
    rig_arm(&r);
    rig_run(&r, 6000);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));  /* module idle */
    rig_init(&r);
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":1,\"vmax\":400}"));
    r.ping = false;
    rig_expect_trip(&r, GC_F_HOST_LOST, 4500);
    TEST_ASSERT_TRUE(r.c.last_host > 0);
}

static void test_host_lost_just_inside_limit_does_not_trip(void)
{
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":1,\"vmax\":400}"));
    r.ping = false;
    rig_run(&r, 2800);
    TEST_ASSERT_NOT_EQUAL(GC_TRIP, r.c.state);
}

static void test_trip_gauge_open_and_overrange(void)
{
    rig_arm(&r);
    r.pl.pir_fault = 1;
    rig_expect_trip(&r, GC_F_GAUGE, 400);
    rig_init(&r);
    rig_arm(&r);
    r.pl.pir_fault = 2;
    rig_expect_trip(&r, GC_F_GAUGE, 400);
}

static void test_trip_dump_failed_discharge_latches(void)
{
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    r.pl.dump_stuck = 1;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":50,\"vmax\":600}"));
    rig_until(&r, GC_TRIP, 30000);
    TEST_ASSERT_EQUAL_STRING("dump", gc_fault_name(r.c.fault));
    TEST_ASSERT_TRUE(r.c.dump_latched);
    r.pl.dump_stuck = 0;
    rig_run(&r, 3000);
    /* reset does not clear the latch: it says so, and the box stays in TRIP */
    TEST_ASSERT_EQUAL_STRING("dump fault latched, power cycle", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_STRING("TRIP", gc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("tripped, reset first", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_TRUE(r.c.dump_latched);
}

/* The OUT divider's top string opens: OUT reads 0 V while the anode is at the ramp
 * voltage. Without the check the loop would drive the module to full output. */
static void run_div_open(float polarity)
{
    if (polarity < 0) {
        TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}"));
        r.pl.polarity = -1.0f;
    }
    rig_arm(&r);
    r.pl.p_pa = 10.0f;      /* no breakdown below 1 kV */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":300,\"rate\":20,\"vmax\":900}"));
    rig_run(&r, 1500);
    TEST_ASSERT_EQUAL_STRING("RAMP", gc_state_name(r.c.state));
    r.pl.div_open = 1;
    rig_expect_trip(&r, GC_F_DIV_OPEN, 100);
    TEST_ASSERT_TRUE_MESSAGE(r.pl.v * polarity < 1000.0f, "the module never ran away");
}

static void test_trip_div_open_during_a_ramp(void) { run_div_open(1.0f); }
static void test_trip_div_open_negative_module(void) { run_div_open(-1.0f); }

static void test_div_open_before_the_ramp_trips_when_it_starts(void)
{
    r.pl.div_open = 1;
    rig_arm(&r);    /* nothing on either divider yet: arming cannot see it */
    r.pl.p_pa = 10.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":20,\"vmax\":900}"));
    rig_expect_trip(&r, GC_F_DIV_OPEN, 3000);
    TEST_ASSERT_TRUE(r.pl.v < 600.0f);
}

static void test_no_div_open_in_normal_shots_and_glows(void)
{
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":100,\"rate\":50,\"vmax\":900}"));
    rig_until_idle(&r, 30000);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
    rig_run(&r, (uint32_t)(GC_DEION_DEF_S * 1000.0f) + 500);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"glow\",\"i_ma\":3,\"s\":2}"));
    rig_until_idle(&r, 30000);
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_STRING("ARMED", gc_state_name(r.c.state));
}

static float g_an_pin;
static void anode_hook(gc_inputs_t *in, uint32_t now)
{
    (void)now;
    for (int i = 0; i < GC_MAX_SAMPLES; i++)
        in->s[i].anode = g_an_pin;
}

static void test_arm_refused_with_the_anode_charged(void)
{
    g_an_pin = 0.04f;       /* 80 V: over the 50 V safe level, under the 100 V divider check */
    r.hook = anode_hook;
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("ANODE not discharged", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.hook = NULL;
}

static void test_reset_refused_with_the_anode_charged(void)
{
    rig_arm(&r);
    rig_cmd(&r, "{\"cmd\":\"trip\"}");
    rig_run(&r, 100);
    g_an_pin = 0.04f;
    r.hook = anode_hook;
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("ANODE above 50 V", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    r.hook = NULL;
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"reset\"}"));
}

static void test_breakdown_current_is_blanked_not_overcurrent(void)
{
    rig_arm(&r);
    /* a glow held above the limit: ilim 5 mA, force 8 mA by setting a low limit mid-way */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"disarm\"}"));
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"ilim_ma\":0.5}"));
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":150,\"rate\":100,\"vmax\":900}"));
    r.c.oc_blank_until = 0;
    /* the breakdown itself must not trip, since the blanking covers it */
    rig_until_events(&r, 1, 20000);
    TEST_ASSERT_EQUAL_STRING("breakdown", r.ev[0].end);
}

static void test_trip_overcurrent_sustained(void)
{
    rig_arm(&r);
    r.c.i_a = 0.02f;
    r.c.oc_blank_until = 0;
    for (int i = 0; i < 200 && r.c.state != GC_TRIP; i++) {
        /* inject the measurement: step the core with a failing gap each tick */
        r.now++;
        gp_step(&r.pl, &r.out, &r.in);
        for (int k = 0; k < r.in.n; k++)
            r.in.s[k].anode = 0.0f, r.in.s[k].out = 1.0f;   /* 2 kV on OUT, 0 V on the anode */
        if (r.now % 1000 == 0)
            rig_cmd(&r, "{\"cmd\":\"ping\"}");
        gc_step(&r.c, r.now, &r.in, &r.out);
    }
    rig_expect_trip(&r, GC_F_OVERCURRENT, 10);
}

static void test_trip_track_error(void)
{
    rig_arm(&r);
    r.pl.module_v_scale = 0.5f;     /* a weak module cannot follow */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":100,\"vmax\":1800}"));
    rig_expect_trip(&r, GC_F_TRACK, 20000);
}

/* An unlabelled module swap: the module's sign disagrees with the polarity
 * setting. The first shot trips on it by name, long before tracking would. */
static void test_trip_wrong_polarity_module(void)
{
    r.pl.polarity = -1.0f;          /* negative module, firmware left at +1 */
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":100,\"vmax\":1800}"));
    rig_expect_trip(&r, GC_F_POLARITY, 400);
    TEST_ASSERT_EQUAL_STRING("polarity", gc_fault_name(r.c.fault));
}

static void test_trip_wrong_polarity_setting(void)
{
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}"));
    rig_arm(&r);                    /* positive module, firmware set to -1 */
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":100,\"vmax\":1800}"));
    rig_expect_trip(&r, GC_F_POLARITY, 400);
}

static void test_trip_glow_time_backstop(void)
{
    rig_arm(&r);
    r.pl.p_pa = 100.0f;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"glow\",\"i_ma\":1,\"s\":10}"));
    rig_until(&r, GC_GLOW, 30000);
    TEST_ASSERT_EQUAL_STRING("GLOW", gc_state_name(r.c.state));
    /* the ordinary end is at s; push the backstop by moving the limit under it */
    r.c.cfg.glow_s = 1.0f;
    rig_expect_trip(&r, GC_F_GLOW_TIME, 4000);
}

static void test_trip_setpoint_and_ramp_backstops(void)
{
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":10,\"vmax\":400}"));
    rig_run(&r, 100);
    r.c.sp_v = 2100.0f;
    rig_expect_trip(&r, GC_F_SETPOINT, 10);
    rig_init(&r);
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":10,\"vmax\":400}"));
    rig_run(&r, 100);
    r.c.rate = 150.0f;
    rig_expect_trip(&r, GC_F_RAMP, 10);
}

static void test_commands_refuse_setpoint_and_ramp_over_limits(void)
{
    rig_arm(&r);
    TEST_ASSERT_EQUAL_STRING("vmax over 2000 V",
        rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":10,\"vmax\":2500}"));
    TEST_ASSERT_EQUAL_STRING("rate over 100 V/s",
        rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":200,\"rate\":150,\"vmax\":900}"));
}

static void test_trip_forces_everything_safe_and_dump_closes(void)
{
    rig_arm(&r);
    rig_cmd(&r, "{\"cmd\":\"shot\",\"vstart\":300,\"rate\":10,\"vmax\":900}");
    rig_run(&r, 3000);
    TEST_ASSERT_TRUE(r.pl.v > 100.0);
    rig_cmd(&r, "{\"cmd\":\"trip\"}");
    rig_run(&r, 5);
    TEST_ASSERT_FALSE(r.out.arm_en);
    TEST_ASSERT_TRUE(r.out.sdn_hold);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.ctrl_v);
    rig_run(&r, 5000);
    TEST_ASSERT_TRUE(r.pl.v < 50.0);
}

static void test_reset_conditions(void)
{
    rig_arm(&r);
    r.pl.loop_open = 1;
    rig_expect_trip(&r, GC_F_LOOP_OPEN, 100);
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("loop still open", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    r.pl.loop_open = 0;
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_STRING("SAFE", gc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("not tripped", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
}

static void test_watchdog_kick_toggles_while_running_and_stops_when_not(void)
{
    rig_run(&r, 1000);
    TEST_ASSERT_TRUE_MESSAGE(r.kicks >= 80 && r.kicks <= 110, "about 100 edges per second");
    TEST_ASSERT_TRUE(r.in.wdog_ok);
    /* the kick is derived from the control loop; a stalled loop gives no edges, so the
     * plant's 100 ms monostable drops WDOG_OK and the relay line with it */
    int before = r.kicks;
    for (int i = 0; i < 300; i++) {
        r.now++;
        gp_step(&r.pl, &r.out, &r.in);
    }
    TEST_ASSERT_TRUE(r.kicks == before);
    TEST_ASSERT_FALSE(r.in.wdog_ok);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_boots_safe_and_held_off);
    RUN_TEST(test_abnormal_reboot_starts_in_trip);
    RUN_TEST(test_arm_sequence_closes_relay_after_the_checks);
    RUN_TEST(test_arm_refused_loop_open);
    RUN_TEST(test_arm_refused_vin_out_of_window);
    RUN_TEST(test_arm_refused_gauge_invalid);
    RUN_TEST(test_arm_refused_adc_silent);
    RUN_TEST(test_arm_refused_while_wdog_low);
    RUN_TEST(test_arm_refused_when_out_not_discharged);
    RUN_TEST(test_arm_fails_without_vps);
    RUN_TEST(test_arm_fails_when_offset_too_large);
    RUN_TEST(test_trip_operator);
    RUN_TEST(test_trip_loop_open);
    RUN_TEST(test_trip_vin_low_and_high);
    RUN_TEST(test_trip_vps_lost);
    RUN_TEST(test_trip_adc_silent);
    RUN_TEST(test_trip_host_lost_only_while_module_runs);
    RUN_TEST(test_host_lost_just_inside_limit_does_not_trip);
    RUN_TEST(test_trip_gauge_open_and_overrange);
    RUN_TEST(test_trip_dump_failed_discharge_latches);
    RUN_TEST(test_breakdown_current_is_blanked_not_overcurrent);
    RUN_TEST(test_trip_overcurrent_sustained);
    RUN_TEST(test_trip_track_error);
    RUN_TEST(test_trip_wrong_polarity_module);
    RUN_TEST(test_trip_wrong_polarity_setting);
    RUN_TEST(test_trip_glow_time_backstop);
    RUN_TEST(test_trip_setpoint_and_ramp_backstops);
    RUN_TEST(test_commands_refuse_setpoint_and_ramp_over_limits);
    RUN_TEST(test_trip_forces_everything_safe_and_dump_closes);
    RUN_TEST(test_reset_conditions);
    RUN_TEST(test_trip_div_open_during_a_ramp);
    RUN_TEST(test_trip_div_open_negative_module);
    RUN_TEST(test_div_open_before_the_ramp_trips_when_it_starts);
    RUN_TEST(test_no_div_open_in_normal_shots_and_glows);
    RUN_TEST(test_arm_refused_with_the_anode_charged);
    RUN_TEST(test_reset_refused_with_the_anode_charged);
    RUN_TEST(test_watchdog_kick_toggles_while_running_and_stops_when_not);
    return UNITY_END();
}
