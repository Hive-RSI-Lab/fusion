/* The controller wired to the plant model, stepped at 1 kHz. */
#ifndef RIG_H
#define RIG_H

#include <string.h>
#include "hc_core.h"
#include "hc_proto.h"
#include "hp_plant.h"
#include "unity.h"

typedef struct {
    hc_config_t cfg;
    hc_t c;
    hp_plant_t pl;
    hc_inputs_t in;
    hc_outputs_t out;
    uint32_t now;
    bool ping;          /* host heartbeat at 1 Hz */
    int points;         /* staircase or cal results seen */
    hc_point_t last_pt;
    hc_point_t pts[64]; /* the first 64 points, in order */
    int burst_lines;
} rig_t;

static inline void rig_init_at(rig_t *r, uint32_t now)
{
    memset(r, 0, sizeof(*r));
    r->cfg = hc_config_default();
    r->now = now;
    hc_init(&r->c, &r->cfg, false, r->now);
    hp_plant_init(&r->pl, 12345);
    r->ping = true;
    /* one tick so the inputs are real before any command */
    hp_plant_step(&r->pl, &r->out, &r->in);
    hc_step(&r->c, r->now, &r->in, &r->out);
}

static inline void rig_init(rig_t *r) { rig_init_at(r, 1000); }

static inline const char *rig_cmd(rig_t *r, const char *json)
{
    hc_cmd_t cmd;
    const char *e = hc_parse_command(json, &cmd);
    if (e)
        return e;
    return hc_command(&r->c, &cmd, r->now);
}

static inline void rig_step(rig_t *r)
{
    r->now++;
    hp_plant_step(&r->pl, &r->out, &r->in);
    if (r->ping && r->now % 1000 == 0)
        rig_cmd(r, "{\"cmd\":\"ping\"}");
    hc_step(&r->c, r->now, &r->in, &r->out);
    if (r->c.pt_new) {
        r->c.pt_new = false;
        r->last_pt = r->c.pt;
        if (r->points < 64)
            r->pts[r->points] = r->c.pt;
        r->points++;
    }
    if (hc_bursting(&r->c))
        r->burst_lines++;
}

static inline void rig_run(rig_t *r, uint32_t ms)
{
    while (ms--)
        rig_step(r);
}

/* Run until the state is reached; false after timeout_ms. */
static inline bool rig_until(rig_t *r, hc_state_t s, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->c.state == s)
            return true;
    }
    return false;
}

/* Run until no test is running; false after timeout_ms. */
static inline bool rig_until_idle(rig_t *r, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->c.test == HC_T_NONE)
            return true;
    }
    return false;
}

/* Press RESET on the board, as the operator does before arming. */
static inline void rig_button(rig_t *r)
{
    rig_run(r, 2);      /* the operator is slower than one tick */
    hp_plant_reset_button(&r->pl, &r->out);
    rig_run(r, 5);
}

static inline void rig_arm(rig_t *r)
{
    rig_button(r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(r, "{\"cmd\":\"arm\"}"));
    rig_run(r, 5);
    TEST_ASSERT_EQUAL_STRING("ARMED", hc_state_name(r->c.state));
}

/* Armed and holding a current. */
static inline void rig_hold(rig_t *r, const char *set)
{
    rig_arm(r);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(r, set));
    TEST_ASSERT_TRUE_MESSAGE(rig_until(r, HC_HOLD, 60000), "never HOLD");
    rig_run(r, 200);
}

static inline void rig_expect_trip(rig_t *r, hc_fault_t f, uint32_t within_ms)
{
    rig_until(r, HC_TRIP, within_ms);
    TEST_ASSERT_EQUAL_STRING("TRIP", hc_state_name(r->c.state));
    TEST_ASSERT_EQUAL_STRING(hc_fault_name(f), hc_fault_name(r->c.fault));
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r->out.i_set);
    TEST_ASSERT_TRUE(r->out.trip_req);
    TEST_ASSERT_FALSE(r->out.heater_on);
}

/* After a trip the coil empties through the diode within this long. */
static inline void rig_expect_empty(rig_t *r, uint32_t within_ms)
{
    rig_run(r, within_ms);
    TEST_ASSERT_TRUE(r->pl.latch_tripped);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 0.0f, r->pl.il);
}

#endif
