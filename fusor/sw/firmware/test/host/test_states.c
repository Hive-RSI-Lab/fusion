// fw-src: components/fusor_core/src/fc_core.c components/fusor_core/src/fc_gauge.c
// fw-src: components/fusor_core/src/fc_proto.c components/fusor_plant/src/fc_plant.c
// fw-inc: components/fusor_core/include components/fusor_plant/include
/* Normal operation: states, commands, ramp limits, counting. */
#include "rig.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void test_boots_safe_with_everything_off(void)
{
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("SAFE", fc_state_name(r.c.state));
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_FALSE(r.out.pump_on);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.valve);
}

static void test_pumpdown_from_air_reaches_ready(void)
{
    rig_cmd(&r, "{\"cmd\":\"pump\",\"on\":true}");
    rig_run(&r, 1000);
    TEST_ASSERT_EQUAL_INT(FC_GAUGE_OVER, r.c.p2_st);    /* normal at air */
    TEST_ASSERT_EQUAL_STRING("PUMPDOWN", fc_state_name(r.c.state));
    TEST_ASSERT_TRUE(rig_until(&r, FC_READY, 120000));
    TEST_ASSERT_TRUE(r.c.p2 <= r.cfg.p_ready);
    TEST_ASSERT_FALSE(r.out.hv_enable);
}

static void test_start_needs_ready_and_a_fresh_arm(void)
{
    TEST_ASSERT_EQUAL_STRING("not ready", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_EQUAL_STRING("not ready",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    rig_ready(&r);
    rig_open_loop_once(&r);
    TEST_ASSERT_EQUAL_STRING("not armed",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, r.cfg.arm_timeout_ms + 10);
    TEST_ASSERT_EQUAL_STRING("not armed",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    TEST_ASSERT_EQUAL_STRING("READY", fc_state_name(r.c.state));
}

static void test_open_interlock_blocks_start_without_a_fault(void)
{
    rig_ready(&r);
    rig_open_loop_once(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    r.pl.interlock_open = true;
    rig_run(&r, 5);
    TEST_ASSERT_EQUAL_STRING("not armed",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    TEST_ASSERT_EQUAL_STRING("interlock open", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_EQUAL_STRING("READY", fc_state_name(r.c.state));
}

static void test_tcp_cannot_raise_hv(void)
{
    const char *no = "read-only over TCP";
    TEST_ASSERT_EQUAL_STRING(no, rig_cmd_from(&r, "{\"cmd\":\"pump\",\"on\":true}", FC_SRC_TCP));
    rig_ready(&r);
    rig_open_loop_once(&r);
    TEST_ASSERT_EQUAL_STRING(no, rig_cmd_from(&r, "{\"cmd\":\"arm\"}", FC_SRC_TCP));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_EQUAL_STRING(no, rig_cmd_from(&r, "{\"cmd\":\"start\",\"kv\":30}", FC_SRC_TCP));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":20}"));
    TEST_ASSERT_EQUAL_STRING(no, rig_cmd_from(&r, "{\"cmd\":\"set\",\"kv\":35}", FC_SRC_TCP));
    TEST_ASSERT_EQUAL_STRING(no, rig_cmd_from(&r, "{\"cmd\":\"reset\"}", FC_SRC_TCP));
    TEST_ASSERT_NULL(rig_cmd_from(&r, "{\"cmd\":\"stop\"}", FC_SRC_TCP));
    TEST_ASSERT_EQUAL_STRING("PUMPDOWN", fc_state_name(r.c.state));
}

static void test_setpoints_are_limited(void)
{
    rig_ready(&r);
    rig_open_loop_once(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_EQUAL_STRING("kv out of range", rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":41}"));
    TEST_ASSERT_EQUAL_STRING("kv out of range", rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":-1}"));
    TEST_ASSERT_EQUAL_STRING("ma out of range",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30,\"ma\":21}"));
    TEST_ASSERT_EQUAL_STRING("mtorr out of range",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30,\"mtorr\":500}"));
    TEST_ASSERT_EQUAL_STRING("kv required", rig_cmd(&r, "{\"cmd\":\"start\"}"));
    TEST_ASSERT_EQUAL_STRING("READY", fc_state_name(r.c.state));

    /* a command built by code, not parsed, cannot smuggle NaN past */
    fc_cmd_t nan_cmd = { .type = FC_CMD_START, .has_kv = true, .kv = 0.0f / 0.0f };
    TEST_ASSERT_EQUAL_STRING("kv out of range",
                             fc_command(&r.c, &nan_cmd, FC_SRC_USB, r.now));
}

static void test_config_cannot_exceed_the_supply(void)
{
    fc_config_t cfg = fc_config_default();
    cfg.kv_max = 80.0f;
    cfg.ma_max = 100.0f;
    fc_init(&r.c, &cfg, false);
    TEST_ASSERT_EQUAL_FLOAT(fc_kv_trip(&cfg) - 1.0f, r.c.cfg.kv_max);
    TEST_ASSERT_EQUAL_FLOAT(FC_MA_HARD_MAX, r.c.cfg.ma_max);
}

static void test_hv_waits_for_gas_then_ramps_at_the_limit(void)
{
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":30,\"ma\":10,\"mtorr\":10}");
    float last = 0.0f, worst = 0.0f, first = 0.0f;
    bool enabled_early = false;
    for (int i = 0; i < 90000 && r.c.state != FC_RUN; i++) {
        rig_step(&r);
        if (r.out.hv_enable && last == 0.0f && r.pl.p < 7.0f)
            enabled_early = true;
        /* one 2 kV step at enable, so HV_MON has to answer; then the ramp */
        float d = r.out.set_kv - last;
        if (last == 0.0f && first == 0.0f)
            first = r.out.set_kv;
        else if (d > worst)
            worst = d;
        last = r.out.set_kv;
    }
    TEST_ASSERT_FALSE(enabled_early);
    TEST_ASSERT_EQUAL_FLOAT(2.0f, first);
    TEST_ASSERT_EQUAL_STRING("RUN", fc_state_name(r.c.state));
    TEST_ASSERT_TRUE(worst <= r.cfg.ramp_up_kv_s / 1000.0f * 1.001f);
    TEST_ASSERT_EQUAL_FLOAT(30.0f, r.out.set_kv);
    rig_run(&r, 5000);
    TEST_ASSERT_FLOAT_WITHIN(1.5f, 10.0f, r.c.p2);
    TEST_ASSERT_TRUE(fc_n_cps(&r.c) >= 0.0f);
}

static void test_set_ramps_both_ways(void)
{
    rig_running(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"kv\":34}"));
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("HV_RAMP", fc_state_name(r.c.state));
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 30.1f, r.out.set_kv);
    TEST_ASSERT_TRUE(rig_until(&r, FC_RUN, 10000));
    TEST_ASSERT_EQUAL_FLOAT(34.0f, r.out.set_kv);

    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"kv\":20}"));
    rig_run(&r, 1000);
    TEST_ASSERT_EQUAL_STRING("RUN", fc_state_name(r.c.state));
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 29.0f, r.out.set_kv);
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_FLOAT(20.0f, r.out.set_kv);
    TEST_ASSERT_EQUAL_STRING("RUN", fc_state_name(r.c.state));
}

static void test_stop_drops_hv_at_once(void)
{
    rig_running(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.set_kv);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.valve);
    TEST_ASSERT_TRUE(r.out.pump_on);
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("PUMPDOWN", fc_state_name(r.c.state));
    TEST_ASSERT_TRUE(rig_until(&r, FC_READY, 60000));
}

static void test_off_stops_the_pump_too(void)
{
    rig_running(&r);
    TEST_ASSERT_EQUAL_STRING("stop first", rig_cmd(&r, "{\"cmd\":\"pump\",\"on\":false}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"off\"}"));
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_FALSE(r.out.pump_on);
    TEST_ASSERT_EQUAL_STRING("SAFE", fc_state_name(r.c.state));
}

static void test_run_time_is_limited(void)
{
    rig_running(&r);
    rig_until(&r, FC_PUMPDOWN, r.cfg.max_run_ms);
    TEST_ASSERT_EQUAL_STRING("PUMPDOWN", fc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("max run time", r.c.note);
}

static void test_pulses_are_counted(void)
{
    fc_inputs_t in = { .p1_v = 9.0f, .p2_v = 10.9f, .interlock_closed = true };
    fc_outputs_t out;
    for (uint32_t t = 1; t <= 5000; t++) {
        in.n_pulses = t % 100 == 0 ? 1 : 0;     /* 10 per second */
        in.gm_pulses = t % 500 == 0 ? 3 : 0;    /* 6 per second */
        in.en_readback = !out.hv_enable;        /* the enable switch follows the drive */
        fc_step(&r.c, t, &in, &out);
    }
    TEST_ASSERT_NOT_EQUAL(FC_FAULT, r.c.state);
    TEST_ASSERT_EQUAL_UINT32(50, r.c.n_tot);
    TEST_ASSERT_EQUAL_UINT32(30, r.c.gm_tot);
    TEST_ASSERT_EQUAL_FLOAT(10.0f, fc_n_cps(&r.c));
    TEST_ASSERT_EQUAL_FLOAT(6.0f, fc_gm_cps(&r.c));
    in.n_pulses = in.gm_pulses = 0;
    fc_step(&r.c, 9000, &in, &out);             /* old buckets expire */
    TEST_ASSERT_EQUAL_FLOAT(0.0f, fc_n_cps(&r.c));
    TEST_ASSERT_EQUAL_UINT32(50, r.c.n_tot);
}

static void test_clock_wrap_is_harmless(void)
{
    r.now = UINT32_MAX - 20000;
    rig_running(&r);
    rig_run(&r, 20000);
    TEST_ASSERT_EQUAL_STRING("RUN", fc_state_name(r.c.state));
}

static void test_warning_sounds_before_hv_is_enabled(void)
{
    rig_t r;
    rig_init(&r);
    rig_ready(&r);
    rig_open_loop_once(&r);
    TEST_ASSERT_FALSE(r.out.hv_warn);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_FALSE(r.out.hv_warn);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    TEST_ASSERT_TRUE(r.out.hv_warn);

    uint32_t t0 = r.now, warned = 0;
    while (!r.out.hv_enable && r.now - t0 < 90000) {
        TEST_ASSERT_TRUE_MESSAGE(r.out.hv_warn, "warning stopped before HV");
        warned++;
        rig_step(&r);
    }
    TEST_ASSERT_TRUE(r.out.hv_enable);
    TEST_ASSERT_TRUE(warned >= r.cfg.warn_ms - 1);
    TEST_ASSERT_FALSE(r.out.hv_warn);
}

static void test_stop_and_interlock_during_warning(void)
{
    rig_t r;
    rig_init(&r);
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":30}");
    rig_run(&r, 3000);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    TEST_ASSERT_FALSE(r.out.hv_warn);
    rig_run(&r, 15000);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_FALSE(r.out.hv_warn);

    /* someone reaches the E-stop while the warning sounds */
    rig_init(&r);
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":30}");
    rig_run(&r, 3000);
    r.pl.interlock_open = true;
    rig_expect_fault(&r, FC_F_INTERLOCK, 10);
    TEST_ASSERT_FALSE(r.out.hv_warn);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_boots_safe_with_everything_off);
    RUN_TEST(test_pumpdown_from_air_reaches_ready);
    RUN_TEST(test_start_needs_ready_and_a_fresh_arm);
    RUN_TEST(test_open_interlock_blocks_start_without_a_fault);
    RUN_TEST(test_tcp_cannot_raise_hv);
    RUN_TEST(test_setpoints_are_limited);
    RUN_TEST(test_config_cannot_exceed_the_supply);
    RUN_TEST(test_hv_waits_for_gas_then_ramps_at_the_limit);
    RUN_TEST(test_set_ramps_both_ways);
    RUN_TEST(test_stop_drops_hv_at_once);
    RUN_TEST(test_off_stops_the_pump_too);
    RUN_TEST(test_run_time_is_limited);
    RUN_TEST(test_pulses_are_counted);
    RUN_TEST(test_clock_wrap_is_harmless);
    RUN_TEST(test_warning_sounds_before_hv_is_enabled);
    RUN_TEST(test_stop_and_interlock_during_warning);
    return UNITY_END();
}
