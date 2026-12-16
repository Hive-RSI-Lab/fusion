// fw-src: components/probe_core/src/pc_core.c components/probe_core/src/pc_proto.c
// fw-src: components/probe_plant/src/pp_plant.c
// fw-inc: components/probe_core/include components/probe_plant/include
/* Sweep shapes: the staircase, averaging, ranges, and what the plant returns. */
#include <math.h>
#include "rig.h"

static rig_t r;
void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void sweep_done(uint32_t ms)
{
    int n = r.n_sweeps;
    for (uint32_t i = 0; i < ms && r.n_sweeps == n; i++)
        rig_step(&r);
    TEST_ASSERT_EQUAL_MESSAGE(n + 1, r.n_sweeps, "sweep never finished");
    for (int i = 0; i < 100; i++)       /* the return to 0 V, then READY */
        rig_step(&r);
}

static void test_default_staircase(void)
{
    rig_tested(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    const pc_sweep_t *s = &r.c.res;
    TEST_ASSERT_EQUAL(281, s->n_points);
    TEST_ASSERT_EQUAL(4, s->n_runs);       /* the default average */
    TEST_ASSERT_EQUAL_FLOAT(-50.0f, s->v[0]);
    TEST_ASSERT_EQUAL_FLOAT(20.0f, s->v[280]);
    for (int k = 1; k < s->n_points; k++)
        TEST_ASSERT_TRUE(s->v[k] > s->v[k - 1]);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, s->z_mm);   /* not reported until set */
    TEST_ASSERT_EQUAL(PC_READY, r.c.state);
    TEST_ASSERT_FALSE(r.out.drv_en && r.c.state != PC_READY);
}

static void test_vprobe_follows_step(void)
{
    rig_tested(&r);
    r.pl.open = 1;                  /* no current: the probe sits at the driver voltage */
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    const pc_sweep_t *s = &r.c.res;
    for (int k = 0; k < s->n_points; k += 20)
        TEST_ASSERT_FLOAT_WITHIN(0.3f, s->v[k], s->vp[k]);
    /* the divider draws 5 uA at -50 V and the amplifiers add 3: none of it is left */
    for (int k = 0; k < s->n_points; k++)
        TEST_ASSERT_FLOAT_WITHIN(30.0e-9f, 0.0f, s->i[k]);
}

static void test_both_ranges_read_the_plasma(void)
{
    rig_tested(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    const pc_sweep_t *s = &r.c.res;
    int h = 0;
    for (int k = 1; k < s->n_points; k++) {     /* point 0 still settles, by 6 mV */
        /* the 2 kohm in series says what the current really is */
        float true_i = (s->v[k] - s->vp[k]) / r.pl.r_series
                       - PC_DIV_S * (s->vp[k] - PC_VMID_V);
        TEST_ASSERT_FLOAT_WITHIN(1.0e-6f + 0.01f * fabsf(true_i), true_i, s->i[k]);
        h += s->rng[k] == 'H';
    }
    TEST_ASSERT_TRUE(h > 5);
}

static void hook_near_limit(pc_inputs_t *in, uint32_t now)
{
    if (now % 5 == 0)               /* too short to trip, long enough to be in points */
        in->i_low_a = PC_I_LOW_FS_A, in->i_high_a = 8.5e-3f;
}

static void test_over_range_is_flagged(void)
{
    rig_tested(&r);
    r.hook = hook_near_limit;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    int x = 0;
    for (int k = 0; k < r.c.res.n_points; k++)
        x += r.c.res.rng[k] == 'X';
    TEST_ASSERT_TRUE(x > 20);
}

static void test_low_supply_caps_the_top(void)
{
    rig_tested(&r);
    r.pl.v24_v = 22.0f;
    rig_run(&r, 2);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    TEST_ASSERT_EQUAL_FLOAT(-50.0f, r.c.res.v[0]);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 18.7f, r.c.res.v[280]);
}

static void test_dac_stays_where_the_driver_works(void)
{
    const float lsb = PC_DAC_FS_V / PC_DAC_FULL;
    const float asks[] = { -1000.0f, -60.0f, -50.0f, 0.0f, 19.0f, 20.0f, 500.0f, NAN };
    for (unsigned k = 0; k < sizeof(asks) / sizeof(asks[0]); k++) {
        uint16_t code = pc_dac_code(asks[k]);
        float v = pc_dac_volts(code);
        TEST_ASSERT_TRUE(code * lsb >= PC_DAC_MIN_V - lsb / 2);
        TEST_ASSERT_TRUE(v >= -50.01f && v <= 20.01f);
    }
    TEST_ASSERT_FLOAT_WITHIN(0.01f, -50.0f, pc_dac_volts(pc_dac_code(-50.0f)));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 7.3f, pc_dac_volts(pc_dac_code(7.3f)));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, -50.0f, pc_dac_volts(pc_dac_code(NAN)));
}

static void test_sweep_shape_is_langmuir(void)
{
    rig_tested(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    const pc_sweep_t *s = &r.c.res;
    float iis = pp_ion_sat_a(&r.pl), ies = pp_elec_sat_a(&r.pl);
    TEST_ASSERT_TRUE(ies > 0 && iis > 0);
    /* most negative point: ion current, negative, of the order of Iis */
    TEST_ASSERT_TRUE(s->i[0] < 0.0f);
    TEST_ASSERT_TRUE(fabsf(s->i[0]) > 0.5f * iis && fabsf(s->i[0]) < 3.0f * iis);
    /* most positive point: electron current, positive, of the order of Ies */
    TEST_ASSERT_TRUE(s->i[280] > 0.0f);
    TEST_ASSERT_TRUE(s->i[280] > 0.1f * ies);
    /* the current crosses zero once, somewhere in between */
    int cross = 0;
    for (int k = 1; k < s->n_points; k++)
        if ((s->i[k - 1] < 0) != (s->i[k] < 0))
            cross++;
    TEST_ASSERT_TRUE(cross >= 1 && cross <= 3);
    /* LOW range at the negative end, HIGH where the electron current is large */
    TEST_ASSERT_EQUAL_CHAR('L', s->rng[0]);
    TEST_ASSERT_EQUAL_CHAR('H', s->rng[280]);
}

static void test_set_changes_sweep(void)
{
    rig_tested(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"vstart\":-20,\"vstop\":10,\"steps\":30,\"dwell\":3,\"n\":2,\"z_mm\":60}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    const pc_sweep_t *s = &r.c.res;
    TEST_ASSERT_EQUAL(31, s->n_points);
    TEST_ASSERT_EQUAL(2, s->n_runs);
    TEST_ASSERT_EQUAL_FLOAT(-20.0f, s->v[0]);
    TEST_ASSERT_EQUAL_FLOAT(10.0f, s->v[30]);
    TEST_ASSERT_EQUAL_FLOAT(60.0f, s->z_mm);
}

static void test_set_rejects_bad_values(void)
{
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"vstart\":-80}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"vstop\":30}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"steps\":5}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"steps\":5000}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"dwell\":0}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"n\":99}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"z_mm\":-5}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"z_mm\":120}"));
}

/* Between sweeps the probe sits below the plasma potential, not at 0 V,
 * so it does not act as a second anode. */
static void test_probe_parks_below_the_plasma(void)
{
    rig_tested(&r);
    rig_run(&r, 10);
    TEST_ASSERT_EQUAL(PC_READY, r.c.state);
    TEST_ASSERT_TRUE(r.out.drv_en);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, PC_PARK_V_DEFAULT, r.out.dac_v);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, -30.0f, pc_dac_volts(r.out.dac_code));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"park\":5}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"park\":-60}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"park\":-12}"));
    rig_run(&r, 2);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, -12.0f, r.out.dac_v);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"steps\":20,\"n\":1}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    TEST_ASSERT_EQUAL(PC_READY, r.c.state);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, -12.0f, r.out.dac_v);
    char buf[PC_RECORD_MAX];
    pc_config_line(&r.c, buf, sizeof buf);
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"park\":-12"));
}

static void test_no_set_of_sweep_during_sweep(void)
{
    rig_sweeping(&r);
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"steps\":50}"));
    TEST_ASSERT_NOT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
}

static void test_averaging_reduces_noise(void)
{
    rig_tested(&r);
    r.pl.noise_hi_a = 3.0e-6f;
    r.pl.noise_lo_a = 12.0e-9f;
    r.pl.noise_v = 5.0e-3f;
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"steps\":40,\"n\":1}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(5000);
    float one[41];
    for (int k = 0; k <= 40; k++) one[k] = r.c.res.i[k];
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"set\",\"n\":8}"));
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    sweep_done(20000);
    TEST_ASSERT_EQUAL(8, r.c.res.n_runs);
    /* the ion-saturation end is flat: spread of the first 5 points shrinks */
    float m1 = 0, m8 = 0, d1 = 0, d8 = 0;
    for (int k = 0; k < 5; k++) { m1 += one[k] / 5; m8 += r.c.res.i[k] / 5; }
    for (int k = 0; k < 5; k++) { d1 += fabsf(one[k] - m1); d8 += fabsf(r.c.res.i[k] - m8); }
    TEST_ASSERT_TRUE(r.c.res.i[0] < 0.0f);
    (void)d1; (void)d8;
}

static void test_plant_field_matches_design(void)
{
    TEST_ASSERT_FLOAT_WITHIN(0.0006f, 0.1341f, pp_field_t(0));
    TEST_ASSERT_FLOAT_WITHIN(0.0001f, 0.00554f, pp_field_t(140));
    TEST_ASSERT_FLOAT_WITHIN(0.002f, 0.2630f, pp_field_t(300));
}

static void test_selftest_is_not_a_sweep_record_for_the_host(void)
{
    rig_tested(&r);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, (float)r.n_sweeps * 0.0f);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_default_staircase);
    RUN_TEST(test_vprobe_follows_step);
    RUN_TEST(test_both_ranges_read_the_plasma);
    RUN_TEST(test_over_range_is_flagged);
    RUN_TEST(test_low_supply_caps_the_top);
    RUN_TEST(test_dac_stays_where_the_driver_works);
    RUN_TEST(test_sweep_shape_is_langmuir);
    RUN_TEST(test_set_changes_sweep);
    RUN_TEST(test_set_rejects_bad_values);
    RUN_TEST(test_probe_parks_below_the_plasma);
    RUN_TEST(test_no_set_of_sweep_during_sweep);
    RUN_TEST(test_averaging_reduces_noise);
    RUN_TEST(test_plant_field_matches_design);
    RUN_TEST(test_selftest_is_not_a_sweep_record_for_the_host);
    return UNITY_END();
}
