/* The controller core and plant model as a desktop program that speaks the
 * host protocol on stdin/stdout.
 *
 *   fusor_sim [--speed N] [--seed N]        live, N times real time
 *   fusor_sim --script FILE [--seconds N]   as fast as possible, repeatable
 *
 * Script lines are "SECONDS LINE". LINE is a protocol command, or a fault for
 * the plant: !interlock_open 0|1, !arc, !leak MTORR_PER_S, !gas_empty 0|1,
 * !gm_extra CPS, !p1 ok|dead|open|stuck, !p2 ..., !arcs_above KV HZ,
 * !h2 0|1 (hydrogen control: no neutrons), !host 0|1 (the automatic 1 Hz ping).
 * Faults work in live mode too.
 */
#define _GNU_SOURCE
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "fc_core.h"
#include "fc_plant.h"
#include "fc_proto.h"

static fc_config_t cfg;
static fc_t fc;
static fc_plant_t plant;
static fc_inputs_t in;
static fc_outputs_t out;
static uint32_t now = 1000;
static bool auto_ping;

static fc_plant_gauge_t gauge_fault(const char *s)
{
    if (!strcmp(s, "dead"))
        return FC_PG_DEAD;
    if (!strcmp(s, "open"))
        return FC_PG_OPEN;
    if (!strcmp(s, "stuck"))
        return FC_PG_STUCK;
    return FC_PG_OK;
}

static void inject(const char *line)
{
    char name[24] = "", a[16] = "", b[16] = "";
    sscanf(line, "!%23s %15s %15s", name, a, b);
    float x = strtof(a, NULL);

    if (!strcmp(name, "interlock_open"))
        plant.interlock_open = x != 0;
    else if (!strcmp(name, "arc"))
        plant.arc_now = 3;
    else if (!strcmp(name, "leak"))
        plant.leak_mtorr_s = x;
    else if (!strcmp(name, "gas_empty"))
        plant.gas_empty = x != 0;
    else if (!strcmp(name, "h2"))
        plant.h2 = x != 0;
    else if (!strcmp(name, "gm_extra"))
        plant.gm_extra_cps = x;
    else if (!strcmp(name, "p1"))
        plant.p1_fail = gauge_fault(a);
    else if (!strcmp(name, "p2"))
        plant.p2_fail = gauge_fault(a);
    else if (!strcmp(name, "arcs_above")) {
        plant.arc_above_kv = x;
        plant.arc_rate_hz = strtof(b, NULL);
    } else if (!strcmp(name, "host"))
        auto_ping = x != 0;
    else
        fprintf(stderr, "unknown fault: %s\n", line);
}

static void handle(const char *line)
{
    char buf[FC_RECORD_MAX];
    fc_cmd_t cmd;

    if (line[0] == '!') {
        inject(line);
        return;
    }
    const char *name = "?";
    const char *err = fc_parse_command(line, &cmd);
    if (!err) {
        name = fc_cmd_name(cmd.type);
        err = fc_command(&fc, &cmd, FC_SRC_USB, now);
        if (!err && cmd.type == FC_CMD_PING)
            return;
    }
    if (fc_reply(name, err, buf, sizeof(buf)))
        fputs(buf, stdout);
}

static void tick(void)
{
    char buf[FC_RECORD_MAX];

    now++;
    fc_plant_step(&plant, 0.001f, &out, &in);
    if (auto_ping && now % 1000 == 0) {
        fc_cmd_t ping = { .type = FC_CMD_PING };
        fc_command(&fc, &ping, FC_SRC_USB, now);
    }
    fc_step(&fc, now, &in, &out);
    if (now % 100 == 0 && fc_record(&fc, buf, sizeof(buf)))
        fputs(buf, stdout);
}

static int run_script(const char *path, double seconds)
{
    FILE *f = fopen(path, "r");
    if (!f) {
        perror(path);
        return 1;
    }
    char line[256];
    uint32_t end = now + (uint32_t)(seconds * 1000.0);
    auto_ping = true;
    while (fgets(line, sizeof(line), f)) {
        char *rest;
        double at = strtod(line, &rest);
        if (rest == line)
            continue;               /* blank or comment */
        rest += strspn(rest, " \t");
        rest[strcspn(rest, "\r\n")] = '\0';
        uint32_t when = 1000 + (uint32_t)(at * 1000.0);
        while (now < when)
            tick();
        handle(rest);
    }
    fclose(f);
    while (now < end)
        tick();
    return 0;
}

static double wall(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static int run_live(double speed)
{
    static fc_linebuf_t lb;
    double start = wall();
    uint32_t first = now;

    for (;;) {
        struct pollfd p = { .fd = STDIN_FILENO, .events = POLLIN };
        if (poll(&p, 1, 2) > 0) {
            char rx[256];
            ssize_t n = read(STDIN_FILENO, rx, sizeof(rx));
            if (n <= 0)
                return 0;
            for (ssize_t i = 0; i < n; i++)
                if (fc_line_feed(&lb, rx[i]))
                    handle(lb.buf);
        }
        uint32_t target = first + (uint32_t)((wall() - start) * 1000.0 * speed);
        while (now < target)
            tick();
        if (fflush(stdout) != 0)
            return 0;
    }
}

int main(int argc, char **argv)
{
    double speed = 1.0, seconds = 0.0;
    uint32_t seed = 1;
    const char *script = NULL;

    for (int i = 1; i < argc; i++) {
        const char *v = i + 1 < argc ? argv[i + 1] : NULL;
        if (v && !strcmp(argv[i], "--speed"))
            speed = atof(v), i++;
        else if (v && !strcmp(argv[i], "--seed"))
            seed = (uint32_t)strtoul(v, NULL, 10), i++;
        else if (v && !strcmp(argv[i], "--script"))
            script = v, i++;
        else if (v && !strcmp(argv[i], "--seconds"))
            seconds = atof(v), i++;
        else {
            fprintf(stderr, "usage: fusor_sim [--speed N] [--seed N] [--script FILE [--seconds N]]\n");
            return 2;
        }
    }
    cfg = fc_config_default();
    fc_init(&fc, &cfg, false);
    fc_plant_init(&plant, &cfg, seed);
    return script ? run_script(script, seconds) : run_live(speed);
}
