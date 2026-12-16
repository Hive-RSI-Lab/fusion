/* The controller wired to the plant model, stepped at 1 kHz. */
#ifndef RIG_H
#define RIG_H

#include <string.h>
#include "gc_core.h"
#include "gc_proto.h"
#include "gp_plant.h"
#include "unity.h"

typedef struct {
    gc_config_t cfg;
    gc_t c;
    gp_plant_t pl;
    gc_inputs_t in;
    gc_outputs_t out;
    uint32_t now;
    bool ping;              /* host heartbeat at 1 Hz */
    int shots, bursts, kicks;
    bool prev_kick;
    gc_event_t ev[16];      /* the first 16 events, in order */
    int n_ev;
    gc_event_t last;
    int pulse_ms;           /* longest SOL pulse seen */
    int pulse_cur;
    int n_pulses;           /* SOL1 rising edges */
    uint32_t pulse_t[64];   /* start time of each */
    bool prev_sol;
    void (*hook)(gc_inputs_t *in, uint32_t now); /* edit the inputs the core will see */
    float vps_force;        /* >= 0: override VPS_MON as the core sees it */
    bool stall_events;      /* leave results and burst lines in the core, as a stalled app */
    bool stall_bursts;
} rig_t;

static inline void rig_init_at(rig_t *r, uint32_t now)
{
    memset(r, 0, sizeof(*r));
    r->cfg = gc_config_default();
    r->now = now;
    r->out.sdn_hold = true;
    gc_init(&r->c, &r->cfg, false, r->now);
    gp_init(&r->pl, 12345);
    r->ping = true;
    r->vps_force = -1.0f;
    gp_step(&r->pl, &r->out, &r->in);
    gc_step(&r->c, r->now, &r->in, &r->out);
}

static inline void rig_init(rig_t *r) { rig_init_at(r, 1000); }

static inline const char *rig_cmd(rig_t *r, const char *json)
{
    gc_cmd_t cmd;
    const char *e = gc_parse_command(json, &cmd);
    if (e)
        return e;
    return gc_command(&r->c, &cmd, r->now);
}

static inline void rig_step(rig_t *r)
{
    r->now++;
    gp_step(&r->pl, &r->out, &r->in);
    if (r->vps_force >= 0.0f)
        r->in.vps = r->vps_force;
    if (r->hook)
        r->hook(&r->in, r->now);
    if (r->ping && r->now % 1000 == 0)
        rig_cmd(r, "{\"cmd\":\"ping\"}");
    gc_step(&r->c, r->now, &r->in, &r->out);
    if (r->out.wdog_kick != r->prev_kick)
        r->kicks++;
    r->prev_kick = r->out.wdog_kick;
    bool sol = r->out.sol1 || r->out.sol2;
    if (sol) {
        r->pulse_cur++;
        if (r->pulse_cur > r->pulse_ms)
            r->pulse_ms = r->pulse_cur;
        if (!r->prev_sol) {
            if (r->n_pulses < 64)
                r->pulse_t[r->n_pulses] = r->now;
            r->n_pulses++;
        }
    } else {
        r->pulse_cur = 0;
    }
    r->prev_sol = sol;
    gc_event_t e;
    while (!r->stall_events && gc_event_pop(&r->c, &e)) {
        if (r->n_ev < 16)
            r->ev[r->n_ev] = e;
        r->n_ev++;
        r->last = e;
    }
    gc_bline_t b;
    while (!r->stall_bursts && gc_burst_pop(&r->c, &b))
        r->bursts++;
}

static inline void rig_run(rig_t *r, uint32_t ms)
{
    while (ms--)
        rig_step(r);
}

static inline bool rig_until(rig_t *r, gc_state_t s, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->c.state == s)
            return true;
    }
    return false;
}

static inline bool rig_until_idle(rig_t *r, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->c.test == GC_T_NONE && r->c.state != GC_ARMING)
            return true;
    }
    return false;
}

/* Run until n events have been seen. */
static inline bool rig_until_events(rig_t *r, int n, uint32_t timeout_ms)
{
    while (timeout_ms--) {
        rig_step(r);
        if (r->n_ev >= n)
            return true;
    }
    return false;
}

static inline void rig_arm(rig_t *r)
{
    rig_run(r, 20);
    TEST_ASSERT_EQUAL_STRING(NULL, rig_cmd(r, "{\"cmd\":\"arm\"}"));
    TEST_ASSERT_TRUE_MESSAGE(rig_until(r, GC_ARMED, 2000), "never ARMED");
}

static inline void rig_expect_trip(rig_t *r, gc_fault_t f, uint32_t within_ms)
{
    rig_until(r, GC_TRIP, within_ms);
    TEST_ASSERT_EQUAL_STRING("TRIP", gc_state_name(r->c.state));
    TEST_ASSERT_EQUAL_STRING(gc_fault_name(f), gc_fault_name(r->c.fault));
    TEST_ASSERT_FALSE(r->out.arm_en);
    TEST_ASSERT_TRUE(r->out.sdn_hold);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, r->out.ctrl_v);
}

#endif
