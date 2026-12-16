// fw-src: components/probe_core/src/pc_core.c components/probe_core/src/pc_proto.c
// fw-src: components/probe_plant/src/pp_plant.c
// fw-inc: components/probe_core/include components/probe_plant/include
/* The newline JSON protocol: parsing, formatting, chunked sweep records. */
#include <stdlib.h>
#include "rig.h"

static rig_t r;
void setUp(void) { rig_init(&r); }
void tearDown(void) {}

static void test_parse_ok(void)
{
    pc_cmd_t c;
    TEST_ASSERT_NULL(pc_parse_command("{\"cmd\":\"ping\"}", &c));
    TEST_ASSERT_EQUAL(PC_CMD_PING, c.type);
    TEST_ASSERT_NULL(pc_parse_command("{\"cmd\":\"set\",\"vstart\":-40.5,\"steps\":100}", &c));
    TEST_ASSERT_EQUAL(PC_CMD_SET, c.type);
    TEST_ASSERT_TRUE(c.has & PC_K_VSTART);
    TEST_ASSERT_TRUE(c.has & PC_K_STEPS);
    TEST_ASSERT_FALSE(c.has & PC_K_Z);
    TEST_ASSERT_EQUAL_FLOAT(-40.5f, c.vstart);
    TEST_ASSERT_EQUAL_FLOAT(100.0f, c.steps);
}

static void test_parse_rejects(void)
{
    pc_cmd_t c;
    TEST_ASSERT_NOT_NULL(pc_parse_command("", &c));
    TEST_ASSERT_NOT_NULL(pc_parse_command("{}", &c));
    TEST_ASSERT_NOT_NULL(pc_parse_command("{\"cmd\":\"nope\"}", &c));
    TEST_ASSERT_NOT_NULL(pc_parse_command("{\"cmd\":\"ping\",\"vstart\":1}", &c));
    TEST_ASSERT_NOT_NULL(pc_parse_command("{\"cmd\":\"set\",\"steps\":1,\"steps\":2}", &c));
    TEST_ASSERT_NOT_NULL(pc_parse_command("{\"cmd\":\"set\",\"bogus\":1}", &c));
    TEST_ASSERT_NOT_NULL(pc_parse_command("not json", &c));
    TEST_ASSERT_NOT_NULL(pc_parse_command("{\"cmd\":\"set\",\"steps\":", &c));
}

static void test_names(void)
{
    TEST_ASSERT_EQUAL_STRING("sweep", pc_cmd_name(PC_CMD_SWEEP));
    TEST_ASSERT_EQUAL_STRING("SAFE", pc_state_name(PC_SAFE));
    TEST_ASSERT_EQUAL_STRING("host_lost", pc_fault_name(PC_F_HOST_LOST));
}

static void test_status_line(void)
{
    char b[400];
    size_t n = pc_status_line(&r.c, b, sizeof b);
    TEST_ASSERT_TRUE(n > 0 && n < sizeof b);
    TEST_ASSERT_EQUAL_CHAR('\n', b[n - 1]);
    TEST_ASSERT_NOT_NULL(strstr(b, "\"rec\":\"status\""));
    TEST_ASSERT_NOT_NULL(strstr(b, "\"state\":\"SAFE\""));
}

static void test_reply(void)
{
    char b[200];
    pc_reply("ready", NULL, b, sizeof b);
    TEST_ASSERT_NOT_NULL(strstr(b, "\"ok\":true"));
    pc_reply("ready", "lid open", b, sizeof b);
    TEST_ASSERT_NOT_NULL(strstr(b, "\"ok\":false"));
    TEST_ASSERT_NOT_NULL(strstr(b, "lid open"));
}

static void test_line_feed(void)
{
    pc_linebuf_t lb;
    memset(&lb, 0, sizeof lb);
    const char *s = "{\"cmd\":\"ping\"}\n";
    bool got = false;
    for (const char *p = s; *p; p++)
        got = pc_line_feed(&lb, *p);
    TEST_ASSERT_TRUE(got);
}

static void test_sweep_record_chunks(void)
{
    rig_tested(&r);
    TEST_ASSERT_NULL(rig_cmd(&r, "{\"cmd\":\"sweep\"}"));
    int n = r.n_sweeps;
    for (int i = 0; i < 5000 && r.n_sweeps == n; i++)
        rig_step(&r);
    TEST_ASSERT_EQUAL(n + 1, r.n_sweeps);

    static char all[200000];
    size_t len = 0;
    pc_sweepfmt_t f;
    pc_sweepfmt_begin(&f, &r.c.res);
    char buf[PC_RECORD_MAX];
    size_t m;
    while ((m = pc_sweepfmt_next(&f, buf, sizeof buf)) > 0) {
        TEST_ASSERT_TRUE(len + m < sizeof all);
        memcpy(all + len, buf, m);
        len += m;
    }
    all[len] = 0;
    TEST_ASSERT_EQUAL_CHAR('\n', all[len - 1]);
    TEST_ASSERT_NOT_NULL(strstr(all, "\"rec\":\"sweep\""));
    TEST_ASSERT_NOT_NULL(strstr(all, "\"i_ua\":["));
    TEST_ASSERT_NOT_NULL(strstr(all, "\"rng\":\""));
    /* the current array holds one number per point */
    char *p = strstr(all, "\"i_ua\":[") + 8;
    int count = 1;
    for (; *p && *p != ']'; p++)
        if (*p == ',')
            count++;
    TEST_ASSERT_EQUAL(281, count);
}

static void test_event_lines(void)
{
    pc_event_t e = { .type = PC_EV_TRIP, .t = 5, .fault = PC_F_RAIL };
    char b[300];
    pc_event_line(&e, b, sizeof b);
    TEST_ASSERT_NOT_NULL(strstr(b, "\"event\":\"trip\""));
    TEST_ASSERT_NOT_NULL(strstr(b, "rail"));
    e = (pc_event_t){ .type = PC_EV_SELFTEST, .pass = true };
    pc_event_line(&e, b, sizeof b);
    TEST_ASSERT_NOT_NULL(strstr(b, "\"event\":\"selftest\""));
    TEST_ASSERT_NOT_NULL(strstr(b, "\"pass\":"));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_parse_ok);
    RUN_TEST(test_parse_rejects);
    RUN_TEST(test_names);
    RUN_TEST(test_status_line);
    RUN_TEST(test_reply);
    RUN_TEST(test_line_feed);
    RUN_TEST(test_sweep_record_chunks);
    RUN_TEST(test_event_lines);
    return UNITY_END();
}
