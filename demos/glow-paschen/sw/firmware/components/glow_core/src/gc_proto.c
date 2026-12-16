#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "gc_proto.h"

static const char *const CMD_NAMES[GC_CMD_COUNT] = {
    "ping", "arm", "disarm", "shot", "series", "glow", "stop", "fill",
    "decay", "set", "trip", "reset", "status",
};

const char *gc_cmd_name(gc_cmd_type_t t)
{
    return (unsigned)t < GC_CMD_COUNT ? CMD_NAMES[t] : "?";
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
    { "rate", GC_K_RATE }, { "vmax", GC_K_VMAX }, { "vstart", GC_K_VSTART },
    { "n", GC_K_N }, { "i_ma", GC_K_IMA }, { "s", GC_K_S }, { "pa", GC_K_PA },
    { "ms", GC_K_MS }, { "gap_ms", GC_K_GAPMS }, { "v", GC_K_V },
    { "ilim_ma", GC_K_ILIM }, { "glow_s", GC_K_GLOWS },
    { "ballast", GC_K_BALLAST }, { "div_out", GC_K_DIVOUT },
    { "div_anode", GC_K_DIVAN }, { "deion_s", GC_K_DEION },
    { "gauge2", GC_K_GAUGE2 }, { "polarity", GC_K_POL },
};

#define SET_KEYS (GC_K_ILIM | GC_K_GLOWS | GC_K_BALLAST | GC_K_DIVOUT | \
                  GC_K_DIVAN | GC_K_DEION | GC_K_GAUGE2 | GC_K_GAS | GC_K_POL)
#define RAMP_KEYS (GC_K_RATE | GC_K_VMAX | GC_K_VSTART)

/* Keys each command takes, and the ones it must have. */
static const struct {
    uint32_t allowed, required;
} SHAPE[GC_CMD_COUNT] = {
    [GC_CMD_SHOT] = { RAMP_KEYS, 0 },
    [GC_CMD_SERIES] = { RAMP_KEYS | GC_K_N, 0 },
    [GC_CMD_GLOW] = { RAMP_KEYS | GC_K_IMA | GC_K_S, 0 },
    [GC_CMD_FILL] = { GC_K_PA | GC_K_MS | GC_K_GAPMS, GC_K_PA },
    [GC_CMD_DECAY] = { GC_K_V | GC_K_RATE, GC_K_V },
    [GC_CMD_SET] = { SET_KEYS, 0 },
};

static void store(gc_cmd_t *cmd, uint32_t bit, float v)
{
    switch (bit) {
    case GC_K_RATE: cmd->rate = v; break;
    case GC_K_VMAX: cmd->vmax = v; break;
    case GC_K_VSTART: cmd->vstart = v; break;
    case GC_K_N: cmd->n = v; break;
    case GC_K_IMA: cmd->i_ma = v; break;
    case GC_K_S: cmd->s = v; break;
    case GC_K_PA: cmd->pa = v; break;
    case GC_K_MS: cmd->ms = v; break;
    case GC_K_GAPMS: cmd->gap_ms = v; break;
    case GC_K_V: cmd->v = v; break;
    case GC_K_ILIM: cmd->ilim_ma = v; break;
    case GC_K_GLOWS: cmd->glow_s = v; break;
    case GC_K_BALLAST: cmd->ballast = v; break;
    case GC_K_DIVOUT: cmd->div_out = v; break;
    case GC_K_DIVAN: cmd->div_anode = v; break;
    case GC_K_DEION: cmd->deion_s = v; break;
    case GC_K_GAUGE2: cmd->gauge2 = v; break;
    default: cmd->polarity = v; break;
    }
}

const char *gc_parse_command(const char *line, gc_cmd_t *cmd)
{
    const char *p = line;
    uint32_t seen = 0;
    char key[12], name[12] = "", gas[8];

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
        } else if (!strcmp(key, "gas")) {
            bit = GC_K_GAS;
            if (!take_string(&p, gas, sizeof(gas)))
                return "bad gas";
            int g;
            for (g = 0; g < GC_GAS_COUNT; g++)
                if (!strcmp(gas, gc_gas_name((gc_gas_t)g)))
                    break;
            if (g == GC_GAS_COUNT)
                return "gas must be air, ar or he";
            cmd->gas = g;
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
    for (i = 0; i < GC_CMD_COUNT; i++)
        if (!strcmp(name, CMD_NAMES[i]))
            break;
    if (i == GC_CMD_COUNT)
        return "unknown cmd";
    cmd->type = (gc_cmd_type_t)i;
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

static size_t done(int w, size_t n)
{
    return (w < 0 || (size_t)w >= n) ? 0 : (size_t)w;
}

#define NB 20
#define F(slot, v, d) num(t[slot], NB, (double)(v), (d))

size_t gc_record(const gc_t *c, char *buf, size_t n)
{
    char t[14][NB];
    float p2 = c->cfg.gauge2 ? c->p2_pa : NAN;

    int w = snprintf(buf, n,
        "{\"t\":%lu,\"state\":\"%s\",\"fault\":\"%s\",\"test\":\"%s\","
        "\"sp\":%s,\"out\":%s,\"anode\":%s,\"i_ma\":%s,"
        "\"p_pa\":%s,\"pir_v\":%s,\"p2_pa\":%s,\"photo_v\":%s,"
        "\"vin\":%s,\"vps\":%s,\"loop\":%d,\"wdog\":%d,\"shots\":%d,"
        "\"gas\":\"%s\",\"dump\":%d,\"sdn\":%d,\"pulses\":%d,\"v_glow\":%s,"
        "\"i_set_ma\":%s,\"drops\":%lu}\n",
        (unsigned long)c->now, gc_state_name(c->state), gc_fault_name(c->fault),
        gc_test_name(c->test),
        F(0, c->sp_v, 1), F(1, c->out_f, 1), F(2, c->an_f, 1),
        F(3, c->i_f * 1e3f, 4), F(4, c->p_pa, 3), F(5, c->pir_v, 4),
        F(6, p2, 2), F(7, c->ph_v, 4), F(8, c->in.vin, 2), F(9, c->in.vps, 2),
        c->in.loop_ok ? 1 : 0, c->in.wdog_ok ? 1 : 0, c->shots,
        gc_gas_name(c->cfg.gas), c->dump_open ? 1 : 0, c->sdn ? 1 : 0,
        c->fill_pulses,
        F(10, c->state == GC_GLOW ? c->an_f : NAN, 1),
        F(11, c->test == GC_T_GLOW ? c->glow_i * 1e3f : NAN, 3),
        (unsigned long)c->drops);
    return done(w, n);
}

size_t gc_config_line(const gc_t *c, char *buf, size_t n)
{
    char t[6][NB];
    const gc_config_t *g = &c->cfg;
    int w = snprintf(buf, n,
        "{\"cfg\":1,\"ilim_ma\":%s,\"glow_s\":%s,\"ballast\":%s,\"div_out\":%s,"
        "\"div_anode\":%s,\"deion_s\":%s,\"gauge2\":%d,\"gas\":\"%s\","
        "\"polarity\":%d}\n",
        F(0, g->ilim_a * 1e3f, 3), F(1, g->glow_s, 1), F(2, g->ballast, 0),
        F(3, g->div_out, 2), F(4, g->div_anode, 2), F(5, g->deion_s, 1),
        g->gauge2 ? 1 : 0, gc_gas_name(g->gas), g->polarity < 0 ? -1 : 1);
    return done(w, n);
}

size_t gc_burst_line(const gc_bline_t *b, char *buf, size_t n)
{
    char t[4][NB];
    int w = snprintf(buf, n, "{\"b\":%lu,\"out\":%s,\"an\":%s,\"i_ma\":%s,\"ph\":%s}\n",
                     (unsigned long)b->t, F(0, b->out, 1), F(1, b->an, 1),
                     F(2, b->i_ma, 4), F(3, b->ph, 4));
    return done(w, n);
}

size_t gc_event_line(const gc_event_t *e, char *buf, size_t n)
{
    char t[8][NB];
    int w;

    switch (e->kind) {
    case GC_EV_SHOT:
        w = snprintf(buf, n,
            "{\"shot\":%d,\"end\":\"%s\",\"vb\":%s,\"t_s\":%s,\"rate\":%s,"
            "\"p_pa\":%s,\"pir_v\":%s}\n",
            e->n, e->end, F(0, e->vb, 1), F(1, e->t_s, 2), F(2, e->rate, 1),
            F(3, e->p_pa, 3), F(4, e->pir_v, 4));
        break;
    case GC_EV_GLOW:
        w = snprintf(buf, n,
            "{\"glow\":1,\"end\":\"%s\",\"vb\":%s,\"v_glow\":%s,\"i_ma\":%s,"
            "\"t_s\":%s,\"p_pa\":%s}\n",
            e->end, F(0, e->vb, 1), F(1, e->v_glow, 1), F(2, e->i_ma, 3),
            F(3, e->t_s, 1), F(4, e->p_pa, 3));
        break;
    case GC_EV_FILL:
        w = snprintf(buf, n, "{\"fill\":1,\"end\":\"%s\",\"p_pa\":%s,\"pulses\":%d}\n",
                     e->end, F(0, e->p_pa, 3), e->n);
        break;
    case GC_EV_DECAY:
        w = snprintf(buf, n, "{\"decay\":1,\"end\":\"%s\",\"v\":%s,\"t_s\":%s}\n",
                     e->end, F(0, e->v_glow, 1), F(1, e->t_s, 2));
        break;
    default:
        return 0;
    }
    return done(w, n);
}

size_t gc_reply(const char *cmd, const char *err, char *buf, size_t n)
{
    int w = err
        ? snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":false,\"err\":\"%s\"}\n", cmd, err)
        : snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":true}\n", cmd);
    return done(w, n);
}

bool gc_line_feed(gc_linebuf_t *lb, char ch)
{
    if (ch == '\n') {
        bool ok = !lb->overflow && lb->len > 0;
        if (lb->overflow)
            lb->dropped++;
        lb->buf[lb->len] = '\0';
        lb->len = 0;
        lb->overflow = false;
        return ok;
    }
    if (ch == '\r')
        return false;
    if (ch == '\0' || lb->len >= GC_LINE_MAX)
        lb->overflow = true;    /* drop the whole line */
    else
        lb->buf[lb->len++] = ch;
    return false;
}
