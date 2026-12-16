// fw-src: components/fusor_core/src/fc_core.c components/fusor_core/src/fc_gauge.c
// fw-src: components/fusor_core/src/fc_proto.c
// fw-inc: components/fusor_core/include
/* The wire format and the gauge conversion. */
#include <math.h>
#include <string.h>
#include "fc_proto.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

static void test_good_commands(void)
{
    fc_cmd_t c;
    TEST_ASSERT_NULL(fc_parse_command("{\"cmd\":\"ping\"}", &c));
    TEST_ASSERT_EQUAL_INT(FC_CMD_PING, c.type);
    TEST_ASSERT_NULL(fc_parse_command(" { \"cmd\" : \"pump\" , \"on\" : false } \r", &c));
    TEST_ASSERT_EQUAL_INT(FC_CMD_PUMP, c.type);
    TEST_ASSERT_FALSE(c.on);
    TEST_ASSERT_NULL(fc_parse_command(
        "{\"kv\":32.5,\"cmd\":\"start\",\"ma\":1e1,\"mtorr\":8}", &c));
    TEST_ASSERT_EQUAL_INT(FC_CMD_START, c.type);
    TEST_ASSERT_EQUAL_FLOAT(32.5f, c.kv);
    TEST_ASSERT_EQUAL_FLOAT(10.0f, c.ma);
    TEST_ASSERT_TRUE(c.has_mtorr);
}

static void test_bad_commands_are_refused(void)
{
    static const char *const bad[] = {
        "", "ping", "{}", "{\"cmd\":\"fire\"}", "{\"cmd\":\"ping\"",
        "{\"cmd\":\"ping\"}x", "{\"cmd\":\"ping\",}", "{\"cmd\":ping}",
        "{\"cmd\":\"set\",\"kv\":nan}", "{\"cmd\":\"set\",\"kv\":inf}",
        "{\"cmd\":\"set\",\"kv\":0x20}", "{\"cmd\":\"set\",\"kv\":\"30\"}",
        "{\"cmd\":\"set\",\"kv\":30,\"kv\":40}", "{\"cmd\":\"set\",\"kv\":1e99}",
        "{\"cmd\":\"set\",\"volts\":30}", "{\"cmd\":\"pump\"}",
        "{\"cmd\":\"pump\",\"on\":1}", "{\"cmd\":\"stop\",\"kv\":30}",
        "{\"cmd\":\"set\",\"kv\":{\"a\":1}}", "{\"cmd\":\"st\\u006Fp\"}",
        "{\"cmd\":\"set\",\"kv\":-}", "{\"cmd\":\"set\",\"kv\":3.}",
    };
    fc_cmd_t c;
    for (size_t i = 0; i < sizeof(bad) / sizeof(bad[0]); i++)
        TEST_ASSERT_NOT_NULL_MESSAGE(fc_parse_command(bad[i], &c), bad[i]);
}

static void test_random_bytes_do_not_crash_the_parser(void)
{
    static const char alpha[] = "{}\":,cmdkvmaon truefals0123456789.-+e";
    char line[FC_LINE_MAX + 1];
    uint32_t x = 7;
    fc_cmd_t c;
    for (int run = 0; run < 20000; run++) {
        x = x * 1103515245u + 12345u;
        size_t n = x % FC_LINE_MAX;
        for (size_t i = 0; i < n; i++) {
            x = x * 1103515245u + 12345u;
            line[i] = alpha[(x >> 16) % (sizeof(alpha) - 1)];
        }
        line[n] = '\0';
        fc_parse_command(line, &c);
    }
    TEST_PASS();
}

static void test_line_buffer_drops_long_lines_whole(void)
{
    fc_linebuf_t lb = {0};
    for (int i = 0; i < FC_LINE_MAX + 50; i++)
        TEST_ASSERT_FALSE(fc_line_feed(&lb, 'a'));
    TEST_ASSERT_FALSE(fc_line_feed(&lb, '\n'));
    for (const char *p = "{\"cmd\":\"stop\"}\r"; *p; p++)
        TEST_ASSERT_FALSE(fc_line_feed(&lb, *p));
    TEST_ASSERT_TRUE(fc_line_feed(&lb, '\n'));
    TEST_ASSERT_EQUAL_STRING("{\"cmd\":\"stop\"}", lb.buf);
    TEST_ASSERT_FALSE(fc_line_feed(&lb, '\n'));
}

static void test_record_fits_and_marks_bad_gauges_null(void)
{
    fc_t c;
    fc_config_t cfg = fc_config_default();
    char buf[FC_RECORD_MAX];

    fc_init(&c, &cfg, false);
    size_t n = fc_record(&c, buf, sizeof(buf));
    TEST_ASSERT_TRUE(n > 0 && n == strlen(buf) && buf[n - 1] == '\n');
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"p1\":null,\"p2\":null"));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"state\":\"SAFE\""));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"k1\":0"));

    /* readings are null until the loop has been closed a while */
    c.in.kv = 12.0f;
    c.in.ma = 3.0f;
    c.rd_valid = false;
    fc_record(&c, buf, sizeof(buf));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"kv\":null"));
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"ma\":null"));
    c.rd_valid = true;
    fc_record(&c, buf, sizeof(buf));
    TEST_ASSERT_NULL(strstr(buf, "\"kv\":null"));

    /* worst-case widths still fit */
    c.now = UINT32_MAX;
    c.n_tot = c.gm_tot = c.arcs = UINT32_MAX;
    c.in.kv = -1e8f;
    c.in.ma = -1e8f;
    c.p1 = c.p2 = 7.6e5f;
    c.p1_st = c.p2_st = FC_GAUGE_OK;
    c.state = FC_HV_RAMP;
    c.target_kv = c.p_sp = c.out.set_kv = 50.0f;
    c.fault = FC_F_GAUGE_DISAGREE;
    for (int i = 0; i < FC_BUCKETS; i++)
        c.n_bkt[i] = c.gm_bkt[i] = 100000000u;
    TEST_ASSERT_TRUE(fc_record(&c, buf, sizeof(buf)) > 0);
    c.in.kv = 0.0f / 0.0f;
    TEST_ASSERT_TRUE(fc_record(&c, buf, sizeof(buf)) > 0);
    TEST_ASSERT_NOT_NULL(strstr(buf, "\"kv\":null"));
    TEST_ASSERT_EQUAL_size_t(0, fc_record(&c, buf, 20));
}

static void test_replies(void)
{
    char buf[96];
    fc_reply("arm", NULL, buf, sizeof(buf));
    TEST_ASSERT_EQUAL_STRING("{\"reply\":\"arm\",\"ok\":true}\n", buf);
    fc_reply("start", "not armed", buf, sizeof(buf));
    TEST_ASSERT_EQUAL_STRING("{\"reply\":\"start\",\"ok\":false,\"err\":\"not armed\"}\n", buf);
}

static void test_gauge_curves(void)
{
    fc_config_t cfg = fc_config_default();
    float p;

    TEST_ASSERT_EQUAL_INT(FC_GAUGE_OK, fc_gauge_read(&cfg.p2, 1.0f, &p));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 10.0f, p);
    /* the maker's mbar formula p = 10^((U - 6.143) / 1.286): 6.143 V = 1 mbar */
    TEST_ASSERT_EQUAL_INT(FC_GAUGE_OK, fc_gauge_read(&cfg.p1, 6.143f, &p));
    TEST_ASSERT_FLOAT_WITHIN(5.0f, 750.06f, p);
    TEST_ASSERT_EQUAL_INT(FC_GAUGE_OK, fc_gauge_read(&cfg.p1, 3.734f, &p));
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 10.0f, p);
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 5.02f, fc_gauge_volts(&cfg.p1, 100.0f));
    TEST_ASSERT_EQUAL_INT(FC_GAUGE_UNDER, fc_gauge_read(&cfg.p1, 0.5f, &p));

    TEST_ASSERT_EQUAL_INT(FC_GAUGE_OVER, fc_gauge_read(&cfg.p2, 10.5f, &p));
    TEST_ASSERT_EQUAL_INT(FC_GAUGE_UNDER, fc_gauge_read(&cfg.p2, -1.0f, &p));
    TEST_ASSERT_EQUAL_INT(FC_GAUGE_UNDER, fc_gauge_read(&cfg.p1, 0.0f, &p));
    TEST_ASSERT_EQUAL_INT(FC_GAUGE_UNDER, fc_gauge_read(&cfg.p1, NAN, &p));
    TEST_ASSERT_EQUAL_FLOAT(-1.0f, p);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_good_commands);
    RUN_TEST(test_bad_commands_are_refused);
    RUN_TEST(test_random_bytes_do_not_crash_the_parser);
    RUN_TEST(test_line_buffer_drops_long_lines_whole);
    RUN_TEST(test_record_fits_and_marks_bad_gauges_null);
    RUN_TEST(test_replies);
    RUN_TEST(test_gauge_curves);
    return UNITY_END();
}
