// fw-src: components/hts_core/src/hc_conv.c
// fw-inc: components/hts_core/include
/* Board scalings against hand numbers from blocks.md. */
#include <math.h>
#include "hc_conv.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

static void test_ads_code_sign_extends(void)
{
    const uint8_t max[3] = { 0x7F, 0xFF, 0xFF }, neg1[3] = { 0xFF, 0xFF, 0xFF },
                  min[3] = { 0x80, 0x00, 0x00 }, one[3] = { 0x00, 0x00, 0x01 };
    TEST_ASSERT_EQUAL_INT32(8388607, hc_ads_code(max));
    TEST_ASSERT_EQUAL_INT32(-1, hc_ads_code(neg1));
    TEST_ASSERT_EQUAL_INT32(-8388608, hc_ads_code(min));
    TEST_ASSERT_EQUAL_INT32(1, hc_ads_code(one));
}

static void test_ads_full_scale(void)
{
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 1.25f, hc_ads_volts(8388608, 2.0f));
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, -0.625f, hc_ads_volts(-8388608, 4.0f));
}

static void test_coil_voltage_paths(void)
{
    /* 1 mV across a coil half reads 0.1 V at the in-amp, 2.6 V at its pin */
    TEST_ASSERT_FLOAT_WITHIN(1e-7f, 1e-3f, hc_coil_v(0.1f));
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 1e-3f, hc_coil_fast_v(2.6f * 0.6f, 2.5f));
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.0f, hc_coil_fast_v(1.5f, 2.5f));
}

static void test_shunt_75mv_is_50a(void)
{
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 50.0f, hc_shunt_a(0.075f));
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 48.0f, hc_shunt_a(0.072f));
}

static void test_hall_zero_and_42mt(void)
{
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.0f, hc_hall_t(1.65f * 0.75f));
    /* +42 mT: 1.65 + 1.26 = 2.91 V out of the sensor, 2.1825 V divided. (The
     * 2.33 V in blocks.md is the sensor's saturated 3.1 V output, divided.) */
    TEST_ASSERT_FLOAT_WITHIN(1e-5f, 0.042f, hc_hall_t(2.1825f));
    TEST_ASSERT_FLOAT_WITHIN(1e-5f, -0.042f, hc_hall_t(0.2925f));
}

static void test_ntc_matches_the_board_table(void)
{
    /* blocks.md: 1.88 V at 25 C, 0.695 V at 80 C, 0.44 V at 100 C */
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 25.0f, hc_ntc_c(1.88f, 2.5f));
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 80.0f, hc_ntc_c(0.695f, 2.5f));
    TEST_ASSERT_FLOAT_WITHIN(1.5f, 100.0f, hc_ntc_c(0.44f, 2.5f));
    TEST_ASSERT_TRUE(isnan(hc_ntc_c(2.5f, 2.5f)));   /* open */
    TEST_ASSERT_TRUE(isnan(hc_ntc_c(0.0f, 2.5f)));   /* short */
    TEST_ASSERT_TRUE(isnan(hc_ntc_c(NAN, 2.5f)));
}

static void test_vbat_divider(void)
{
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 3.65f, hc_vbat_v(2.7375f));
}

static void test_pt100_points(void)
{
    /* MAX31865, Rref 400: 100 ohm is code 8192, register 0x4000 */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 100.0f, hc_rtd_ohm(0x4000));
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 100.0f, hc_rtd_ohm(0x4001));  /* fault bit ignored */
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 273.15f, hc_pt100_k(100.0f));
    /* IEC 60751 table: 18.52 ohm at -200 C, 80.31 at -50 C, 138.51 at 100 C */
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 73.15f, hc_pt100_k(18.52f));
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 223.15f, hc_pt100_k(80.31f));
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 373.15f, hc_pt100_k(138.51f));
    /* LN2 at 77.4 K is about 20.4 ohm */
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 77.4f, hc_pt100_k(20.38f));
    TEST_ASSERT_TRUE(isnan(hc_pt100_k(5.0f)));
    TEST_ASSERT_TRUE(isnan(hc_pt100_k(400.0f)));
    TEST_ASSERT_TRUE(isnan(hc_pt100_k(NAN)));
}

static void test_dac_code(void)
{
    /* 3.157 V at the divider tops (the 1k series R), 1/44.2, 1.5 mOhm */
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 47.6f, hc_dac_full_a());
    TEST_ASSERT_EQUAL_UINT16(0, hc_dac_code(0.0f));
    TEST_ASSERT_EQUAL_UINT16(0, hc_dac_code(-5.0f));
    TEST_ASSERT_EQUAL_UINT16(0, hc_dac_code(NAN));
    TEST_ASSERT_EQUAL_UINT16(4095, hc_dac_code(200.0f));
    /* 90 A total is 45 A per channel */
    uint16_t c = hc_dac_code(90.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 45.0f, c / 4095.0f * hc_dac_full_a());
}

static void test_fan_pin_is_inverted(void)
{
    TEST_ASSERT_EQUAL_FLOAT(0.0f, hc_fan_pin_duty(0.0f));
    TEST_ASSERT_EQUAL_FLOAT(0.0f, hc_fan_pin_duty(NAN));
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.7f, hc_fan_pin_duty(0.3f));
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, HC_FAN_MIN_ON, hc_fan_pin_duty(1.0f));
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, HC_FAN_MIN_ON, hc_fan_pin_duty(2.0f));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_ads_code_sign_extends);
    RUN_TEST(test_ads_full_scale);
    RUN_TEST(test_coil_voltage_paths);
    RUN_TEST(test_shunt_75mv_is_50a);
    RUN_TEST(test_hall_zero_and_42mt);
    RUN_TEST(test_ntc_matches_the_board_table);
    RUN_TEST(test_vbat_divider);
    RUN_TEST(test_pt100_points);
    RUN_TEST(test_dac_code);
    RUN_TEST(test_fan_pin_is_inverted);
    return UNITY_END();
}
