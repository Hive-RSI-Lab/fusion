#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "fc_proto.h"

static const char *const CMD_NAMES[] = {
    "ping", "pump", "arm", "start", "set", "stop", "off", "reset",
};
#define N_CMDS (sizeof(CMD_NAMES) / sizeof(CMD_NAMES[0]))

const char *fc_cmd_name(fc_cmd_type_t t)
{
    return (unsigned)t < N_CMDS ? CMD_NAMES[t] : "?";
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

enum { K_CMD = 1, K_ON = 2, K_KV = 4, K_MA = 8, K_MTORR = 16 };

const char *fc_parse_command(const char *line, fc_cmd_t *cmd)
{
    const char *p = line;
    unsigned seen = 0;
    char key[8], name[8] = "";

    memset(cmd, 0, sizeof(*cmd));
    skip_ws(&p);
    if (*p++ != '{')
        return "not a JSON object";
    for (;;) {
        unsigned bit;
        float v = 0.0f;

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
        } else if (!strcmp(key, "on")) {
            bit = K_ON;
            if (!strncmp(p, "true", 4)) {
                cmd->on = true;
                p += 4;
            } else if (!strncmp(p, "false", 5)) {
                cmd->on = false;
                p += 5;
            } else {
                return "on must be true or false";
            }
        } else {
            if (!strcmp(key, "kv"))
                bit = K_KV;
            else if (!strcmp(key, "ma"))
                bit = K_MA;
            else if (!strcmp(key, "mtorr"))
                bit = K_MTORR;
            else
                return "unknown key";
            if (!take_number(&p, &v))
                return "bad number";
            if (bit == K_KV)
                cmd->kv = v, cmd->has_kv = true;
            else if (bit == K_MA)
                cmd->ma = v, cmd->has_ma = true;
            else
                cmd->mtorr = v, cmd->has_mtorr = true;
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

    size_t i;
    for (i = 0; i < N_CMDS; i++)
        if (!strcmp(name, CMD_NAMES[i]))
            break;
    if (i == N_CMDS)
        return "unknown cmd";
    cmd->type = (fc_cmd_type_t)i;

    unsigned allowed = K_CMD;
    if (cmd->type == FC_CMD_PUMP)
        allowed |= K_ON;
    if (cmd->type == FC_CMD_START || cmd->type == FC_CMD_SET)
        allowed |= K_KV | K_MA | K_MTORR;
    if (seen & ~allowed)
        return "key not valid for this cmd";
    if (cmd->type == FC_CMD_PUMP && !(seen & K_ON))
        return "pump needs on";
    return NULL;
}

/* "null" for a value that is not a number or is an invalid reading. */
static const char *num(char *tmp, size_t n, float v, int decimals, bool valid)
{
    if (!valid || !isfinite(v) || fabsf(v) > 1e9f)
        return "null";
    snprintf(tmp, n, "%.*f", decimals, (double)v);
    return tmp;
}

size_t fc_record(const fc_t *c, char *buf, size_t n)
{
    char kv[16], ma[16], p1[20], p2[20];
    bool hv = c->state == FC_HV_RAMP || c->state == FC_RUN;

    int w = snprintf(buf, n,
        "{\"t\":%lu,\"kv\":%s,\"ma\":%s,\"p1\":%s,\"p2\":%s,"
        "\"n_cps\":%.0f,\"gm_cps\":%.0f,\"state\":\"%s\","
        "\"n_tot\":%lu,\"gm_tot\":%lu,\"set_kv\":%.2f,\"target_kv\":%.2f,"
        "\"p_sp\":%.2f,\"valve\":%.3f,\"il\":%d,\"arcs\":%lu,"
        "\"pump\":%d,\"hv\":%d,\"armed\":%d,\"warn\":%d,\"k1\":%d,\"fault\":\"%s\"}\n",
        (unsigned long)c->now,
        num(kv, sizeof(kv), c->in.kv, 2, c->rd_valid),
        num(ma, sizeof(ma), c->in.ma, 2, c->rd_valid),
        num(p1, sizeof(p1), c->p1, 2, c->p1_st == FC_GAUGE_OK),
        num(p2, sizeof(p2), c->p2, 3, c->p2_st == FC_GAUGE_OK),
        (double)fc_n_cps(c), (double)fc_gm_cps(c), fc_state_name(c->state),
        (unsigned long)c->n_tot, (unsigned long)c->gm_tot,
        (double)c->out.set_kv, (double)(hv ? c->target_kv : 0.0f),
        (double)(hv ? c->p_sp : 0.0f), (double)c->out.valve,
        c->in.interlock_closed ? 1 : 0, (unsigned long)c->arcs,
        c->out.pump_on ? 1 : 0, c->out.hv_enable ? 1 : 0, c->armed ? 1 : 0,
        c->out.hv_warn ? 1 : 0, c->k1_on ? 1 : 0,
        fc_fault_name(c->fault));
    if (w < 0 || (size_t)w >= n)
        return 0;
    return (size_t)w;
}

size_t fc_reply(const char *cmd, const char *err, char *buf, size_t n)
{
    int w = err
        ? snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":false,\"err\":\"%s\"}\n",
                   cmd, err)
        : snprintf(buf, n, "{\"reply\":\"%s\",\"ok\":true}\n", cmd);
    if (w < 0 || (size_t)w >= n)
        return 0;
    return (size_t)w;
}

bool fc_line_feed(fc_linebuf_t *lb, char ch)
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
    if (ch == '\0' || lb->len >= FC_LINE_MAX)
        lb->overflow = true;    /* drop the whole line */
    else
        lb->buf[lb->len++] = ch;
    return false;
}
