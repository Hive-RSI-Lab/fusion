/* The controller core and the coil plant model as a desktop program that
 * speaks the host protocol on stdin/stdout, the same pair the QEMU build runs.
 *
 *   hts_sim [--speed N] [--seed N] [--ni 0|1]     live, N times real time
 *   hts_sim --script FILE [--seconds N] ...       as fast as possible, repeatable
 *
 * Script lines are "SECONDS LINE". LINE is a protocol command, or a line for
 * the plant starting with '!':
 *   !reset                    press the board's RESET button
 *   !trip_button 0|1          hold the TRIP button
 *   !ni 0|1                   no-insulation coil (charging delay) or insulated
 *   !ic A  !n X  !rc OHM      coil Ic at 77 K, n-value, NI turn-to-turn resistance
 *   !loop_open 0|1  !rtd_fault 0|1  !out_of_bath 0|1  !sw_stuck_off 0|1
 *   !supply_stuck 0|1  !ch2_dead 0|1  !adc_dead 0|1  !hang 0|1
 *   !vref V  !vbat_offset V  !ambient C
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

#include "hc_core.h"
#include "hc_proto.h"
#include "hp_plant.h"

#define LINE_MAX_OUT 512

static hc_config_t cfg;
static hc_t c;
static hp_plant_t plant;
static hc_inputs_t in;
static hc_outputs_t out = { .trip_req = true };
static uint32_t now = 1000;
static uint32_t next_record = 1000;
static bool auto_ping;

static void inject(const char *line)
{
    char name[24] = "", a[24] = "";
    sscanf(line, "!%23s %23s", name, a);
    float x = strtof(a, NULL);
    bool on = x != 0.0f;

    struct { const char *name; bool *flag; } flags[] = {
        { "ni", &plant.ni }, { "loop_open", &plant.loop_open },
        { "rtd_fault", &plant.rtd_fault }, { "out_of_bath", &plant.out_of_bath },
        { "sw_stuck_off", &plant.sw_stuck_off }, { "supply_stuck", &plant.supply_stuck },
        { "ch2_dead", &plant.ch2_dead }, { "adc_dead", &plant.adc_dead },
        { "hang", &plant.hang }, { "trip_button", &plant.button_trip },
    };
    struct { const char *name; float *value; } values[] = {
        { "ic", &plant.ic77_a }, { "n", &plant.n }, { "rc", &plant.rc_ohm },
        { "vref", &plant.vref_v }, { "vbat_offset", &plant.vbat_offset_v },
        { "ambient", &plant.ambient_c },
    };

    if (!strcmp(name, "reset")) {
        hp_plant_reset_button(&plant, &out);
        return;
    }
    if (!strcmp(name, "host")) {
        auto_ping = on;
        return;
    }
    for (size_t i = 0; i < sizeof(flags) / sizeof(flags[0]); i++)
        if (!strcmp(name, flags[i].name)) {
            *flags[i].flag = on;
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
    hc_cmd_t cmd;

    if (line[0] == '!') {
        inject(line);
        return;
    }
    const char *name = "?";
    const char *err = hc_parse_command(line, &cmd);
    if (!err) {
        name = hc_cmd_name(cmd.type);
        err = hc_command(&c, &cmd, now);
        if (!err && cmd.type == HC_CMD_PING)
            return;
    }
    emit(hc_reply(name, err, buf, sizeof(buf)), buf);
}

/* One millisecond, in the order the firmware's control task runs it. */
static void tick(void)
{
    char buf[LINE_MAX_OUT];

    now++;
    hp_plant_step(&plant, &out, &in);
    if (auto_ping && now % 1000 == 0) {
        hc_cmd_t ping = { .type = HC_CMD_PING };
        hc_command(&c, &ping, now);
    }
    hc_step(&c, now, &in, &out);
    if ((int32_t)(now - next_record) >= 0) {
        next_record = now + 100;
        emit(hc_record(&c, buf, sizeof(buf)), buf);
    }
    if (hc_bursting(&c))
        emit(hc_burst(&c, buf, sizeof(buf)), buf);
    if (c.pt_new) {
        c.pt_new = false;
        emit(hc_point(&c, buf, sizeof(buf)), buf);
    }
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
    static hc_linebuf_t lb;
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
                if (hc_line_feed(&lb, rx[i]))
                    handle(lb.buf);
        }
        uint32_t target = first + (uint32_t)((wall() - start) * 1000.0 * speed);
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
    int ni = -1;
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
        else if (v && !strcmp(argv[i], "--ni"))
            ni = atoi(v), i++;
        else {
            fprintf(stderr, "usage: hts_sim [--speed N] [--seed N] [--ni 0|1] "
                            "[--script FILE [--seconds N]]\n");
            return 2;
        }
    }
    cfg = hc_config_default();
    hc_init(&c, &cfg, false, now);
    hp_plant_init(&plant, seed);
    if (ni >= 0)
        plant.ni = ni != 0;
    return script ? run_script(script, seconds) : run_live(speed);
}
