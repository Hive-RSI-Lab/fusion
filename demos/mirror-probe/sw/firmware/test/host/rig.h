/* The controller wired to the plant model, stepped at 1 kHz. */
#ifndef RIG_H
#define RIG_H

#include <string.h>
#include "pc_core.h"
#include "pc_proto.h"
#include "pp_plant.h"
#include "unity.h"

typedef struct {
    pc_config_t cfg;
    pc_t c;
    pp_t pl;
    pc_inputs_t in;
    pc_outputs_t out;
    uint32_t now;
    bool ping;              /* host heartbeat at 1 Hz */
    pc_event_t ev[16];      /* the first 16 events, in order */
    int n_ev;
    pc_event_t last;
    int n_sweeps;           /* finished sweeps seen */
    bool drv_while_unsafe;  /* DRV_EN or NEG_EN seen high in SAFE or TRIP */
    void (*hook)(pc_inputs_t *in, uint32_t now); /* edit the inputs the core will see */
} rig_t;

static inline void rig_init_at(rig_t *r, uint32_t now, bool abnormal)
{
    memset(r, 0, sizeof(*r));
    r->cfg = pc_config_default();
    r->now = now;
    pc_init(&r->c, &r->cfg, abnormal, r->now);
    pp_init(&r->pl, 4242);
    pp_set_uniform(&r->pl, 1e16f, 3.0f, 5.0f);
    pp_set_pos(&r->pl, 140.0f);
    r->pl.noise_hi_a = r->pl.noise_lo_a = r->pl.noise_v = 0.0f;
    r->ping = true;
    pp_step(&r->pl, &r->out, &r->in);
    pc_step(&r->c, r->now, &r->in, &r->out);
}

static inline void rig_init(rig_t *r) { rig_init_at(r, 1000, false); }

static inline const char *rig_cmd(rig_t *r, const char *json)
{
    pc_cmd_t cmd;
    const char *e = pc_parse_command(json, &cmd);
    if (e)
        return e;
    return pc_command(&r->c, &cmd, r->now);
}

static inline void rig_step(rig_t *r)
{
    r->now++;
    pp_step(&r->pl, &r->out, &r->in);
    if (r->hook)
        r->hook(&r->in, r->now);
    if (r->ping && r->now % 1000 == 0)
        rig_cmd(r, "{\"cmd\":\"ping\"}");
    uint32_t seq = r->c.res.seq;
    pc_step(&r->c, r->now, &r->in, &r->out);
    if (r->c.res.seq != seq)
        r->n_sweeps++;
    if ((r->c.state == PC_SAFE || r->c.state == PC_TRIP) && (r->out.drv_en || r->out.neg_en)
        && !r->c.pending_ready)
        r->drv_while_unsafe = true;
    pc_event_t e;
    while (pc_event_pop(&r->c, &e)) {
        if (r->n_ev < 16)
            r->ev[r->n_ev] = e;
        r->n_ev++;
        r->last = e;
    }
}

static inline void rig_run(rig_t *r, uint32_t ms)
{
    while (ms--)
        rig_step(r);
}

static inline bool rig_until(rig_t *r, pc_state_t s, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->c.state == s)
            return true;
    }
    return false;
}

static inline bool rig_until_events(rig_t *r, int n, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->n_ev >= n)
            return true;
    }
    return false;
}

static inline void rig_ready(rig_t *r)
{
    rig_run(r, 20);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(r, "{\"cmd\":\"ready\"}"));
    TEST_ASSERT_TRUE_MESSAGE(rig_until(r, PC_READY, 1000), "never READY");
}

/* READY, self-test passed (probe open). The plasma comes back afterwards. */
static inline void rig_tested(rig_t *r)
{
    rig_ready(r);
    r->pl.open = 1;
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(r, "{\"cmd\":\"selftest\"}"));
    int n = r->n_ev;
    TEST_ASSERT_TRUE_MESSAGE(rig_until_events(r, n + 1, 3000), "no self-test event");
    TEST_ASSERT_EQUAL(PC_EV_SELFTEST, r->last.type);
    TEST_ASSERT_TRUE(r->last.pass);
    r->pl.open = 0;
    TEST_ASSERT_TRUE(rig_until(r, PC_READY, 500));
    TEST_ASSERT_TRUE(r->c.selftest_ok);
}

/* Start a sweep and run until its first step is under way. */
static inline void rig_sweeping(rig_t *r)
{
    rig_tested(r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(r, "{\"cmd\":\"sweep\"}"));
    rig_run(r, 100);
    TEST_ASSERT_EQUAL(PC_SWEEP, r->c.state);
}

static inline void rig_expect_trip(rig_t *r, pc_fault_t f, uint32_t within_ms)
{
    rig_until(r, PC_TRIP, within_ms);
    TEST_ASSERT_EQUAL_STRING("TRIP", pc_state_name(r->c.state));
    TEST_ASSERT_EQUAL_STRING(pc_fault_name(f), pc_fault_name(r->c.fault));
    TEST_ASSERT_FALSE(r->out.drv_en);
    TEST_ASSERT_FALSE(r->out.neg_en);
    TEST_ASSERT_FALSE(r->drv_while_unsafe);
}

#endif
