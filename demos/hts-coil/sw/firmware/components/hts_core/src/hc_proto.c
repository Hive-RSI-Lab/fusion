#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hc_proto.h"

static const char *const CMD_NAMES[HC_CMD_COUNT] = {
    "ping", "arm", "disarm", "set", "ramp", "stop", "staircase", "step",
    "heater", "trip", "reset", "cal", "status",
};

const char *hc_cmd_name(hc_cmd_type_t t)
{
    return (unsigned)t < HC_CMD_COUNT ? CMD_NAMES[t] : "?";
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

#define K_CMD 0x100u

static const struct {
    const char *name;
    unsigned bit;
} KEYS[] = {
    { "a", HC_K_A }, { "aps", HC_K_APS }, { "step", HC_K_STEP },
    { "ms", HC_K_MS }, { "k", HC_K_K }, { "l_uh", HC_K_LUH },
    { "tau_ms", HC_K_TAUMS },
};

/* Keys each command takes, and the ones it must have. */
static const struct {
    unsigned allowed, required;
} SHAPE[HC_CMD_COUNT] = {
    [HC_CMD_SET] = { HC_K_A, HC_K_A },
    [HC_CMD_RAMP] = { HC_K_A | HC_K_APS, HC_K_A },
    [HC_CMD_STAIRCASE] = { HC_K_STEP | HC_K_A | HC_K_MS, HC_K_STEP | HC_K_A },
    [HC_CMD_STEP] = { HC_K_A | HC_K_MS, HC_K_A },
    [HC_CMD_HEATER] = { HC_K_MS, HC_K_MS },
    [HC_CMD_CAL] = { HC_K_K | HC_K_LUH | HC_K_TAUMS, 0 },
};

static void store(hc_cmd_t *cmd, unsigned bit, float v)
{
    switch (bit) {
    case HC_K_A: cmd->a = v; break;
    case HC_K_APS: cmd->aps = v; break;
    case HC_K_STEP: cmd->step = v; break;
    case HC_K_MS: cmd->ms = v; break;
    case HC_K_K: cmd->k = v; break;
    case HC_K_LUH: cmd->l_uh = v; break;
    default: cmd->tau_ms = v; break;
    }
}

const char *hc_parse_command(const char *line, hc_cmd_t *cmd)
{
    const char *p = line;
    unsigned seen = 0;
    char key[8], name[12] = "";

    memset(cmd, 0, sizeof(*cmd));
    skip_ws(&p);
    if (*p++ != '{')
        return "not a JSON object";
    for (;;) {
        unsigned bit = 0;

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
    for (i = 0; i < HC_CMD_COUNT; i++)
        if (!strcmp(name, CMD_NAMES[i]))
            break;
    if (i == HC_CMD_COUNT)
        return "unknown cmd";
    cmd->type = (hc_cmd_type_t)i;
    cmd->has = seen & ~K_CMD;
    if (cmd->has & ~SHAPE[i].allowed)
        return "key not valid for this cmd";
    if ((cmd->has & SHAPE[i].required) != SHAPE[i].required)
        return "missing key for this cmd";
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

#define UV(x) ((double)(x) * 1e6)

static size_t done(int w, size_t n)
{
    return (w < 0 || (size_t)w >= n) ? 0 : (size_t)w;
}

/* Every float goes through num(): bounded width, and null for NaN or inf. */
#define NB 20
#define F(slot, v, d) num(t[slot], NB, (double)(v), (d))

size_t hc_record(const hc_t *c, char *buf, size_t n)
{
    const hc_inputs_t *in = &c->in;
    char t[21][NB];
    double vf = 0.0, vh = 0.0;

    for (int k = 0; k < HC_BOX; k++) {
        vf += c->vf_box[k];
        vh += c->vh_box[k];
    }
    vf /= HC_BOX;
    vh /= HC_BOX;

    int w = snprintf(buf, n,
        "{\"t\":%lu,\"state\":\"%s\",\"fault\":\"%s\",\"test\":\"%s\","
        "\"end\":\"%s\",\"i\":%s,\"i1\":%s,\"i2\":%s,\"i_set\":%s,"
        "\"target\":%s,\"didt\":%s,\"vf_uv\":%s,\"vh_uv\":%s,"
        "\"vb_uv\":%s,\"vc_uv\":%s,\"v_fast_mv\":%s,\"b_mt\":%s,"
        "\"t_coil\":%s,\"t_hs\":%s,\"vbat\":%s,\"vref\":%s,"
        "\"latch\":%d,\"sw\":%d,\"loop\":%d,\"heater\":%d,\"fan\":%s,"
        "\"l_uh\":%s,\"k\":%s,\"tau_ms\":%s}\n",
        (unsigned long)c->now, hc_state_name(c->state),
        hc_fault_name(c->fault), hc_test_name(c->test), c->test_end,
        F(0, c->i_lp, 3), F(1, in->i1, 3), F(2, in->i2, 3),
        F(3, c->out.i_set, 3), F(4, c->target, 3), F(5, c->didt, 2),
        F(6, UV(vf), 1), F(7, UV(vh), 1),
        F(8, UV(c->vb), 1), F(9, UV(c->vc), 1),
        F(10, (double)in->v_fast * 1e3, 2), F(11, (double)in->hall_t * 1e3, 4),
        F(12, in->t_coil_k, 2), F(13, in->t_hs_c, 1),
        F(14, in->vbat, 3), F(15, in->vref, 4),
        in->tripped ? 1 : 0, in->sw_on ? 1 : 0, in->loop_ok ? 1 : 0,
        c->out.heater_on ? 1 : 0, F(16, c->out.fan, 2),
        F(17, (double)c->cfg.l_h * 1e6, 2), F(18, c->cfg.k_bridge, 4),
        F(19, (double)c->cfg.tau_s * 1e3, 1));
    return done(w, n);
}

size_t hc_burst(const hc_t *c, char *buf, size_t n)
{
    char t[6][NB];

    int w = snprintf(buf, n,
        "{\"b\":%lu,\"i\":%s,\"vf\":%s,\"vh\":%s,\"vb\":%s,\"vc\":%s,"
        "\"mt\":%s,\"h\":%d}\n",
        (unsigned long)c->now, F(0, c->i_meas, 3),
        F(1, UV(c->in.v_full), 1), F(2, UV(c->in.v_half), 1),
        F(3, UV(c->vb), 1), F(4, UV(c->vc), 1),
        F(5, (double)c->in.hall_t * 1e3, 4), c->out.heater_on ? 1 : 0);
    return done(w, n);
}

size_t hc_point(const hc_t *c, char *buf, size_t n)
{
    const hc_point_t *p = &c->pt;
    char t[4][NB];
    int w;

    if (p->n < 0)
        w = snprintf(buf, n, "{\"cal\":1,\"l_uh\":%s,\"k\":%s}\n",
                     F(0, (double)p->l_h * 1e6, 2), F(1, p->k, 4));
    else
        w = snprintf(buf, n,
            "{\"pt\":%d,\"i\":%s,\"v_uv\":%s,\"vb_uv\":%s,\"t_coil\":%s}\n",
            p->n, F(0, p->i, 3), F(1, UV(p->v), 2), F(2, UV(p->vb), 2),
            F(3, c->in.t_coil_k, 2));
    return done(w, n);
}

size_t hc_reply(const char *cmd, const char *err, char *buf, size_t n)
{
    int w = err
        ? snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":false,\"err\":\"%s\"}\n",
                   cmd, err)
        : snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":true}\n", cmd);
    return done(w, n);
}

bool hc_line_feed(hc_linebuf_t *lb, char ch)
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
    if (ch == '\0' || lb->len >= HC_LINE_MAX)
        lb->overflow = true;    /* drop the whole line */
    else
        lb->buf[lb->len++] = ch;
    return false;
}
