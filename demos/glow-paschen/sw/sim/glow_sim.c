/* The controller core and the rig's plant model as a desktop program that
 * speaks the host protocol on stdin/stdout, the same pair the QEMU build runs.
 *
 *   glow_sim [--speed N] [--seed N]            live, N times real time
 *   glow_sim --polarity -1 ...                 the plant has the negative module
 *   glow_sim --script FILE [--seconds N] ...   as fast as possible, repeatable
 *
 * Script lines are "SECONDS LINE". LINE is a protocol command, or a line for
 * the plant starting with '!':
 *   !loop_open 0|1  !adc_dead 0|1  !pir_fault 0|1|2  !dump_stuck 0|1
 *   !div_open 0|1 (OUT divider open: OUT reads 0 V)
 *   !vin V  !gap MM  !p PA (true chamber pressure)  !pir_gain X  !g2_fs PA
 *   !gas 0|1|2 (air, ar, he)  !polarity 1|-1 (sign of the module)
 *   !module_scale X
 *   !host 0|1                 the automatic 1 Hz ping (on in scripts)
 * Plant lines work in live mode too.
 */
#define _GNU_SOURCE
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "gc_core.h"
#include "gc_proto.h"
#include "gp_plant.h"

#define LINE_MAX_OUT GC_RECORD_MAX

static gc_config_t cfg;
static gc_t c;
static gp_plant_t plant;
static gc_inputs_t in;
static gc_outputs_t out = { .sdn_hold = true };
static uint32_t now = 1000;
static uint32_t next_record = 1000;
static bool auto_ping;

static void inject(const char *line)
{
    char name[24] = "", a[24] = "";
    sscanf(line, "!%23s %23s", name, a);
    float x = strtof(a, NULL);

    struct { const char *name; int *value; } ints[] = {
        { "loop_open", &plant.loop_open }, { "adc_dead", &plant.adc_dead },
        { "pir_fault", &plant.pir_fault }, { "dump_stuck", &plant.dump_stuck },
        { "div_open", &plant.div_open }, { "gas", &plant.gas },
    };
    struct { const char *name; float *value; } values[] = {
        { "vin", &plant.vin }, { "gap", &plant.gap_mm }, { "p", &plant.p_pa },
        { "pir_gain", &plant.pir_gain }, { "g2_fs", &plant.g2_fs_pa },
        { "polarity", &plant.polarity }, { "module_scale", &plant.module_v_scale },
    };

    if (!strcmp(name, "host")) {
        auto_ping = x != 0.0f;
        return;
    }
    for (size_t i = 0; i < sizeof(ints) / sizeof(ints[0]); i++)
        if (!strcmp(name, ints[i].name)) {
            *ints[i].value = (int)x;
            return;
        }
    for (size_t i = 0; i < sizeof(values) / sizeof(values[0]); i++)
        if (!strcmp(name, values[i].name)) {
            *values[i].value = x;
            return;
        }
    fprintf(stderr, "unknown plant line: %s\n", line);
}

static void emit(size_t n, const char *buf)
{
    if (n)
        fputs(buf, stdout);
}

static void handle(const char *line)
{
    char buf[LINE_MAX_OUT];
    gc_cmd_t cmd;

    if (line[0] == '!') {
        inject(line);
        return;
    }
    const char *name = "?";
    const char *err = gc_parse_command(line, &cmd);
    if (!err) {
        name = gc_cmd_name(cmd.type);
        err = gc_command(&c, &cmd, now);
        if (!err && cmd.type == GC_CMD_PING)
            return;
    }
    emit(gc_reply(name, err, buf, sizeof(buf)), buf);
}

/* One millisecond, in the order the firmware's control task runs it. */
static void tick(void)
{
    char buf[LINE_MAX_OUT];

    now++;
    gp_step(&plant, &out, &in);
    if (auto_ping && now % 1000 == 0) {
        gc_cmd_t ping = { .type = GC_CMD_PING };
        gc_command(&c, &ping, now);
    }
    gc_step(&c, now, &in, &out);
    bool want = c.status_req;
    if (want || (int32_t)(now - next_record) >= 0) {
        next_record = now + 100;
        emit(gc_record(&c, buf, sizeof(buf)), buf);
        if (want) {
            c.status_req = false;
            emit(gc_config_line(&c, buf, sizeof(buf)), buf);
        }
    }
    gc_bline_t b;
    if (gc_burst_pop(&c, &b))
        emit(gc_burst_line(&b, buf, sizeof(buf)), buf);
    gc_event_t ev;
    if (gc_event_pop(&c, &ev))
        emit(gc_event_line(&ev, buf, sizeof(buf)), buf);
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
        while ((int32_t)(now - when) < 0)
            tick();
        handle(rest);
    }
    fclose(f);
    while ((int32_t)(now - end) < 0)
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
    static gc_linebuf_t lb;
    double start = wall();
    uint32_t first = now;

    for (;;) {
        struct pollfd p = { .fd = STDIN_FILENO, .events = POLLIN };
        if (poll(&p, 1, 2) > 0) {
            char rx[256];
            ssize_t n = read(STDIN_FILENO, rx, sizeof(rx));
            if (n <= 0)
                return 0;
            for (ssize_t i = 0; i < n; i++) {
                uint32_t before = lb.dropped;
                if (gc_line_feed(&lb, rx[i]))
                    handle(lb.buf);
                c.drops += lb.dropped - before;     /* over-long lines, as the firmware counts them */
            }
        }
        uint32_t target = first + (uint32_t)((wall() - start) * 1000.0 * speed);
        /* After a stall (a loaded machine), do not race through the backlog
         * without reading the host: drop all but 50 ms of it, so board time
         * slows down instead of jumping past the 3 s host timer. */
        if ((int32_t)(target - now) > 50) {
            uint32_t drop = (uint32_t)(target - now) - 50;
            start += drop / (1000.0 * speed);
            target -= drop;
        }
        while ((int32_t)(now - target) < 0)
            tick();
        if (fflush(stdout) != 0)
            return 0;
    }
}

int main(int argc, char **argv)
{
    double speed = 1.0, seconds = 0.0;
    uint32_t seed = 1;
    float polarity = 1.0f;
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
        else if (v && !strcmp(argv[i], "--polarity"))
            polarity = atof(v) < 0 ? -1.0f : 1.0f, i++;
        else {
            fprintf(stderr, "usage: glow_sim [--speed N] [--seed N] [--polarity 1|-1] "
                            "[--script FILE [--seconds N]]\n");
            return 2;
        }
    }
    cfg = gc_config_default();
    gc_init(&c, &cfg, false, now);
    gp_init(&plant, seed);
    plant.polarity = polarity;
    return script ? run_script(script, seconds) : run_live(speed);
}
