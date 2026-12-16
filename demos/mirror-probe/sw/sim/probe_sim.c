/* The controller core and the probe/plasma model as a desktop program that
 * speaks the host protocol on stdin/stdout, the same pair the QEMU build runs.
 *
 *   probe_sim [options]                          live, N times real time
 *   probe_sim --script FILE [--seconds N] ...    as fast as possible, repeatable
 *
 * Plasma (what the probe sees), all optional:
 *   --n M3 --te EV --vp V    a uniform plasma (default: the model's own profile)
 *   --profile Z:N:TE:VP,...  knots along z in mm (up to 16, linear between)
 *   --pos MM                 where the probe starts (the host's `set z_mm` moves it)
 *   --gas ar|he|h2|n2        ion mass
 *   --seed N  --speed N
 * The same can be changed while running with a set line:
 *   {"cmd":"set","n_m3":1e16,"te_ev":4,"vp_v":24}
 *   {"cmd":"set","profile":"0:4e15:3:22,150:1.2e16:4.5:25,300:6e15:3.5:23"}
 * Script lines are "SECONDS LINE". LINE is a protocol command, or a line for
 * the plant starting with '!':
 *   !open 0|1 (by default the probe is open only during the self-test)  !leak S  !fault_hv 0|1  !loop_open 0|1  !drv_flag_low 0|1
 *   !adc_stall 0|1  !rail_offset V  !v24 V  !noise 0|1
 *   !host 0|1     the automatic 1 Hz ping (on by default)
 */
#define _GNU_SOURCE
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "pc_core.h"
#include "pc_proto.h"
#include "pp_plant.h"

#define OUT_MAX PC_RECORD_MAX

static pc_config_t cfg;
static pc_t c;
static pp_t plant;
static pc_inputs_t in;
static pc_outputs_t out;
static uint32_t now = 1000;
static uint32_t next_record = 1000;
static bool auto_ping = true;
static uint32_t posted_seq;
static float z_seen = -1.0f;
static float noise_hi, noise_lo, noise_v;
static bool manual_open;   /* !open was used: stop opening the probe for the self-test */

static void emit(size_t n, const char *buf)
{
    if (n)
        fputs(buf, stdout);
}

static int parse_profile(const char *s)
{
    pp_knot_t k[PP_KNOTS];
    int n = 0;
    while (*s && n < PP_KNOTS) {
        char *e;
        k[n].z_mm = strtof(s, &e);
        if (*e != ':') return -1;
        k[n].n_m3 = strtof(e + 1, &e);
        if (*e != ':') return -1;
        k[n].te_ev = strtof(e + 1, &e);
        if (*e != ':') return -1;
        k[n].vp_v = strtof(e + 1, &e);
        n++;
        if (*e == ',') e++;
        else if (*e) return -1;
        s = e;
    }
    if (n < 1)
        return -1;
    pp_set_knots(&plant, k, n);
    pp_set_pos(&plant, plant.z_mm);
    return 0;
}

static bool set_mass(const char *gas)
{
    if (!strcmp(gas, "ar")) plant.mass_amu = 39.948f;
    else if (!strcmp(gas, "he")) plant.mass_amu = 4.0026f;
    else if (!strcmp(gas, "h2")) plant.mass_amu = 2.016f;
    else if (!strcmp(gas, "n2")) plant.mass_amu = 28.014f;
    else return false;
    return true;
}

static void inject(const char *line)
{
    char name[24] = "", a[24] = "";
    sscanf(line, "!%23s %23s", name, a);
    float x = strtof(a, NULL);
    struct { const char *name; int *value; } ints[] = {
        { "open", &plant.open }, { "fault_hv", &plant.fault_hv },
        { "loop_open", &plant.loop_open }, { "drv_flag_low", &plant.drv_flag_low },
        { "adc_stall", &plant.adc_stall },
    };
    struct { const char *name; float *value; } values[] = {
        { "leak", &plant.leak_s }, { "rail_offset", &plant.rail_offset_v },
        { "v24", &plant.v24_v },
    };
    if (!strcmp(name, "host")) { auto_ping = x != 0.0f; return; }
    if (!strcmp(name, "noise")) {
        plant.noise_hi_a = x != 0.0f ? noise_hi : 0.0f;
        plant.noise_lo_a = x != 0.0f ? noise_lo : 0.0f;
        plant.noise_v = x != 0.0f ? noise_v : 0.0f;
        return;
    }
    for (size_t i = 0; i < sizeof(ints) / sizeof(ints[0]); i++)
        if (!strcmp(name, ints[i].name)) {
            *ints[i].value = (int)x;
            if (!strcmp(name, "open"))
                manual_open = true;
            return;
        }
    for (size_t i = 0; i < sizeof(values) / sizeof(values[0]); i++)
        if (!strcmp(name, values[i].name)) { *values[i].value = x; return; }
    fprintf(stderr, "unknown plant line: %s\n", line);
}

static bool find_num(const char *line, const char *key, float *v)
{
    char pat[24];
    snprintf(pat, sizeof pat, "\"%s\":", key);
    const char *p = strstr(line, pat);
    if (!p)
        return false;
    *v = strtof(p + strlen(pat), NULL);
    return true;
}

/* A set line that carries plasma keys is the simulator's own; true if handled. */
static bool plasma_set(const char *line, char *buf)
{
    if (!strstr(line, "\"cmd\":\"set\"") && !strstr(line, "\"cmd\": \"set\""))
        return false;
    const char *prof = strstr(line, "\"profile\":\"");
    float n, te, vp;
    bool hn = find_num(line, "n_m3", &n), ht = find_num(line, "te_ev", &te),
         hv = find_num(line, "vp_v", &vp);
    if (!prof && !hn && !ht && !hv)
        return false;
    const char *err = NULL;
    if (prof) {
        char tmp[256];
        prof += 11;
        size_t len = strcspn(prof, "\"");
        if (len >= sizeof tmp || parse_profile((memcpy(tmp, prof, len), tmp[len] = 0, tmp)))
            err = "bad profile";
    } else {
        pp_set_uniform(&plant, hn ? n : plant.n_loc, ht ? te : plant.te_loc,
                       hv ? vp : plant.vp_loc);
        pp_set_pos(&plant, plant.z_mm);
    }
    emit(pc_reply("set", err, buf, OUT_MAX), buf);
    return true;
}

static void handle(const char *line)
{
    char buf[OUT_MAX];
    pc_cmd_t cmd;

    if (line[0] == '!') {
        inject(line);
        return;
    }
    if (plasma_set(line, buf))
        return;
    const char *name = "?";
    const char *err = pc_parse_command(line, &cmd);
    if (!err) {
        name = pc_cmd_name(cmd.type);
        err = pc_command(&c, &cmd, now);
        if (!err && cmd.type == PC_CMD_PING)
            return;
    }
    emit(pc_reply(name, err, buf, sizeof(buf)), buf);
}

/* One millisecond, in the order the firmware's control task runs it. */
static void tick(void)
{
    char buf[OUT_MAX];

    now++;
    if (!manual_open)
        plant.open = c.testing;     /* the self-test is run with the plasma off */
    pp_step(&plant, &out, &in);
    if (auto_ping && now % 1000 == 0) {
        pc_cmd_t ping = { .type = PC_CMD_PING };
        pc_command(&c, &ping, now);
    }
    if (c.z_mm != z_seen) {
        z_seen = c.z_mm;
        pp_set_pos(&plant, z_seen);
    }
    pc_step(&c, now, &in, &out);
    bool want = c.status_req;
    if (want || (int32_t)(now - next_record) >= 0) {
        next_record = now + 100;
        emit(pc_status_line(&c, buf, sizeof(buf)), buf);
        if (want) {
            c.status_req = false;
            emit(pc_config_line(&c, buf, sizeof(buf)), buf);
        }
    }
    if (c.res.seq != posted_seq) {
        posted_seq = c.res.seq;
        pc_sweepfmt_t f;
        pc_sweepfmt_begin(&f, &c.res);
        size_t m;
        while ((m = pc_sweepfmt_next(&f, buf, sizeof(buf))) > 0)
            emit(m, buf);
    }
    pc_event_t ev;
    if (pc_event_pop(&c, &ev))
        emit(pc_event_line(&ev, buf, sizeof(buf)), buf);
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
    while (fgets(line, sizeof(line), f)) {
        char *rest;
        double at = strtod(line, &rest);
        if (rest == line)
            continue;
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
    static pc_linebuf_t lb;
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
                if (pc_line_feed(&lb, rx[i]))
                    handle(lb.buf);
        }
        uint32_t target = first + (uint32_t)((wall() - start) * 1000.0 * speed);
        while ((int32_t)(now - target) < 0)
            tick();
        if (fflush(stdout) != 0)
            return 0;
    }
}

static int usage(void)
{
    fprintf(stderr, "usage: probe_sim [--speed N] [--seed N] [--n M3] [--te EV] [--vp V]\n"
                    "                 [--profile Z:N:TE:VP,...] [--pos MM] [--gas ar|he|h2|n2]\n"
                    "                 [--script FILE [--seconds N]]\n");
    return 2;
}

int main(int argc, char **argv)
{
    double speed = 1.0, seconds = 0.0;
    uint32_t seed = 1;
    const char *script = NULL, *profile = NULL, *gas = NULL;
    float n = -1, te = -1, vp = 1e9f, pos = 140.0f;

    for (int i = 1; i < argc; i++) {
        const char *v = i + 1 < argc ? argv[i + 1] : NULL;
        if (!v)
            return usage();
        if (!strcmp(argv[i], "--speed")) speed = atof(v);
        else if (!strcmp(argv[i], "--seed")) seed = (uint32_t)strtoul(v, NULL, 10);
        else if (!strcmp(argv[i], "--script")) script = v;
        else if (!strcmp(argv[i], "--seconds")) seconds = atof(v);
        else if (!strcmp(argv[i], "--n")) n = strtof(v, NULL);
        else if (!strcmp(argv[i], "--te")) te = strtof(v, NULL);
        else if (!strcmp(argv[i], "--vp")) vp = strtof(v, NULL);
        else if (!strcmp(argv[i], "--pos")) pos = strtof(v, NULL);
        else if (!strcmp(argv[i], "--profile")) profile = v;
        else if (!strcmp(argv[i], "--gas")) gas = v;
        else return usage();
        i++;
    }
    cfg = pc_config_default();
    pc_init(&c, &cfg, false, now);
    pp_init(&plant, seed);
    noise_hi = plant.noise_hi_a;
    noise_lo = plant.noise_lo_a;
    noise_v = plant.noise_v;
    if (gas && !set_mass(gas)) {
        fprintf(stderr, "unknown gas %s\n", gas);
        return 2;
    }
    if (profile && parse_profile(profile)) {
        fprintf(stderr, "bad --profile\n");
        return 2;
    }
    if (!profile && (n > 0 || te > 0 || vp < 1e8f)) {
        pp_set_uniform(&plant, n > 0 ? n : 1e16f, te > 0 ? te : 3.0f, vp < 1e8f ? vp : 5.0f);
    }
    pp_set_pos(&plant, pos);
    c.z_mm = pos;
    z_seen = pos;
    pp_step(&plant, &out, &in);
    return script ? run_script(script, seconds) : run_live(speed);
}
