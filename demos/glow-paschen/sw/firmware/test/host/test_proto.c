// fw-src: components/glow_core/src/gc_core.c components/glow_core/src/gc_proto.c
// fw-src: components/glow_plant/src/gp_plant.c
// fw-inc: components/glow_core/include components/glow_plant/include
/* Protocol parsing and line formats, and the watchdog kick. */
#include <math.h>
#include <string.h>
#include "rig.h"
#include "gc_proto.h"

static rig_t r;

void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void test_parse_accepts_known_commands(void)
{
    gc_cmd_t c;
    TEST_ASSERT_EQUAL_STRING(NULL, gc_parse_command("{\"cmd\":\"shot\",\"vstart\":100,\"rate\":25,\"vmax\":600}", &c));
    TEST_ASSERT_EQUAL_STRING("shot", gc_cmd_name(c.type));
    TEST_ASSERT_EQUAL_STRING(NULL, gc_parse_command("{\"cmd\":\"set\",\"polarity\":-1}", &c));
    TEST_ASSERT_EQUAL_STRING(NULL, gc_parse_command("{\"cmd\":\"ping\"}", &c));
}

static void test_parse_refuses_junk(void)
{
    gc_cmd_t c;
    TEST_ASSERT_NOT_NULL(gc_parse_command("", &c));
    TEST_ASSERT_NOT_NULL(gc_parse_command("not json", &c));
    TEST_ASSERT_NOT_NULL(gc_parse_command("{\"cmd\":\"nope\"}", &c));
    TEST_ASSERT_NOT_NULL(gc_parse_command("{\"cmd\":\"arm\",\"bogus\":1}", &c));
    TEST_ASSERT_NOT_NULL(gc_parse_command("{\"cmd\":\"shot\",\"rate\":1,\"rate\":2}", &c));
    TEST_ASSERT_NOT_NULL(gc_parse_command("{\"cmd\":\"arm\"", &c));
}

static void test_line_buffer_drops_overlong_lines(void)
{
    gc_linebuf_t lb;
    memset(&lb, 0, sizeof lb);
    bool got = false;
    for (int i = 0; i < GC_LINE_MAX + 50; i++)
        got |= gc_line_feed(&lb, 'x');
    TEST_ASSERT_FALSE(got);
    TEST_ASSERT_FALSE(gc_line_feed(&lb, '\n'));
    TEST_ASSERT_EQUAL_UINT32(1, lb.dropped);
    const char *ok = "{\"cmd\":\"ping\"}";
    for (const char *p = ok; *p; p++)
        TEST_ASSERT_FALSE(gc_line_feed(&lb, *p));
    TEST_ASSERT_TRUE(gc_line_feed(&lb, '\n'));
    TEST_ASSERT_EQUAL_STRING(ok, lb.buf);
}

static void test_record_has_the_fields(void)
{
    char b[GC_RECORD_MAX];
    rig_run(&r, 300);
    size_t n = gc_record(&r.c, b, sizeof b);
    TEST_ASSERT_TRUE(n > 100 && b[n - 1] == '\n');
    static const char *k[] = { "\"t\"", "\"state\"", "\"fault\"", "\"sp\"", "\"out\"", "\"anode\"",
        "\"i_ma\"", "\"p_pa\"", "\"pir_v\"", "\"p2_pa\"", "\"photo_v\"", "\"vin\"", "\"vps\"",
        "\"loop\"", "\"wdog\"", "\"shots\"", "\"gas\"", "\"dump\"", "\"sdn\"", "\"pulses\"", "\"drops\"" };
    for (size_t i = 0; i < sizeof k / sizeof k[0]; i++)
        TEST_ASSERT_NOT_NULL_MESSAGE(strstr(b, k[i]), k[i]);
}

static void test_reply_line(void)
{
    char b[GC_RECORD_MAX];
    gc_reply("arm", NULL, b, sizeof b);
    TEST_ASSERT_NOT_NULL(strstr(b, "\"ok\":true"));
    gc_reply("arm", "loop open", b, sizeof b);
    TEST_ASSERT_NOT_NULL(strstr(b, "\"ok\":false"));
    TEST_ASSERT_NOT_NULL(strstr(b, "loop open"));
}

static void test_config_line_shows_polarity(void)
{
    char b[GC_RECORD_MAX];
    rig_cmd(&r, "{\"cmd\":\"set\",\"polarity\":-1}");
    gc_config_line(&r.c, b, sizeof b);
    TEST_ASSERT_NOT_NULL(strstr(b, "polarity"));
}

static void test_watchdog_is_kicked_while_running(void)
{
    rig_run(&r, 1000);
    TEST_ASSERT_TRUE(r.kicks > 20);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_parse_accepts_known_commands);
    RUN_TEST(test_parse_refuses_junk);
    RUN_TEST(test_line_buffer_drops_overlong_lines);
    RUN_TEST(test_record_has_the_fields);
    RUN_TEST(test_reply_line);
    RUN_TEST(test_config_line_shows_polarity);
    RUN_TEST(test_watchdog_is_kicked_while_running);
    return UNITY_END();
}
