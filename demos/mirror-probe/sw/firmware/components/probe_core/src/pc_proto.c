#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "pc_proto.h"

static const char *const CMD_NAMES[PC_CMD_COUNT] = {
    "ping", "ready", "sweep", "stop", "selftest", "set", "status", "trip", "reset",
};

const char *pc_cmd_name(pc_cmd_type_t t)
{
    return (unsigned)t < PC_CMD_COUNT ? CMD_NAMES[t] : "?";
}

static void skip_ws(const char **p)
{
    while (**p == ' ' || **p == '\t' || **p == '\r')
        (*p)++;
}

/* A plain string: no escapes, shorter than n. */
static bool take_string(const char **p, char *out, size_t n)
{
    size_t i = 0;

    if (**p != '"')
        return false;
    for ((*p)++; **p != '"'; (*p)++) {
        if (**p == '\0' || **p == '\\' || i + 1 >= n)
            return false;
        out[i++] = **p;
    }
    (*p)++;
    out[i] = '\0';
    return true;
}

/* A JSON number. strtof alone would also take nan, inf and hex. */
static bool take_number(const char **p, float *out)
{
    const char *s = *p, *q = s;

    if (*q == '-')
        q++;
    if (*q < '0' || *q > '9')
        return false;
    while (*q >= '0' && *q <= '9')
        q++;
    if (*q == '.') {
        q++;
        if (*q < '0' || *q > '9')
            return false;
        while (*q >= '0' && *q <= '9')
            q++;
    }
    if (*q == 'e' || *q == 'E') {
        q++;
        if (*q == '+' || *q == '-')
            q++;
        if (*q < '0' || *q > '9')
            return false;
        while (*q >= '0' && *q <= '9')
            q++;
    }
    char tmp[24];
    size_t len = (size_t)(q - s);
    if (len >= sizeof(tmp))
        return false;
    memcpy(tmp, s, len);
    tmp[len] = '\0';
    *out = strtof(tmp, NULL);
    *p = q;
    return isfinite(*out);
}

#define K_CMD (1u << 30)

static const struct {
    const char *name;
    uint32_t bit;
} KEYS[] = {
    { "vstart", PC_K_VSTART }, { "vstop", PC_K_VSTOP }, { "steps", PC_K_STEPS },
    { "dwell", PC_K_DWELL }, { "n", PC_K_N }, { "z_mm", PC_K_Z },
    { "ihi_gain", PC_K_IHI_GAIN }, { "ilo_gain", PC_K_ILO_GAIN },
    { "vp_gain", PC_K_VP_GAIN }, { "park", PC_K_PARK },
};

#define SET_KEYS (PC_K_VSTART | PC_K_VSTOP | PC_K_STEPS | PC_K_DWELL | PC_K_N | \
                  PC_K_Z | PC_K_IHI_GAIN | PC_K_ILO_GAIN | PC_K_VP_GAIN | \
                  PC_K_PARK)

/* Keys each command takes. Only `set` takes any. */
static const uint32_t ALLOWED[PC_CMD_COUNT] = { [PC_CMD_SET] = SET_KEYS };

static void store(pc_cmd_t *cmd, uint32_t bit, float v)
{
    switch (bit) {
    case PC_K_VSTART: cmd->vstart = v; break;
    case PC_K_VSTOP: cmd->vstop = v; break;
    case PC_K_STEPS: cmd->steps = v; break;
    case PC_K_DWELL: cmd->dwell = v; break;
    case PC_K_N: cmd->n = v; break;
    case PC_K_Z: cmd->z_mm = v; break;
    case PC_K_IHI_GAIN: cmd->ihi_gain = v; break;
    case PC_K_ILO_GAIN: cmd->ilo_gain = v; break;
    case PC_K_VP_GAIN: cmd->vp_gain = v; break;
    default: cmd->park = v; break;
    }
}

const char *pc_parse_command(const char *line, pc_cmd_t *cmd)
{
    const char *p = line;
    uint32_t seen = 0;
    char key[12], name[12] = "";

    memset(cmd, 0, sizeof(*cmd));
    skip_ws(&p);
    if (*p++ != '{')
        return "not a JSON object";
    for (;;) {
        uint32_t bit = 0;

        skip_ws(&p);
        if (!take_string(&p, key, sizeof(key)))
            return "bad key";
        skip_ws(&p);
        if (*p++ != ':')
            return "expected ':'";
        skip_ws(&p);

        if (!strcmp(key, "cmd")) {
            bit = K_CMD;
            if (!take_string(&p, name, sizeof(name)))
                return "bad cmd";
        } else {
            for (size_t i = 0; i < sizeof(KEYS) / sizeof(KEYS[0]); i++)
                if (!strcmp(key, KEYS[i].name))
                    bit = KEYS[i].bit;
            if (!bit)
                return "unknown key";
            float v;
            if (!take_number(&p, &v))
                return "bad number";
            store(cmd, bit, v);
        }
        if (seen & bit)
            return "repeated key";
        seen |= bit;

        skip_ws(&p);
        if (*p == ',') {
            p++;
            continue;
        }
        if (*p == '}')
            break;
        return "expected ',' or '}'";
    }
    p++;
    skip_ws(&p);
    if (*p)
        return "text after object";
    if (!(seen & K_CMD))
        return "no cmd";

    unsigned i;
    for (i = 0; i < PC_CMD_COUNT; i++)
        if (!strcmp(name, CMD_NAMES[i]))
            break;
    if (i == PC_CMD_COUNT)
        return "unknown cmd";
    cmd->type = (pc_cmd_type_t)i;
    cmd->has = seen & ~K_CMD;
    if (cmd->has & ~ALLOWED[i])
        return "key not valid for this cmd";
    return NULL;
}

/* "null" for a value that is not a number. */
static const char *num(char *tmp, size_t n, double v, int decimals)
{
    if (!isfinite(v) || fabs(v) > 1e9)
        return "null";
    snprintf(tmp, n, "%.*f", decimals, v);
    return tmp;
}

static size_t done(int w, size_t n)
{
    return (w < 0 || (size_t)w >= n) ? 0 : (size_t)w;
}

#define NB 20
#define F(slot, v, d) num(t[slot], NB, (double)(v), (d))

size_t pc_status_line(const pc_t *c, char *buf, size_t n)
{
    char t[10][NB];
    const pc_inputs_t *in = &c->in;
    /* the current shown is whichever range the sweep would use */
    float i = fabsf(in->i_low_a) < PC_LOW_CLAMP_FRAC * PC_I_LOW_FS_A
                  ? in->i_low_a : in->i_high_a;

    int w = snprintf(buf, n,
        "{\"rec\":\"status\",\"t\":%lu,\"state\":\"%s\",\"fault\":\"%s\","
        "\"selftest\":%d,\"z_mm\":%s,\"vdrv\":%s,\"vprobe\":%s,\"i_ua\":%s,"
        "\"vneg\":%s,\"v24\":%s,\"loop\":%d,\"flag\":%d,\"hwtrip\":%d,"
        "\"seq\":%lu}\n",
        (unsigned long)c->now, pc_state_name(c->state), pc_fault_name(c->fault),
        c->selftest_ok ? 1 : 0, F(0, c->z_mm, 1), F(1, in->v_drv, 2),
        F(2, in->v_probe, 2), F(3, i * 1e6f, 3), F(4, in->v_neg, 2),
        F(5, in->v24, 2), in->loop_ok ? 1 : 0, in->drv_flag_ok ? 1 : 0,
        in->hwtrip_ok ? 1 : 0, (unsigned long)c->res.seq);
    return done(w, n);
}

size_t pc_config_line(const pc_t *c, char *buf, size_t n)
{
    char t[11][NB];
    int w = snprintf(buf, n,
        "{\"rec\":\"config\",\"vstart\":%s,\"vstop\":%s,\"steps\":%d,\"dwell\":%d,"
        "\"n\":%d,\"z_mm\":%s,\"ihi_gain\":%s,\"ilo_gain\":%s,\"vp_gain\":%s,"
        "\"ihi_off_ua\":%s,\"ilo_off_ua\":%s,\"leak_ns\":%s,\"park\":%s}\n",
        F(0, c->vstart, 2), F(1, c->vstop, 2), c->steps, c->dwell, c->n_runs,
        F(2, c->z_mm, 1), F(3, c->cal.ihi_gain, 5), F(4, c->cal.ilo_gain, 5),
        F(5, c->cal.vp_gain, 5), F(6, c->cal.ihi_off_a * 1e6f, 3),
        F(7, c->cal.ilo_off_a * 1e6f, 3), F(8, c->cal.leak_s * 1e9f, 2), F(9, c->park_v, 2));
    return done(w, n);
}

size_t pc_event_line(const pc_event_t *e, char *buf, size_t n)
{
    char t[4][NB];
    int w;

    switch (e->type) {
    case PC_EV_TRIP:
        w = snprintf(buf, n, "{\"rec\":\"event\",\"event\":\"trip\",\"t\":%lu,\"fault\":\"%s\"}\n",
                     (unsigned long)e->t, pc_fault_name(e->fault));
        break;
    case PC_EV_SELFTEST:
        w = snprintf(buf, n,
            "{\"rec\":\"event\",\"event\":\"selftest\",\"t\":%lu,\"pass\":%d,"
            "\"max_i_na\":%s,\"max_dv\":%s,\"off_ua\":%s,\"leak_ns\":%s}\n",
            (unsigned long)e->t, e->pass ? 1 : 0, F(0, e->max_i_a * 1e9f, 1),
            F(1, e->max_dv, 3), F(2, e->off_a * 1e6f, 3), F(3, e->leak_s * 1e9f, 2));
        break;
    case PC_EV_STOPPED:
        w = snprintf(buf, n, "{\"rec\":\"event\",\"event\":\"stopped\",\"t\":%lu}\n",
                     (unsigned long)e->t);
        break;
    default:
        return 0;
    }
    return done(w, n);
}

size_t pc_reply(const char *cmd, const char *err, char *buf, size_t n)
{
    int w = err
        ? snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":false,\"err\":\"%s\"}\n", cmd, err)
        : snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":true}\n", cmd);
    return done(w, n);
}

/* Sweep record, in stages: 0 head, 1 vp values, 2 current values, 3 tail. */
#define PER_CHUNK 24

void pc_sweepfmt_begin(pc_sweepfmt_t *f, const pc_sweep_t *s)
{
    f->s = s;
    f->stage = 0;
    f->idx = 0;
}

size_t pc_sweepfmt_next(pc_sweepfmt_t *f, char *buf, size_t n)
{
    const pc_sweep_t *s = f->s;
    char t[4][NB];
    size_t pos = 0;
    int w;

    if (n < PC_RECORD_MAX)
        return 0;
    switch (f->stage) {
    case 0:
        w = snprintf(buf, n,
            "{\"rec\":\"sweep\",\"seq\":%lu,\"t\":%lu,\"z_mm\":%s,\"vstart\":%s,"
            "\"vstop\":%s,\"n\":%d,\"runs\":%d,\"vp\":[",
            (unsigned long)s->seq, (unsigned long)s->t_ms, F(0, s->z_mm, 1),
            F(1, s->vstart, 3), F(2, s->vstop, 3), s->n_points, s->n_runs);
        f->stage = 1;
        return done(w, n);
    case 1:
    case 2: {
        const float *a = f->stage == 1 ? s->vp : s->i;
        float scale = f->stage == 1 ? 1.0f : 1e6f;   /* current goes out in uA */
        int dec = f->stage == 1 ? 3 : 4;
        int last = f->idx + PER_CHUNK < s->n_points ? f->idx + PER_CHUNK : s->n_points;

        for (; f->idx < last; f->idx++) {
            w = snprintf(buf + pos, n - pos, "%s%s", f->idx ? "," : "",
                         num(t[0], NB, (double)(a[f->idx] * scale), dec));
            if (w < 0 || (size_t)w >= n - pos)
                return 0;
            pos += (size_t)w;
        }
        if (f->idx >= s->n_points) {
            w = snprintf(buf + pos, n - pos, f->stage == 1 ? "],\"i_ua\":[" : "],");
            if (w < 0 || (size_t)w >= n - pos)
                return 0;
            pos += (size_t)w;
            f->stage++;
            f->idx = 0;
        }
        return pos;
    }
    case 3:
        w = snprintf(buf, n, "\"rng\":\"%.*s\"}\n", s->n_points, s->rng);
        f->stage = 4;
        return done(w, n);
    default:
        return 0;
    }
}

bool pc_line_feed(pc_linebuf_t *lb, char ch)
{
    if (ch == '\n') {
        bool ok = !lb->overflow && lb->len > 0;
        lb->buf[lb->len] = '\0';
        lb->len = 0;
        lb->overflow = false;
        return ok;
    }
    if (ch == '\r')
        return false;
    if (ch == '\0' || lb->len >= PC_LINE_MAX)
        lb->overflow = true;
    else
        lb->buf[lb->len++] = ch;
    return false;
}
