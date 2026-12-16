/* The controller wired to the plant model, stepped at 1 kHz. */
#ifndef RIG_H
#define RIG_H

#include <string.h>
#include "fc_core.h"
#include "fc_plant.h"
#include "fc_proto.h"
#include "unity.h"

typedef struct {
    fc_config_t cfg;
    fc_t c;
    fc_plant_t pl;
    fc_inputs_t in;
    fc_outputs_t out;
    uint32_t now;
    bool ping;          /* host heartbeat at 1 Hz */
} rig_t;

static inline void rig_init(rig_t *r)
{
    memset(r, 0, sizeof(*r));
    r->cfg = fc_config_default();
    fc_init(&r->c, &r->cfg, false);
    fc_plant_init(&r->pl, &r->cfg, 12345);
    r->now = 1000;
    r->ping = true;
}

static inline const char *rig_cmd_from(rig_t *r, const char *json, fc_src_t src)
{
    fc_cmd_t cmd;
    const char *e = fc_parse_command(json, &cmd);
    if (e)
        return e;
    e = fc_command(&r->c, &cmd, src, r->now);
    fc_outputs(&r->c, &r->out);
    return e;
}

static inline const char *rig_cmd(rig_t *r, const char *json)
{
    return rig_cmd_from(r, json, FC_SRC_USB);
}

static inline void rig_step(rig_t *r)
{
    r->now++;
    fc_plant_step(&r->pl, 0.001f, &r->out, &r->in);
    if (r->ping && r->now % 1000 == 0)
        rig_cmd(r, "{\"cmd\":\"ping\"}");
    fc_step(&r->c, r->now, &r->in, &r->out);
}

static inline void rig_run(rig_t *r, uint32_t ms)
{
    while (ms--)
        rig_step(r);
}

/* Run until the state is reached; false after timeout_ms. */
static inline bool rig_until(rig_t *r, fc_state_t s, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->c.state == s)
            return true;
    }
    return false;
}

static inline void rig_ready(rig_t *r)
{
    TEST_ASSERT_NULL(rig_cmd(r, "{\"cmd\":\"pump\",\"on\":true}"));
    TEST_ASSERT_TRUE_MESSAGE(rig_until(r, FC_READY, 120000), "never READY");
}

/* The loop-open test the operator does once after power-up. */
static inline void rig_open_loop_once(rig_t *r)
{
    r->pl.interlock_open = true;
    rig_run(r, 300);
    r->pl.interlock_open = false;
    rig_run(r, 800);
}

/* Arming raises K1_PERMIT, runs the K1 self-test (drop, 20 to 200 ms window,
 * raise again) by itself and settles the readings: about 1.3 s. */
static inline void rig_arm_and_settle(rig_t *r)
{
    TEST_ASSERT_NULL(rig_cmd(r, "{\"cmd\":\"arm\"}"));
    rig_run(r, 1800);
    TEST_ASSERT_TRUE_MESSAGE(r->c.en_open_ok, "self-test did not pass");
    TEST_ASSERT_TRUE_MESSAGE(r->c.rd_valid, "readings not valid");
}

/* A reset in a fault: the first raises K1 to read HV, the second checks it. */
static inline const char *rig_reset(rig_t *r)
{
    const char *e = rig_cmd(r, "{\"cmd\":\"reset\"}");
    if (!e)
        return NULL;
    if (!r->c.probe)
        return e;
    rig_run(r, 1000);
    return rig_cmd(r, "{\"cmd\":\"reset\"}");
}

static inline void rig_start(rig_t *r, const char *start)
{
    rig_ready(r);
    rig_arm_and_settle(r);
    TEST_ASSERT_NULL(rig_cmd(r, start));
}

/* At 30 kV, 10 mA, 10 mTorr. */
static inline void rig_running(rig_t *r)
{
    rig_start(r, "{\"cmd\":\"start\",\"kv\":30}");
    TEST_ASSERT_TRUE_MESSAGE(rig_until(r, FC_RUN, 90000), "never RUN");
    rig_run(r, 2000);
    TEST_ASSERT_EQUAL_STRING("RUN", fc_state_name(r->c.state));
}

static inline void rig_expect_fault(rig_t *r, fc_fault_t f, uint32_t within_ms)
{
    rig_until(r, FC_FAULT, within_ms);
    TEST_ASSERT_EQUAL_STRING(fc_fault_name(f), fc_fault_name(r->c.fault));
    TEST_ASSERT_EQUAL_STRING("FAULT", fc_state_name(r->c.state));
    TEST_ASSERT_FALSE(r->out.hv_enable);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r->out.set_kv);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r->out.valve);
}

#endif
