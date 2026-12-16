// fw-src: components/fusor_core/src/fc_core.c components/fusor_core/src/fc_gauge.c
// fw-src: components/fusor_core/src/fc_proto.c components/fusor_plant/src/fc_plant.c
// fw-inc: components/fusor_core/include components/fusor_plant/include
/* Every fault, injected into the plant while the controller runs. */
#include "rig.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

/* ---- interlock and inverter -------------------------------------------- */

static void test_interlock_open_drops_hv_in_one_step(void)
{
    rig_running(&r);
    r.pl.interlock_open = true;
    rig_step(&r);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    rig_expect_fault(&r, FC_F_INTERLOCK, 1);
}

static void test_fault_is_latched_and_reset_does_not_restart(void)
{
    rig_running(&r);
    r.pl.interlock_open = true;
    rig_run(&r, 10);
    r.pl.interlock_open = false;
    rig_run(&r, 20000);
    TEST_ASSERT_EQUAL_STRING("FAULT", fc_state_name(r.c.state));
    TEST_ASSERT_TRUE(r.out.pump_on);
    TEST_ASSERT_EQUAL_STRING("in fault", rig_cmd(&r, "{\"cmd\":\"pump\",\"on\":true}"));
    TEST_ASSERT_EQUAL_STRING("not ready", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_NULL(rig_reset(&r));
    TEST_ASSERT_EQUAL_STRING("PUMPDOWN", fc_state_name(r.c.state));
    TEST_ASSERT_TRUE(rig_until(&r, FC_READY, 60000));
    rig_run(&r, 30000);
    TEST_ASSERT_FALSE(r.out.hv_enable);     /* needs arm and start again */
}

static void test_abnormal_reset_boots_into_fault(void)
{
    fc_init(&r.c, &r.cfg, true);
    rig_run(&r, 10);
    TEST_ASSERT_EQUAL_STRING("FAULT", fc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("reset", fc_fault_name(r.c.fault));
    /* readings are not trusted until K1 has been on a while: the first reset
     * raises K1 to look, the second does the checks */
    TEST_ASSERT_EQUAL_STRING("checking HV: K1 coming up, retry reset",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 5);
    TEST_ASSERT_TRUE(r.out.k1_permit);
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("checking HV: K1 coming up, retry reset",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 600);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_STRING("SAFE", fc_state_name(r.c.state));
}

static void test_fault_line_held_is_an_inverter_fault(void)
{
    rig_running(&r);
    r.pl.fault_line = true;
    rig_step(&r);
    TEST_ASSERT_FALSE(r.out.hv_enable);     /* handled as an arc first */
    rig_expect_fault(&r, FC_F_INVERTER, 1500);
    TEST_ASSERT_EQUAL_STRING("inverter fault line active",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
}

/* Feed hand-made monitor readings on top of a running machine. */
static void run_with_monitor(float kv, float ma, uint32_t ms)
{
    fc_inputs_t in = r.in;
    while (ms--) {
        r.now++;
        in.kv = kv;
        in.ma = ma;
        in.en_readback = r.out.k1_permit && !r.out.hv_enable;   /* K1 on: mirrors the drive */
        in.gm_pulses = r.now % 500 == 0;
        if (r.now % 1000 == 0)
            rig_cmd(&r, "{\"cmd\":\"ping\"}");
        fc_step(&r.c, r.now, &in, &r.out);
    }
}

/* ---- arcs -------------------------------------------------------------- */

static void test_one_arc_backs_off_and_retries_lower(void)
{
    rig_running(&r);
    r.pl.arc_now = 3;
    rig_run(&r, 2);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_EQUAL_UINT32(1, r.c.arcs);
    TEST_ASSERT_EQUAL_STRING("HV_RAMP", fc_state_name(r.c.state));
    rig_run(&r, r.cfg.arc_backoff_ms - 10);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_TRUE(rig_until(&r, FC_RUN, 60000));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 28.0f, r.out.set_kv);
}

/* Either detector alone is enough: a slow one may see only its own half. */
static void test_current_step_alone_is_an_arc(void)
{
    rig_running(&r);
    run_with_monitor(30.0f, 19.0f, 1);
    TEST_ASSERT_EQUAL_UINT32(1, r.c.arcs);
    TEST_ASSERT_FALSE(r.out.hv_enable);
}

static void test_voltage_collapse_alone_is_an_arc(void)
{
    rig_running(&r);
    run_with_monitor(15.0f, 10.0f, 1);
    TEST_ASSERT_EQUAL_UINT32(1, r.c.arcs);
    TEST_ASSERT_FALSE(r.out.hv_enable);
}

static void test_inverter_arc_pulse_counts(void)
{
    rig_running(&r);
    r.pl.fault_on_arc = true;
    r.pl.arc_now = 3;
    rig_run(&r, 10);
    TEST_ASSERT_EQUAL_UINT32(1, r.c.arcs);
    TEST_ASSERT_EQUAL_STRING("HV_RAMP", fc_state_name(r.c.state));
}

static void test_repeated_arcs_latch_a_fault(void)
{
    rig_running(&r);
    for (unsigned i = 0; i < r.cfg.arc_retry_max; i++) {
        r.pl.arc_now = 3;
        rig_run(&r, 10);
        TEST_ASSERT_EQUAL_STRING("HV_RAMP", fc_state_name(r.c.state));
        TEST_ASSERT_TRUE(rig_until(&r, FC_RUN, 45000));
    }
    r.pl.arc_now = 3;
    rig_expect_fault(&r, FC_F_ARC, 10);
    TEST_ASSERT_EQUAL_UINT32(r.cfg.arc_retry_max + 1, r.c.arcs);
}

static void test_arcing_above_a_voltage_settles_below_it(void)
{
    r.pl.arc_above_kv = 12.0f;
    r.pl.arc_rate_hz = 1.0f;
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":35}");
    TEST_ASSERT_TRUE(rig_until(&r, FC_RUN, 200000));
    TEST_ASSERT_TRUE(r.out.set_kv <= 12.0f);
    TEST_ASSERT_TRUE(r.c.arcs >= 1 && r.c.arcs <= r.cfg.arc_retry_max);
    rig_run(&r, 20000);
    TEST_ASSERT_EQUAL_STRING("RUN", fc_state_name(r.c.state));
}

static void test_arcing_at_low_voltage_ends_in_fault(void)
{
    r.pl.arc_above_kv = 5.0f;
    r.pl.arc_rate_hz = 1.0f;
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":35}");
    rig_expect_fault(&r, FC_F_ARC, 200000);
}

/* ---- gauges and pressure ----------------------------------------------- */

static void test_open_gauge_wire_p2(void)
{
    rig_running(&r);
    r.pl.p2_fail = FC_PG_OPEN;
    rig_expect_fault(&r, FC_F_GAUGE, 200);
}

static void test_dead_gauge_p1(void)
{
    rig_running(&r);
    r.pl.p1_fail = FC_PG_DEAD;
    rig_expect_fault(&r, FC_F_GAUGE, 200);
}

static void test_dead_p2_is_not_taken_for_good_vacuum(void)
{
    rig_running(&r);
    r.pl.p2_fail = FC_PG_DEAD;          /* reads 0 mTorr, a valid number */
    rig_expect_fault(&r, FC_F_GAS_FEED, 15000);
    TEST_ASSERT_TRUE(r.pl.p < r.cfg.p1_run_max);
}

static void test_dead_p2_at_air_disagrees_with_p1(void)
{
    r.pl.p2_fail = FC_PG_DEAD;
    rig_cmd(&r, "{\"cmd\":\"pump\",\"on\":true}");
    rig_expect_fault(&r, FC_F_GAUGE_DISAGREE, 3000);
}

/* Above full scale is normal for P2 while roughing from air, but not once P1
 * reads well under the roughing threshold. */
static void test_open_p2_wire_is_caught_while_pumping(void)
{
    r.pl.p2_fail = FC_PG_OPEN;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"pump\",\"on\":true}"));
    rig_expect_fault(&r, FC_F_GAUGE, 120000);
    TEST_ASSERT_TRUE(r.pl.p < 80.0f && r.pl.p > 20.0f);
}

static void test_frozen_p2_is_caught(void)
{
    rig_running(&r);
    r.pl.p2_fail = FC_PG_STUCK;
    r.pl.p2_v = 0.9f;                   /* stuck a little under the target */
    rig_expect_fault(&r, FC_F_GAS_FEED, 120000);
}

static void test_air_leak_is_a_runaway(void)
{
    rig_running(&r);
    r.pl.leak_mtorr_s = 100.0f;
    rig_expect_fault(&r, FC_F_PRESSURE, 5000);
    TEST_ASSERT_TRUE(r.out.pump_on);
}

static void test_empty_gas_bottle(void)
{
    r.pl.gas_empty = true;
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":30}");
    rig_expect_fault(&r, FC_F_GAS_FEED, 90000);
}

/* ---- monitors ---------------------------------------------------------- */

static void test_dead_gm_tube(void)
{
    rig_running(&r);
    r.pl.gm_dead = true;
    rig_expect_fault(&r, FC_F_GM_DEAD, r.cfg.gm_dead_ms + 1000);
}

static void test_dead_gm_blocks_start(void)
{
    r.pl.gm_dead = true;
    rig_ready(&r);
    rig_expect_fault(&r, FC_F_GM_DEAD, r.cfg.gm_dead_ms + 1000);
}

/* The millisecond clock wraps after 49 days; the rates must not notice. */
static void test_pulse_rates_across_the_clock_wrap(void)
{
    fc_inputs_t in = { .p1_v = 10.0f, .p2_v = 10.0f, .interlock_closed = true };
    uint32_t now = UINT32_MAX - 5000;
    for (int i = 0; i < 10000; i++, now++) {
        in.n_pulses = i % 100 == 0;     /* 10 per second */
        in.gm_pulses = i % 200 == 0;    /* 5 per second */
        in.en_readback = r.out.k1_permit && !r.out.hv_enable;
        fc_step(&r.c, now, &in, &r.out);
        if (i > 2500) {
            TEST_ASSERT_FLOAT_WITHIN(1.0f, 10.0f, fc_n_cps(&r.c));
            TEST_ASSERT_FLOAT_WITHIN(1.0f, 5.0f, fc_gm_cps(&r.c));
        }
    }
    TEST_ASSERT_NOT_EQUAL(FC_FAULT, r.c.state);
}

/* After 49.7 days of uptime the elapsed-time arithmetic wraps; readings must
 * stay valid while K1 stays on (and the trips must stay armed). A first run
 * finds how long reaching RUN takes, a second starts that far below the wrap. */
static void test_readings_stay_valid_across_the_clock_wrap(void)
{
    rig_running(&r);
    uint32_t took = r.now - 1000;
    rig_init(&r);
    r.now = (uint32_t)(0u - took - 2000u);
    rig_running(&r);
    TEST_ASSERT_TRUE(r.c.rd_valid);
    uint32_t before = r.now;
    for (int i = 0; i < 6000; i++) {
        rig_step(&r);
        TEST_ASSERT_TRUE(r.c.rd_valid);
        TEST_ASSERT_EQUAL_STRING("RUN", fc_state_name(r.c.state));
    }
    TEST_ASSERT_TRUE_MESSAGE(r.now < before, "the clock did not wrap");
}

static void test_radiation_trip(void)
{
    rig_running(&r);
    r.pl.gm_extra_cps = 200.0f;
    rig_expect_fault(&r, FC_F_XRAY, 3000);
    rig_run(&r, 8000);      /* the supply has to bleed down first */
    TEST_ASSERT_EQUAL_STRING("radiation still high", rig_reset(&r));
}

static void test_hv_monitor_lost(void)
{
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":30}");
    r.pl.hv_mon_dead = true;
    for (int i = 0; i < 60000 && !r.out.hv_enable; i++)
        rig_step(&r);
    TEST_ASSERT_TRUE(r.out.hv_enable);
    rig_expect_fault(&r, FC_F_HV_MON, 310);    /* the supply is running away */
    TEST_ASSERT_FALSE(r.out.hv_enable);
}

static void test_hv_monitor_lost_before_an_arc_retry(void)
{
    rig_running(&r);
    r.pl.arc_now = 3;
    for (int i = 0; i < 100 && r.out.hv_enable; i++)
        rig_step(&r);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    r.pl.hv_mon_dead = true;
    for (int i = 0; i < 20000 && !r.out.hv_enable; i++)
        rig_step(&r);
    TEST_ASSERT_TRUE(r.out.hv_enable);
    rig_expect_fault(&r, FC_F_HV_MON, 310);
}

/* The inverter's bus over-voltage latch may fire on a dead HV_MON before the
 * 300 ms check does. That must not be retried into. */
static void test_latch_on_the_enable_step_is_not_retried(void)
{
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":30}");
    r.pl.hv_mon_dead = true;
    for (int i = 0; i < 60000 && !r.out.hv_enable; i++)
        rig_step(&r);
    TEST_ASSERT_TRUE(r.out.hv_enable);
    r.pl.arc_now = 3;
    rig_expect_fault(&r, FC_F_ARC, 100);
    TEST_ASSERT_FALSE(r.out.hv_enable);
}

static void test_supply_that_ignores_disable(void)
{
    /* K1 dropping on a stop kills a supply that ignores HV_ENABLE (it loses its
     * 12 V), so it is seen where K1 is up with HV_ENABLE low: after arming. */
    rig_ready(&r);
    r.c.cfg.stuck_ms = 3000;        /* the arm window is shorter than 10 s */
    r.pl.kv = 30.0f;
    r.pl.supply_stuck_on = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_expect_fault(&r, FC_F_HV_STUCK, 14000);
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_EQUAL_STRING("HV still present", rig_reset(&r));
}

/* With no gas load only the bleeders discharge the multiplier (tau 2.7 s),
 * which is slow but is not a stuck supply. */
static void test_slow_bleed_is_not_a_stuck_supply(void)
{
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":40}");
    TEST_ASSERT_TRUE(rig_until(&r, FC_RUN, 90000));
    r.pl.gas_empty = true;
    rig_run(&r, 500);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    r.pl.p = 0.001f;
    rig_run(&r, 20000);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
    TEST_ASSERT_TRUE(r.pl.kv < 1.0f);
}

static void test_hv_monitor_lost_while_current_flows(void)
{
    rig_running(&r);
    /* first taken for an arc; the retry ramp then finds no voltage */
    run_with_monitor(0.2f, 10.0f, 15000);
    TEST_ASSERT_EQUAL_STRING("hv_monitor", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.hv_enable);
}

static void test_overvoltage(void)
{
    rig_running(&r);
    run_with_monitor(43.3f, 5.0f, 20);     /* below the 44 kV hardware latch */
    TEST_ASSERT_EQUAL_STRING("overvolt", fc_fault_name(r.c.fault));
}

static void test_overvoltage_trip_follows_the_hardware_level(void)
{
    r.cfg.hw_ovp_kv = 48.0f;
    fc_init(&r.c, &r.cfg, false);
    rig_running(&r);
    run_with_monitor(45.0f, 5.0f, 20);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
    run_with_monitor(47.5f, 5.0f, 20);
    TEST_ASSERT_EQUAL_STRING("overvolt", fc_fault_name(r.c.fault));
}

static void test_current_without_voltage_is_a_monitor_fault(void)
{
    rig_start(&r, "{\"cmd\":\"start\",\"kv\":30}");
    for (int k = 0; k < 90000 && !r.out.hv_enable; k++)
        rig_step(&r);
    TEST_ASSERT_TRUE(r.out.hv_enable);
    run_with_monitor(0.6f, 3.0f, 100);
    TEST_ASSERT_EQUAL_STRING("hv_monitor", fc_fault_name(r.c.fault));
}

static void test_voltage_above_setpoint(void)
{
    rig_running(&r);
    run_with_monitor(39.5f, 8.0f, 2100);
    TEST_ASSERT_EQUAL_STRING("overvolt", fc_fault_name(r.c.fault));
}

static void test_nan_monitor_is_a_fault(void)
{
    rig_running(&r);
    run_with_monitor(0.0f / 0.0f, 5.0f, 20);
    TEST_ASSERT_EQUAL_STRING("overvolt", fc_fault_name(r.c.fault));
}

static void test_overcurrent(void)
{
    rig_ready(&r);
    rig_arm_and_settle(&r);
    run_with_monitor(0.0f, 27.0f, 60);
    TEST_ASSERT_EQUAL_STRING("overcurrent", fc_fault_name(r.c.fault));
}

/* ---- supervision ------------------------------------------------------- */

static void test_host_silence_drops_hv(void)
{
    rig_running(&r);
    r.ping = false;
    rig_expect_fault(&r, FC_F_HOST_LOST, r.cfg.host_timeout_ms + 1100);
}

static void test_tcp_ping_is_no_heartbeat(void)
{
    rig_running(&r);
    r.ping = false;
    for (int i = 0; i < 5; i++) {
        rig_run(&r, 900);
        rig_cmd_from(&r, "{\"cmd\":\"ping\"}", FC_SRC_TCP);
    }
    TEST_ASSERT_EQUAL_STRING("host_lost", fc_fault_name(r.c.fault));
}

static void test_stalled_loop(void)
{
    rig_running(&r);
    r.now += 500;
    rig_step(&r);
    rig_expect_fault(&r, FC_F_LOOP, 1);
}

/* ---- K1_PERMIT, EN_READBACK and invalid readings ----------------------- */

/* Watch K1_PERMIT for ms steps: every rise must come with HV_ENABLE low and the
 * setpoint at zero. Returns the number of rises. */
static int watch_permit_rises(uint32_t ms)
{
    int rises = 0;
    bool prev = r.out.k1_permit;
    while (ms--) {
        rig_step(&r);
        if (r.out.k1_permit && !prev) {
            rises++;
            TEST_ASSERT_FALSE(r.out.hv_enable);
            TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.set_kv);
        }
        prev = r.out.k1_permit;
    }
    return rises;
}

static void test_arming_runs_the_k1_self_test(void)
{
    rig_ready(&r);
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_FALSE(r.c.rd_valid);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    /* start waits for the test and the readings */
    TEST_ASSERT_EQUAL_STRING("arming: K1 self-test running",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    /* the pass alone is not enough: the 12 V must be back up (readings valid) */
    for (int i = 0; i < 4000 && !r.c.en_open_ok; i++) rig_run(&r, 1);
    TEST_ASSERT_TRUE(r.c.en_open_ok);
    TEST_ASSERT_FALSE(r.c.rd_valid);
    TEST_ASSERT_EQUAL_STRING("K1 not up yet",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    rig_run(&r, 2000);
    TEST_ASSERT_TRUE(r.c.rd_valid);
    TEST_ASSERT_TRUE(r.out.k1_permit);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    /* a restart forgets the test */
    fc_init(&r.c, &r.cfg, false);
    rig_run(&r, 10);
    TEST_ASSERT_FALSE(r.c.en_open_ok);
    TEST_ASSERT_FALSE(r.out.k1_permit);
}

/* The permit rises only with HV_ENABLE low and the setpoint at zero, through a
 * whole run with arcs, a stop and a second run. */
static void test_permit_rises_only_with_hv_off_and_setpoint_zero(void)
{
    rig_ready(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    watch_permit_rises(2000);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    TEST_ASSERT_TRUE(rig_until(&r, FC_RUN, 90000));
    r.pl.arc_now = 3;
    watch_permit_rises(10000);
    TEST_ASSERT_TRUE(r.out.k1_permit);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    watch_permit_rises(100);
    TEST_ASSERT_TRUE(rig_until(&r, FC_READY, 120000));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    watch_permit_rises(3000);
}

static void test_permit_drops_on_stop_off_and_lapse(void)
{
    rig_ready(&r);
    rig_arm_and_settle(&r);
    TEST_ASSERT_TRUE(r.out.k1_permit);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_step(&r);
    TEST_ASSERT_FALSE(r.out.k1_permit);
    rig_run(&r, 2000);
    TEST_ASSERT_FALSE(r.out.k1_permit);         /* not armed: stays low */
    TEST_ASSERT_FALSE(r.c.rd_valid);

    rig_arm_and_settle(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"off\"}"));
    TEST_ASSERT_FALSE(r.out.k1_permit);         /* at once, in the command */
    rig_run(&r, 100);
    TEST_ASSERT_FALSE(r.out.k1_permit);

    rig_ready(&r);
    rig_arm_and_settle(&r);
    rig_run(&r, r.cfg.arm_timeout_ms + 100);    /* the arm lapses */
    TEST_ASSERT_FALSE(r.c.armed);
    TEST_ASSERT_FALSE(r.out.k1_permit);
}

static void test_permit_drops_on_a_fault_and_in_run_on_stop(void)
{
    rig_running(&r);
    TEST_ASSERT_TRUE(r.out.k1_permit);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_run(&r, 50);
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_FALSE(r.out.hv_enable);

    rig_init(&r);
    rig_running(&r);
    r.pl.gm_extra_cps = 200.0f;
    rig_expect_fault(&r, FC_F_XRAY, 3000);
    TEST_ASSERT_FALSE(r.out.k1_permit);
}

/* The readback must come up within 100 ms of K1 on. */
static void test_k1_that_does_not_pull_in_is_a_fault(void)
{
    rig_ready(&r);
    r.pl.k1_stuck_open = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 60);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));  /* inside 100 ms */
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_EQUAL_STRING("not ready", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    /* the mismatch latches: K1 is not raised again, reset is refused, even
     * with the cause gone, until the controller restarts */
    TEST_ASSERT_EQUAL_STRING("enable readback mismatch",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_INT(0, watch_permit_rises(1000));
    r.pl.k1_stuck_open = false;
    TEST_ASSERT_EQUAL_STRING("enable readback mismatch",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_init(&r);                       /* restart */
    rig_ready(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

/* A shorted K1_PERMIT FET pulls K1 in with the permit low: the readback is
 * high while K1 should be off. */
static void test_k1_permit_fet_shorted_is_a_fault(void)
{
    r.pl.k1_fet_short = true;
    rig_run(&r, 300);
    TEST_ASSERT_EQUAL_STRING("FAULT", fc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_EQUAL_STRING("enable switch shorted", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_STRING("not ready", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_k1_permit_fet_shorted_while_armed_is_a_fault(void)
{
    rig_ready(&r);
    rig_arm_and_settle(&r);
    r.pl.k1_fet_short = true;           /* the permit now goes low but K1 stays in */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_run(&r, 300);
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_FALSE(r.out.k1_permit);
}

/* A loop-side switch shorted before power-up shows only with K1 off and the
 * 12 V still up: the self-test's drop is the first look. */
static void test_loop_side_short_present_at_power_up_is_caught_by_arming(void)
{
    r.pl.en_loop_short = true;
    rig_ready(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 3000);
    TEST_ASSERT_TRUE(r.c.en_open_bad);
    TEST_ASSERT_FALSE(r.c.en_open_ok);
    TEST_ASSERT_EQUAL_STRING("FAULT", fc_state_name(r.c.state));
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_EQUAL_STRING("not ready", rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_EQUAL_STRING("enable switch shorted", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
}

static void test_loop_side_short_is_seen_when_the_loop_opens(void)
{
    rig_ready(&r);
    rig_arm_and_settle(&r);
    r.pl.en_loop_short = true;
    r.pl.interlock_open = true;
    rig_run(&r, 400);
    TEST_ASSERT_TRUE(r.c.en_open_bad);
    TEST_ASSERT_EQUAL_STRING("FAULT", fc_state_name(r.c.state));
    r.pl.interlock_open = false;
    r.pl.en_loop_short = false;      /* even if it clears, a restart is needed */
    rig_run(&r, 2000);
    TEST_ASSERT_EQUAL_STRING("enable switch shorted", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_STRING("FAULT", fc_state_name(r.c.state));
}

static void test_loop_side_short_in_run_reports_the_first_cause(void)
{
    rig_running(&r);
    r.pl.en_loop_short = true;
    r.pl.interlock_open = true;
    rig_run(&r, 400);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_EQUAL_STRING("interlock", fc_fault_name(r.c.fault));
    r.pl.interlock_open = false;
    r.pl.en_loop_short = false;
    rig_run(&r, 2000);
    TEST_ASSERT_EQUAL_STRING("enable switch shorted", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
}

static void test_healthy_loop_opening_is_not_a_readback_fault(void)
{
    rig_ready(&r);
    rig_arm_and_settle(&r);
    r.pl.interlock_open = true;
    rig_run(&r, 1000);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.c.en_open_bad);
    r.pl.interlock_open = false;
    rig_run(&r, 1000);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
}

/* A K1 drop shorter than the window passes nothing: the window test comes
 * round again. */
static void test_a_k1_drop_inside_the_window_does_not_pass(void)
{
    rig_ready(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 400);                   /* K1 up, 12 V up */
    r.pl.interlock_open = true;
    rig_run(&r, 100);                   /* window not over */
    r.pl.interlock_open = false;
    rig_run(&r, 100);
    TEST_ASSERT_FALSE(r.c.en_open_ok);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_EQUAL_STRING("arming: K1 self-test running",
                             rig_cmd(&r, "{\"cmd\":\"start\",\"kv\":30}"));
    rig_run(&r, 3000);                  /* the self-test runs a full window */
    TEST_ASSERT_TRUE(r.c.en_open_ok);
}

/* The window test needs the readback to have shown high before: an opening
 * that follows a closure with no 12 V (J_HV unplugged) proves nothing. */
static void test_a_closure_that_never_read_high_does_not_pass(void)
{
    rig_ready(&r);
    r.pl.jhv_unplugged = true;          /* the readback cannot read high */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 600);
    r.pl.jhv_unplugged = false;
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.c.en_open_ok);
}

/* Any high reading inside the window blocks the pass, even one that is not
 * held long enough to be a fault. */
static void test_a_chattering_loop_side_short_does_not_pass(void)
{
    rig_ready(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    while (r.out.k1_permit || !r.c.rd_valid)    /* until the self-test drops K1 */
        rig_step(&r);
    while (r.out.k1_permit)
        rig_step(&r);
    rig_step(&r);
    rig_run(&r, 5);
    r.pl.en_loop_short = true;  rig_run(&r, 30);    /* high under 50 ms */
    r.pl.en_loop_short = false; rig_run(&r, 60);
    r.pl.en_loop_short = true;  rig_run(&r, 30);    /* high under 50 ms */
    r.pl.en_loop_short = false; rig_run(&r, 100);
    TEST_ASSERT_FALSE(r.c.en_open_bad);              /* no short held for 50 ms */
    TEST_ASSERT_FALSE(r.c.en_open_ok);
    TEST_ASSERT_FALSE(r.out.k1_permit);
    rig_run(&r, 3000);                  /* a later clean window passes */
    TEST_ASSERT_TRUE(r.c.en_open_ok);
}

/* K1 on with HV_ENABLE low must read high: low means the logic-side switch is
 * shorted or J_HV is unplugged. */
static void test_logic_side_short_is_a_fault_that_blocks_arming(void)
{
    rig_ready(&r);
    r.pl.en_logic_short = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 50);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));  /* not yet 100 ms */
    rig_run(&r, 200);
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    /* every reset used to raise K1 again for 100 ms: now none does */
    for (int i = 0; i < 5; i++) {
        TEST_ASSERT_EQUAL_STRING("enable readback mismatch",
                                 rig_cmd(&r, "{\"cmd\":\"reset\"}"));
        TEST_ASSERT_EQUAL_INT(0, watch_permit_rises(300));
    }
    r.pl.en_logic_short = false;
    rig_run(&r, 200);
    TEST_ASSERT_EQUAL_STRING("enable readback mismatch",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_init(&r);                       /* only a restart clears it */
    rig_ready(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_j_hv_unplugged_is_a_fault(void)
{
    rig_ready(&r);
    r.pl.jhv_unplugged = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 400);
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_EQUAL_STRING("enable readback mismatch",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    r.pl.jhv_unplugged = false;         /* plugged in again: still latched */
    TEST_ASSERT_EQUAL_STRING("enable readback mismatch",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_init(&r);
    rig_ready(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
}

static void test_readback_stuck_with_hv_enabled_is_a_fault(void)
{
    rig_running(&r);
    TEST_ASSERT_TRUE(r.out.hv_enable);
    r.pl.en_logic_short = true;      /* a high readback while HV_ENABLE is high is wrong */
    r.pl.jhv_unplugged = false;
    /* the plant only shows high with HV off, so feed the readback by hand */
    for (int k = 0; k < 200 && r.c.state != FC_FAULT; k++) {
        r.now++;
        fc_plant_step(&r.pl, 0.001f, &r.out, &r.in);
        r.in.en_readback = true;
        fc_step(&r.c, r.now, &r.in, &r.out);
    }
    TEST_ASSERT_EQUAL_STRING("en_readback", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.out.hv_enable);
}

static void test_no_readback_fault_in_a_normal_run(void)
{
    rig_running(&r);
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_run(&r, 3000);
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
}

static void test_open_loop_readings_are_invalid_not_a_fault(void)
{
    char buf[FC_RECORD_MAX];
    rig_ready(&r);
    rig_arm_and_settle(&r);
    TEST_ASSERT_TRUE(r.c.rd_valid);
    r.pl.interlock_open = true;
    rig_run(&r, 1000);
    /* FAULT reads low and HV_MON 0 with the inverter's 12 V gone */
    TEST_ASSERT_EQUAL_STRING("none", fc_fault_name(r.c.fault));
    TEST_ASSERT_FALSE(r.c.rd_valid);
    fc_record(&r.c, buf, sizeof(buf));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"kv\":null"));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"ma\":null"));
    /* closing the loop alone does not bring K1 back: the arm is gone */
    r.pl.interlock_open = false;
    rig_run(&r, 1000);
    TEST_ASSERT_FALSE(r.c.rd_valid);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 100);
    TEST_ASSERT_FALSE(r.c.rd_valid);    /* K1 up, 12 V not settled */
    rig_run(&r, 1000);
    TEST_ASSERT_TRUE(r.c.rd_valid);
}

static void test_reset_waits_for_valid_readings(void)
{
    rig_running(&r);
    r.pl.interlock_open = true;
    rig_run(&r, 10);
    TEST_ASSERT_EQUAL_STRING("interlock", fc_fault_name(r.c.fault));
    rig_run(&r, 5000);
    TEST_ASSERT_EQUAL_STRING("interlock open", rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    r.pl.interlock_open = false;
    rig_run(&r, 100);
    /* the first reset raises K1 to read HV, the next one checks it */
    TEST_ASSERT_EQUAL_STRING("checking HV: K1 coming up, retry reset",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 5);
    TEST_ASSERT_TRUE(r.out.k1_permit);
    TEST_ASSERT_FALSE(r.out.hv_enable);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r.out.set_kv);
    rig_run(&r, 100);
    TEST_ASSERT_EQUAL_STRING("checking HV: K1 coming up, retry reset",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 600);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"reset\"}"));
}

/* The look at HV is bounded: it ends after PROBE_MS, when the loop opens, and
 * (latched) when it sees HV with the supply held off. */
static void test_the_reset_probe_ends_by_itself(void)
{
    rig_running(&r);
    r.pl.interlock_open = true;
    rig_run(&r, 10);
    r.pl.interlock_open = false;
    rig_run(&r, 5000);
    TEST_ASSERT_EQUAL_STRING("checking HV: K1 coming up, retry reset",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 4000);
    TEST_ASSERT_TRUE(r.out.k1_permit);          /* still looking */
    rig_run(&r, 1500);
    TEST_ASSERT_FALSE(r.out.k1_permit);         /* 5 s: over, K1 drops */
    /* a second look, and the loop opens during it: K1 drops and stays off
     * when the loop closes again, with no re-arm delay bypassed */
    TEST_ASSERT_EQUAL_STRING("checking HV: K1 coming up, retry reset",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    rig_run(&r, 300);
    TEST_ASSERT_TRUE(r.out.k1_permit);
    r.pl.interlock_open = true;
    rig_run(&r, 5);
    TEST_ASSERT_FALSE(r.out.k1_permit);
    r.pl.interlock_open = false;
    TEST_ASSERT_EQUAL_INT(0, watch_permit_rises(1000));
}

static void test_a_stuck_supply_is_not_powered_again_by_resets(void)
{
    rig_ready(&r);
    r.c.cfg.stuck_ms = 3000;
    r.pl.kv = 30.0f;
    r.pl.supply_stuck_on = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_expect_fault(&r, FC_F_HV_STUCK, 14000);
    rig_run(&r, 500);
    TEST_ASSERT_EQUAL_STRING("checking HV: K1 coming up, retry reset",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    int up = 0;
    for (int i = 0; i < 4000; i++) { rig_step(&r); up += r.out.k1_permit; }
    TEST_ASSERT_TRUE(up < 1500);                /* seen HV, dropped at once */
    TEST_ASSERT_FALSE(r.out.k1_permit);
    TEST_ASSERT_EQUAL_STRING("HV present with K1 up: restart the controller",
                             rig_cmd(&r, "{\"cmd\":\"reset\"}"));
    TEST_ASSERT_EQUAL_INT(0, watch_permit_rises(2000));
}

/* K1 dropping before the 12 V came up proves nothing about a loop-side short. */
static void test_a_k1_drop_before_the_12v_is_up_gives_no_credit(void)
{
    rig_ready(&r);
    r.pl.en_loop_short = true;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_run(&r, 120);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"stop\"}"));
    rig_run(&r, 1500);
    TEST_ASSERT_FALSE(r.c.en_open_ok);
    TEST_ASSERT_TRUE(rig_until(&r, FC_READY, 5000));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"arm\"}"));
    rig_expect_fault(&r, FC_F_EN_READBACK, 4000);   /* the real test sees it */
    TEST_ASSERT_FALSE(r.c.en_open_ok);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_interlock_open_drops_hv_in_one_step);
    RUN_TEST(test_fault_is_latched_and_reset_does_not_restart);
    RUN_TEST(test_abnormal_reset_boots_into_fault);
    RUN_TEST(test_fault_line_held_is_an_inverter_fault);
    RUN_TEST(test_one_arc_backs_off_and_retries_lower);
    RUN_TEST(test_current_step_alone_is_an_arc);
    RUN_TEST(test_voltage_collapse_alone_is_an_arc);
    RUN_TEST(test_inverter_arc_pulse_counts);
    RUN_TEST(test_repeated_arcs_latch_a_fault);
    RUN_TEST(test_arcing_above_a_voltage_settles_below_it);
    RUN_TEST(test_arcing_at_low_voltage_ends_in_fault);
    RUN_TEST(test_open_gauge_wire_p2);
    RUN_TEST(test_open_p2_wire_is_caught_while_pumping);
    RUN_TEST(test_dead_gauge_p1);
    RUN_TEST(test_dead_p2_is_not_taken_for_good_vacuum);
    RUN_TEST(test_dead_p2_at_air_disagrees_with_p1);
    RUN_TEST(test_frozen_p2_is_caught);
    RUN_TEST(test_air_leak_is_a_runaway);
    RUN_TEST(test_empty_gas_bottle);
    RUN_TEST(test_dead_gm_tube);
    RUN_TEST(test_dead_gm_blocks_start);
    RUN_TEST(test_pulse_rates_across_the_clock_wrap);
    RUN_TEST(test_readings_stay_valid_across_the_clock_wrap);
    RUN_TEST(test_radiation_trip);
    RUN_TEST(test_hv_monitor_lost);
    RUN_TEST(test_hv_monitor_lost_before_an_arc_retry);
    RUN_TEST(test_latch_on_the_enable_step_is_not_retried);
    RUN_TEST(test_hv_monitor_lost_while_current_flows);
    RUN_TEST(test_current_without_voltage_is_a_monitor_fault);
    RUN_TEST(test_supply_that_ignores_disable);
    RUN_TEST(test_slow_bleed_is_not_a_stuck_supply);
    RUN_TEST(test_overvoltage);
    RUN_TEST(test_overvoltage_trip_follows_the_hardware_level);
    RUN_TEST(test_voltage_above_setpoint);
    RUN_TEST(test_nan_monitor_is_a_fault);
    RUN_TEST(test_overcurrent);
    RUN_TEST(test_host_silence_drops_hv);
    RUN_TEST(test_tcp_ping_is_no_heartbeat);
    RUN_TEST(test_stalled_loop);
    RUN_TEST(test_arming_runs_the_k1_self_test);
    RUN_TEST(test_permit_rises_only_with_hv_off_and_setpoint_zero);
    RUN_TEST(test_permit_drops_on_stop_off_and_lapse);
    RUN_TEST(test_permit_drops_on_a_fault_and_in_run_on_stop);
    RUN_TEST(test_k1_that_does_not_pull_in_is_a_fault);
    RUN_TEST(test_k1_permit_fet_shorted_is_a_fault);
    RUN_TEST(test_k1_permit_fet_shorted_while_armed_is_a_fault);
    RUN_TEST(test_loop_side_short_present_at_power_up_is_caught_by_arming);
    RUN_TEST(test_loop_side_short_is_seen_when_the_loop_opens);
    RUN_TEST(test_loop_side_short_in_run_reports_the_first_cause);
    RUN_TEST(test_healthy_loop_opening_is_not_a_readback_fault);
    RUN_TEST(test_a_k1_drop_inside_the_window_does_not_pass);
    RUN_TEST(test_a_closure_that_never_read_high_does_not_pass);
    RUN_TEST(test_a_chattering_loop_side_short_does_not_pass);
    RUN_TEST(test_logic_side_short_is_a_fault_that_blocks_arming);
    RUN_TEST(test_j_hv_unplugged_is_a_fault);
    RUN_TEST(test_readback_stuck_with_hv_enabled_is_a_fault);
    RUN_TEST(test_no_readback_fault_in_a_normal_run);
    RUN_TEST(test_open_loop_readings_are_invalid_not_a_fault);
    RUN_TEST(test_reset_waits_for_valid_readings);
    RUN_TEST(test_the_reset_probe_ends_by_itself);
    RUN_TEST(test_a_stuck_supply_is_not_powered_again_by_resets);
    RUN_TEST(test_a_k1_drop_before_the_12v_is_up_gives_no_credit);
    return UNITY_END();
}
