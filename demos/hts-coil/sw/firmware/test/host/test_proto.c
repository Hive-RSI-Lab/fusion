// fw-src: components/hts_core/src/hc_core.c components/hts_core/src/hc_proto.c
// fw-inc: components/hts_core/include
/* The host protocol: strict parsing, the line splitter, and every line the
 * controller sends staying valid and inside its buffer. */
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hc_core.h"
#include "hc_proto.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

static void test_good_commands_parse(void)
{
    static const struct { const char *line; hc_cmd_type_t t; unsigned has; } ok[] = {
        { "{\"cmd\":\"ping\"}", HC_CMD_PING, 0 },
        { " { \"cmd\" : \"arm\" } ", HC_CMD_ARM, 0 },
        { "{\"cmd\":\"disarm\"}", HC_CMD_DISARM, 0 },
        { "{\"cmd\":\"set\",\"a\":12.5}", HC_CMD_SET, HC_K_A },
        { "{\"a\":40,\"cmd\":\"ramp\",\"aps\":2e1}", HC_CMD_RAMP, HC_K_A | HC_K_APS },
        { "{\"cmd\":\"stop\"}", HC_CMD_STOP, 0 },
        { "{\"cmd\":\"staircase\",\"step\":2,\"a\":80,\"ms\":1000}", HC_CMD_STAIRCASE,
          HC_K_STEP | HC_K_A | HC_K_MS },
        { "{\"cmd\":\"step\",\"a\":20}", HC_CMD_STEP, HC_K_A },
        { "{\"cmd\":\"heater\",\"ms\":500}", HC_CMD_HEATER, HC_K_MS },
        { "{\"cmd\":\"trip\"}", HC_CMD_TRIP, 0 },
        { "{\"cmd\":\"reset\"}", HC_CMD_RESET, 0 },
        { "{\"cmd\":\"cal\"}", HC_CMD_CAL, 0 },
        { "{\"cmd\":\"cal\",\"k\":1.91,\"l_uh\":124.2,\"tau_ms\":157}", HC_CMD_CAL,
          HC_K_K | HC_K_LUH | HC_K_TAUMS },
        { "{\"cmd\":\"status\"}\r", HC_CMD_STATUS, 0 },
    };
    for (unsigned i = 0; i < sizeof(ok) / sizeof(ok[0]); i++) {
        hc_cmd_t c;
        TEST_ASSERT_NULL_MESSAGE(hc_parse_command(ok[i].line, &c), ok[i].line);
        TEST_ASSERT_EQUAL_INT_MESSAGE(ok[i].t, c.type, ok[i].line);
        TEST_ASSERT_EQUAL_UINT_MESSAGE(ok[i].has, c.has, ok[i].line);
    }
    hc_cmd_t c;
    hc_parse_command("{\"cmd\":\"ramp\",\"a\":-0.5e-1,\"aps\":3.25}", &c);
    TEST_ASSERT_EQUAL_FLOAT(-0.05f, c.a);
    TEST_ASSERT_EQUAL_FLOAT(3.25f, c.aps);
}

static void test_bad_commands_are_refused(void)
{
    static const char *const bad[] = {
        "", "{", "}", "[]", "null", "{}", "{\"cmd\":\"ping\"", "{\"cmd\":\"ping\"}x",
        "{\"cmd\":\"ping\",}", "{\"cmd\":ping}", "{cmd:\"ping\"}", "{'cmd':'ping'}",
        "{\"cmd\":\"PING\"}", "{\"cmd\":\"fire\"}", "{\"cmd\":\"set\"}",
        "{\"cmd\":\"set\",\"a\":1,\"a\":2}", "{\"cmd\":\"ping\",\"cmd\":\"ping\"}",
        "{\"cmd\":\"set\",\"a\":\"10\"}", "{\"cmd\":\"set\",\"a\":nan}",
        "{\"cmd\":\"set\",\"a\":inf}", "{\"cmd\":\"set\",\"a\":0x10}",
        "{\"cmd\":\"set\",\"a\":1e40}", "{\"cmd\":\"set\",\"a\":.5}",
        "{\"cmd\":\"set\",\"a\":5.}", "{\"cmd\":\"set\",\"a\":1e}",
        "{\"cmd\":\"set\",\"a\":+5}", "{\"cmd\":\"set\",\"a\":-}",
        "{\"cmd\":\"set\",\"a\":10,\"aps\":5}", "{\"cmd\":\"heater\",\"a\":1}",
        "{\"cmd\":\"ping\",\"a\":1}", "{\"cmd\":\"set\",\"amps\":10}",
        "{\"cmd\":\"set\",\"a\":{\"x\":1}}", "{\"cmd\":\"set\",\"a\":[1]}",
        "{\"cmd\":\"se\\\"t\",\"a\":1}", "{\"cmd\":\"averyveryverylongname\"}",
        "{\"cmd\":\"set\",\"a\":1000000000000000000000000}",
        "{\"cmd\":\"cal\",\"k\":true}",
    };
    for (unsigned i = 0; i < sizeof(bad) / sizeof(bad[0]); i++) {
        hc_cmd_t c;
        TEST_ASSERT_NOT_NULL_MESSAGE(hc_parse_command(bad[i], &c), bad[i]);
    }
}

/* Out-of-range values parse but the controller refuses them. */
static void test_controller_refuses_out_of_range_values(void)
{
    hc_t c;
    hc_config_t k = hc_config_default();
    hc_cmd_t m;
    hc_init(&c, &k, false, 0);
    c.state = HC_ARMED;
    static const char *const bad[] = {
        "{\"cmd\":\"set\",\"a\":-1}", "{\"cmd\":\"set\",\"a\":90.01}",
        "{\"cmd\":\"ramp\",\"a\":10,\"aps\":0}", "{\"cmd\":\"ramp\",\"a\":10,\"aps\":21}",
        "{\"cmd\":\"staircase\",\"step\":0,\"a\":50}",
        "{\"cmd\":\"staircase\",\"step\":21,\"a\":50}",
        "{\"cmd\":\"staircase\",\"step\":2,\"a\":91}",
        "{\"cmd\":\"staircase\",\"step\":2,\"a\":50,\"ms\":100}",
        "{\"cmd\":\"step\",\"a\":25}", "{\"cmd\":\"step\",\"a\":0}",
        "{\"cmd\":\"step\",\"a\":10,\"ms\":-1}", "{\"cmd\":\"step\",\"a\":10,\"ms\":9000}",
        "{\"cmd\":\"heater\",\"ms\":500}",
        "{\"cmd\":\"cal\",\"k\":0.5}", "{\"cmd\":\"cal\",\"l_uh\":10}",
        "{\"cmd\":\"cal\",\"tau_ms\":-1}", "{\"cmd\":\"cal\",\"tau_ms\":5000}",
    };
    for (unsigned i = 0; i < sizeof(bad) / sizeof(bad[0]); i++) {
        TEST_ASSERT_NULL_MESSAGE(hc_parse_command(bad[i], &m), bad[i]);
        TEST_ASSERT_NOT_NULL_MESSAGE(hc_command(&c, &m, 1), bad[i]);
        TEST_ASSERT_EQUAL_FLOAT_MESSAGE(0.0f, c.target, bad[i]);
        TEST_ASSERT_EQUAL_INT_MESSAGE(HC_T_NONE, c.test, bad[i]);
    }
    TEST_ASSERT_EQUAL_FLOAT(124.2e-6f, c.cfg.l_h);
    TEST_ASSERT_EQUAL_FLOAT(1.894f, c.cfg.k_bridge);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, c.cfg.tau_s);
}

static uint32_t seed = 99;
static uint32_t rnd(void)
{
    seed = seed * 1664525u + 1013904223u;
    return seed >> 8;
}

/* Random bytes and mutated good lines never crash the parser, and anything
 * it accepts is a known command with only its own keys and finite values. */
static void test_fuzz_parser(void)
{
    static const char *const seeds[] = {
        "{\"cmd\":\"staircase\",\"step\":2,\"a\":80,\"ms\":1000}",
        "{\"cmd\":\"cal\",\"k\":1.91,\"l_uh\":124.2,\"tau_ms\":157}",
        "{\"cmd\":\"ramp\",\"a\":40,\"aps\":20}",
    };
    static const char alphabet[] = "{}\":,. -+eE0123456789acdehilmnprstuk_\\\t\x01\xff";
    char line[HC_LINE_MAX + 1];
    int accepted = 0;

    for (int n = 0; n < 200000; n++) {
        size_t len;
        if (n % 2) {
            len = rnd() % HC_LINE_MAX;
            for (size_t i = 0; i < len; i++)
                line[i] = alphabet[rnd() % (sizeof(alphabet) - 1)];
        } else {
            const char *s = seeds[rnd() % 3];
            len = strlen(s);
            memcpy(line, s, len);
            for (int m = 1 + rnd() % 3; m > 0; m--)
                line[rnd() % len] = alphabet[rnd() % (sizeof(alphabet) - 1)];
        }
        line[len] = '\0';
        hc_cmd_t c;
        if (hc_parse_command(line, &c) == NULL) {
            accepted++;
            TEST_ASSERT_TRUE((unsigned)c.type < HC_CMD_COUNT);
            TEST_ASSERT_TRUE(isfinite(c.a) && isfinite(c.aps) && isfinite(c.step)
                             && isfinite(c.ms) && isfinite(c.k) && isfinite(c.l_uh)
                             && isfinite(c.tau_ms));
        }
    }
    TEST_ASSERT_GREATER_THAN(100, accepted);   /* the mutations reach the accept path */
}

static void test_line_splitter(void)
{
    hc_linebuf_t lb = { 0 };
    const char *in = "{\"cmd\":\"ping\"}\r\n\n{\"cmd\":\"arm\"}\n";
    int lines = 0;
    for (const char *p = in; *p; p++)
        if (hc_line_feed(&lb, *p)) {
            lines++;
            TEST_ASSERT_EQUAL_STRING(lines == 1 ? "{\"cmd\":\"ping\"}" : "{\"cmd\":\"arm\"}",
                                     lb.buf);
        }
    TEST_ASSERT_EQUAL_INT(2, lines);

    /* An over-long line is dropped whole, and the next line is fine. */
    for (int i = 0; i < HC_LINE_MAX + 50; i++)
        TEST_ASSERT_FALSE(hc_line_feed(&lb, 'x'));
    TEST_ASSERT_FALSE(hc_line_feed(&lb, '\n'));
    for (const char *p = "{\"cmd\":\"stop\"}"; *p; p++)
        hc_line_feed(&lb, *p);
    TEST_ASSERT_TRUE(hc_line_feed(&lb, '\n'));
    TEST_ASSERT_EQUAL_STRING("{\"cmd\":\"stop\"}", lb.buf);

    /* A line exactly HC_LINE_MAX long is kept; one more byte drops it. */
    for (int i = 0; i < HC_LINE_MAX; i++)
        hc_line_feed(&lb, 'y');
    TEST_ASSERT_TRUE(hc_line_feed(&lb, '\n'));
    TEST_ASSERT_EQUAL_size_t(HC_LINE_MAX, strlen(lb.buf));
    for (int i = 0; i < HC_LINE_MAX + 1; i++)
        hc_line_feed(&lb, 'y');
    TEST_ASSERT_FALSE(hc_line_feed(&lb, '\n'));

    /* A NUL inside a line drops it too. */
    hc_line_feed(&lb, 'a');
    hc_line_feed(&lb, '\0');
    hc_line_feed(&lb, 'b');
    TEST_ASSERT_FALSE(hc_line_feed(&lb, '\n'));
}

/* The longest any outgoing line can be: every field at its widest. */
static void test_records_fit_in_the_worst_case(void)
{
    hc_t c;
    hc_config_t k = hc_config_default();
    char buf[HC_RECORD_MAX];
    hc_init(&c, &k, false, 0xFFFFFFFFu);
    c.state = HC_TRIP;
    c.fault = HC_F_QUENCH_BRIDGE;
    c.test = HC_T_HEATER;
    c.test_end = "cal_failed";
    float big = -9.99e8f;
    c.i_lp = c.i_meas = c.out.i_set = c.target = c.didt = big;
    c.vf_lp = c.vh_lp = c.vb = c.vc = -999.0f;  /* 1e6 scale: -9.99e8 uV */
    c.in = (hc_inputs_t){ .i1 = big, .i2 = big, .v_full = -999.0f, .v_half = -999.0f,
                          .v_fast = -999.0f, .hall_t = -9.99e5f, .t_coil_k = big,
                          .t_hs_c = big, .vbat = big, .vref = big, .tripped = true,
                          .sw_on = true, .loop_ok = true };
    c.out.fan = big;
    c.cfg.l_h = big;
    c.cfg.k_bridge = big;
    c.cfg.tau_s = big;
    c.pt = (hc_point_t){ .n = -2147483647, .i = big, .v = -999.0f, .vb = -999.0f };

    size_t n = hc_record(&c, buf, sizeof(buf));
    TEST_ASSERT_GREATER_THAN_size_t(0, n);
    TEST_ASSERT_EQUAL_CHAR('\n', buf[n - 1]);
    n = hc_burst(&c, buf, sizeof(buf));
    TEST_ASSERT_GREATER_THAN_size_t(0, n);
    n = hc_point(&c, buf, sizeof(buf));
    TEST_ASSERT_GREATER_THAN_size_t(0, n);
    n = hc_reply("staircase", "hold out of range 200..60000 ms", buf, sizeof(buf));
    TEST_ASSERT_GREATER_THAN_size_t(0, n);

    /* NaN and inf print as null, never as a bare word. */
    c.in.t_coil_k = NAN;
    c.vb = INFINITY;
    c.pt.n = 3;
    hc_record(&c, buf, sizeof(buf));
    TEST_ASSERT_NULL(strstr(buf, "nan"));
    TEST_ASSERT_NULL(strstr(buf, "inf"));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"t_coil\":null"));
    hc_point(&c, buf, sizeof(buf));
    TEST_ASSERT_NULL(strstr(buf, "nan"));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"t_coil\":null"));

    /* Too small a buffer reports 0, not a cut line. */
    TEST_ASSERT_EQUAL_size_t(0, hc_record(&c, buf, 50));
    TEST_ASSERT_EQUAL_size_t(0, hc_reply("ping", NULL, buf, 5));
}

static void test_reply_shapes(void)
{
    char buf[128];
    hc_reply("ping", NULL, buf, sizeof(buf));
    TEST_ASSERT_EQUAL_STRING("{\"reply\":\"ping\",\"ok\":true}\n", buf);
    hc_reply("set", "not armed", buf, sizeof(buf));
    TEST_ASSERT_EQUAL_STRING("{\"reply\":\"set\",\"ok\":false,\"err\":\"not armed\"}\n", buf);
    for (int t = 0; t < HC_CMD_COUNT; t++)
        TEST_ASSERT_NOT_EQUAL(0, strcmp("?", hc_cmd_name((hc_cmd_type_t)t)));
    TEST_ASSERT_EQUAL_STRING("?", hc_cmd_name(HC_CMD_COUNT));
    for (int f = 0; f < HC_F_COUNT; f++)
        TEST_ASSERT_NOT_EQUAL(0, strcmp("?", hc_fault_name((hc_fault_t)f)));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_good_commands_parse);
    RUN_TEST(test_bad_commands_are_refused);
    RUN_TEST(test_controller_refuses_out_of_range_values);
    RUN_TEST(test_fuzz_parser);
    RUN_TEST(test_line_splitter);
    RUN_TEST(test_records_fit_in_the_worst_case);
    RUN_TEST(test_reply_shapes);
    return UNITY_END();
}
