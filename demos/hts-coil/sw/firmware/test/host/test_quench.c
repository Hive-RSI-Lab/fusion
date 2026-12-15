// fw-src: components/hts_core/src/hc_core.c components/hts_core/src/hc_proto.c
// fw-src: components/hts_plant/src/hp_plant.c components/hts_core/src/hc_conv.c
// fw-inc: components/hts_core/include components/hts_plant/include
/* Quench detection and every trip cause, each injected into the plant. */
#include <math.h>
#include "rig.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static bool is_quench_trip(hc_fault_t f)
{
    return f == HC_F_QUENCH_BRIDGE || f == HC_F_QUENCH_COMP || f == HC_F_HW_COIL;
}

/* The heater drives a zone normal: the controller trips and the coil empties
 * before the zone gets hot. */
static void test_heater_quench_trips_and_dumps(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":60}");
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":1000}"));
    TEST_ASSERT_TRUE_MESSAGE(rig_until(&r, HC_TRIP, 1500), "no trip");
    TEST_ASSERT_TRUE_MESSAGE(is_quench_trip(r.c.fault), hc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.heater_on);
    rig_expect_empty(&r, 500);
    TEST_ASSERT_LESS_THAN_FLOAT(200.0f, r.pl.t_zone);
}

/* The same quench with the hardware window alone: the firmware detectors are
 * set out of reach, so the latch must catch it. */
static void test_hardware_window_catches_a_quench_alone(void)
{
    r.c.cfg.vq_trip_v = 1.0f;
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":60}");
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":1000}"));
    rig_expect_trip(&r, HC_F_HW_COIL, 1500);
    rig_expect_empty(&r, 500);
    TEST_ASSERT_LESS_THAN_FLOAT(300.0f, r.pl.t_zone);
}

/* A slow resistive rise (a warm spot, not a heater pulse) trips on the
 * firmware detectors before the 10 mV window. */
static void test_slow_resistive_rise_trips_in_firmware(void)
{
    r.pl.ic77_a = 200.0f;
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":60}");
    r.pl.ic77_a = 55.0f;            /* the coil degrades under current */
    TEST_ASSERT_TRUE(rig_until(&r, HC_TRIP, 2000));
    TEST_ASSERT_TRUE_MESSAGE(r.c.fault == HC_F_QUENCH_BRIDGE
                             || r.c.fault == HC_F_QUENCH_COMP,
                             hc_fault_name(r.c.fault));
}

/* No-insulation coil: with tau set, the fastest ramp does not false-trip. */
static void test_ni_coil_with_tau_ramps_fast_without_a_trip(void)
{
    r.pl.ni = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"cal\",\"tau_ms\":190}"));
    rig_hold(&r, "{\"cmd\":\"ramp\",\"a\":60,\"aps\":20}");
    rig_run(&r, 2000);
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 60.0f, r.pl.il);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"ramp\",\"a\":0,\"aps\":20}"));
    TEST_ASSERT_TRUE(rig_until(&r, HC_ARMED, 10000));
    TEST_ASSERT_EQUAL_STRING("none", hc_fault_name(r.c.fault));
}

/* An NI coil still trips on a heater quench. */
static void test_ni_coil_heater_quench_trips(void)
{
    r.pl.ni = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"cal\",\"tau_ms\":190}"));
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":60}");
    rig_run(&r, 1500);              /* the turns settle */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"heater\",\"ms\":2000}"));
    TEST_ASSERT_TRUE_MESSAGE(rig_until(&r, HC_TRIP, 2500), "no trip");
    TEST_ASSERT_TRUE_MESSAGE(is_quench_trip(r.c.fault), hc_fault_name(r.c.fault));
    rig_run(&r, 2000);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 0.0f, r.pl.il);
}

/* A regulator that runs away drives the coil at the full cell voltage: the
 * 10 mV window trips the latch long before the current reaches 48 A. */
static void test_runaway_channel_trips_the_window(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.supply_stuck = true;
    rig_expect_trip(&r, HC_F_HW_COIL, 5);
    TEST_ASSERT_LESS_THAN_FLOAT(48.0f, r.pl.il);
    r.pl.supply_stuck = false;
    rig_expect_empty(&r, 1000);
}

/* The sticky flags name the cause in a fixed order: the dump through the
 * diode always crosses the coil window, so the coil flag comes last. */
static void test_trip_cause_order(void)
{
    hc_t c;
    hc_config_t k = hc_config_default();
    hc_outputs_t out;
    hc_inputs_t in = r.in;
    const struct { bool oc, ot, loop_open, coil; hc_fault_t want; } cases[] = {
        { true, true, true, true, HC_F_HW_OC },
        { false, true, true, true, HC_F_HW_OT },
        { false, false, true, true, HC_F_LOOP_OPEN },
        { false, false, false, true, HC_F_HW_COIL },
        { false, false, false, false, HC_F_HW_LATCH },
    };
    for (unsigned i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        hc_init(&c, &k, false, 0);
        c.state = HC_HOLD;
        in.tripped = true;
        in.cmp_oc = cases[i].oc;
        in.cmp_ot = cases[i].ot;
        in.loop_ok = !cases[i].loop_open;
        in.cmp_coil = cases[i].coil;
        hc_step(&c, 1, &in, &out);
        TEST_ASSERT_EQUAL_STRING(hc_fault_name(cases[i].want), hc_fault_name(c.fault));
    }
}

static void test_firmware_oc_below_the_hardware_limit(void)
{
    r.c.cfg.i_ch_trip_a = 30.0f;
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":50}");
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"a\":70}"));
    rig_expect_trip(&r, HC_F_OC, 10000);
    TEST_ASSERT_FALSE(r.pl.cmp_oc);
}

static void test_hung_firmware_is_hw_latch(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":20}");
    r.pl.hang = true;
    rig_expect_trip(&r, HC_F_HW_LATCH, 100);
    rig_expect_empty(&r, 1000);
}

static void test_trip_button_is_hw_latch(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":20}");
    r.pl.button_trip = true;
    rig_expect_trip(&r, HC_F_HW_LATCH, 5);
}

static void test_lid_open_is_loop_open(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":20}");
    r.pl.loop_open = true;
    rig_expect_trip(&r, HC_F_LOOP_OPEN, 5);
    rig_expect_empty(&r, 1000);
}

static void test_hot_heatsink_trips_firmware_then_hardware(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":20}");
    r.pl.t_hs = 72.0f;
    rig_expect_trip(&r, HC_F_OT, 5);

    rig_init(&r);
    r.c.cfg.t_hs_trip_c = 200.0f;   /* firmware check out of reach */
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":20}");
    r.pl.t_hs = 85.0f;
    rig_expect_trip(&r, HC_F_HW_OT, 5);
}

static void test_coil_out_of_the_bath_trips_warm(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.out_of_bath = true;
    rig_expect_trip(&r, HC_F_COIL_WARM, 3000);
}

static void test_thermometer_fault_trips(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.rtd_fault = true;
    rig_expect_trip(&r, HC_F_RTD, 5);
}

static void test_reference_drift_trips(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.vref_v = 2.6f;
    rig_expect_trip(&r, HC_F_VREF, 5);
}

static void test_low_cell_trips(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.vbat_offset_v = -0.6f;
    rig_expect_trip(&r, HC_F_VBAT, 5);
}

/* The series switch dropping out at zero current is its own fault; under
 * current the dump crosses the coil window first. */
static void test_switch_that_drops_out_trips(void)
{
    rig_arm(&r);
    r.pl.sw_stuck_off = true;
    rig_expect_trip(&r, HC_F_SWITCH, 5);

    rig_init(&r);
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.sw_stuck_off = true;
    rig_expect_trip(&r, HC_F_HW_COIL, 5);
    rig_expect_empty(&r, 1000);
}

/* A precision ADC that stops answering blinds the current and quench checks:
 * it trips at once, reset and arm refuse, the fan runs, and the filters are
 * not left holding NaN. */
static void test_dead_adc_trips_and_blocks_arm(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.adc_dead = true;
    rig_expect_trip(&r, HC_F_ADC, 2);
    TEST_ASSERT_TRUE(isfinite(r.c.i_lp) && isfinite(r.c.vf_lp) && isfinite(r.c.vb));
    rig_expect_empty(&r, 1500);
    TEST_ASSERT_TRUE(r.out.fan > 0.0f);
    TEST_ASSERT_EQUAL_STRING("precision ADC not reading: current unknown",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    r.pl.adc_dead = false;
    rig_run(&r, 5);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_button(&r);
    r.pl.adc_dead = true;
    rig_run(&r, 5);
    TEST_ASSERT_EQUAL_STRING("precision ADC not reading", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.adc_dead = false;
    rig_run(&r, 5);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_dead_channel_trips_on_tracking(void)
{
    rig_arm(&r);
    r.pl.ch2_dead = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"a\":30}"));
    TEST_ASSERT_TRUE(rig_until(&r, HC_TRIP, 10000));
    TEST_ASSERT_TRUE_MESSAGE(r.c.fault == HC_F_TRACK || r.c.fault == HC_F_IMBALANCE,
                             hc_fault_name(r.c.fault));
}

static void test_host_lost_trips_only_with_current(void)
{
    rig_arm(&r);
    r.ping = false;
    rig_run(&r, 5000);
    TEST_ASSERT_EQUAL_STRING("ARMED", hc_state_name(r.c.state));

    r.ping = true;
    rig_init(&r);
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.ping = false;
    rig_run(&r, 2500);
    TEST_ASSERT_EQUAL_STRING("HOLD", hc_state_name(r.c.state));
    rig_expect_trip(&r, HC_F_HOST_LOST, 1000);
}

/* Once tripped, nothing re-energises the coil until RESET and arm. */
static void test_commands_after_a_trip_are_refused(void)
{
    rig_hold(&r, "{\"cmd\":\"set\",\"a\":10}");
    r.pl.button_trip = true;
    rig_expect_trip(&r, HC_F_HW_LATCH, 5);
    r.pl.button_trip = false;
    TEST_ASSERT_EQUAL_STRING("not armed", rig_cmd(&r, "{\"cmd\":\"set\",\"a\":10}"));
    TEST_ASSERT_EQUAL_STRING("tripped: send reset", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_EQUAL_STRING("tripped: send reset", rig_cmd(&r, "{\"cmd\":\"disarm\"}"));
    rig_run(&r, 1000);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.i_set);
    TEST_ASSERT_TRUE(r.out.trip_req);
    TEST_ASSERT_TRUE(r.pl.latch_tripped);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_heater_quench_trips_and_dumps);
    RUN_TEST(test_hardware_window_catches_a_quench_alone);
    RUN_TEST(test_slow_resistive_rise_trips_in_firmware);
    RUN_TEST(test_ni_coil_with_tau_ramps_fast_without_a_trip);
    RUN_TEST(test_ni_coil_heater_quench_trips);
    RUN_TEST(test_runaway_channel_trips_the_window);
    RUN_TEST(test_trip_cause_order);
    RUN_TEST(test_firmware_oc_below_the_hardware_limit);
    RUN_TEST(test_hung_firmware_is_hw_latch);
    RUN_TEST(test_trip_button_is_hw_latch);
    RUN_TEST(test_lid_open_is_loop_open);
    RUN_TEST(test_hot_heatsink_trips_firmware_then_hardware);
    RUN_TEST(test_coil_out_of_the_bath_trips_warm);
    RUN_TEST(test_thermometer_fault_trips);
    RUN_TEST(test_reference_drift_trips);
    RUN_TEST(test_low_cell_trips);
    RUN_TEST(test_switch_that_drops_out_trips);
    RUN_TEST(test_dead_adc_trips_and_blocks_arm);
    RUN_TEST(test_dead_channel_trips_on_tracking);
    RUN_TEST(test_host_lost_trips_only_with_current);
    RUN_TEST(test_commands_after_a_trip_are_refused);
    return UNITY_END();
}
