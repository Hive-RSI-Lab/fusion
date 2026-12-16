# mirror-probe firmware and host software

The probe-driver firmware (ESP32-S3, ESP-IDF v5.5.6) and the operator program
(Python, standard library only) for the mirror-probe demo. The design, with
every limit the firmware enforces, is in [../DESIGN.md](../DESIGN.md) sections
1, 4, 5 and 6. Hazards are in [../safety.md](../safety.md): **read it before
building hardware.**

State: tested on the host and in the emulator; not on hardware.

| Folder | What |
|---|---|
| `firmware/components/probe_core/` | state machine, sweep, trips, self-test, JSON protocol; plain C, limits in `pc_config.h` |
| `firmware/components/probe_plant/` | model of the plasma, the probe, the rails and the driver, with B(z) from the section 1 ring formula |
| `firmware/main/` | ESP32-S3 pins (`hal_pins.h`, the section 4 map), ADC, DAC, USB (`hal_esp.c`), the sim HAL (`hal_sim.c`, `CONFIG_PROBE_SIM`), `link.c` |
| `firmware/test/host/` | Unity tests against the plant model |
| `firmware/fw.json` | `fw` settings and the emulator scenarios |
| `sim/` | the same controller and plant as a desktop program speaking the same JSON |
| `host/mirror_host/` | `field`, `langmuir` (I-V fits), `profile`, `link`, `plot` (SVG), `cli` |
| `host/tests/` | unittest suite, including a whole scan against the sim |

## Try it with no hardware

```sh
make -C sim
cd host
python3 -m mirror_host field                      # the section 1 table, r(z) and r_ce/r_probe
python3 -m mirror_host field --r-mid 20 --svg field.svg
python3 -m mirror_host sweep "exec:../sim/build-host/probe_sim --speed 20" --at 140 --svg iv.svg --out one.jsonl
python3 -m mirror_host scan "exec:../sim/build-host/probe_sim --speed 20" none \
    --gas ar --pressure 8 --current 2 --yes --out scan.jsonl
python3 -m mirror_host report scan.jsonl           # Te, n, Vp, Vf per position
python3 -m mirror_host plot scan.jsonl --iv        # scan-profile.svg and one I-V per position
```

`--speed N` runs the sim N times faster than real time; run it at 1 when you
drive a real glow-ctl too. The sim's plasma is set with `--n`, `--te`, `--vp`,
`--pos`, `--gas` and `--profile Z:N:TE:VP,...`, and while it runs by a `set`
line such as `{"cmd":"set","profile":"0:4e15:3:4,150:1.2e16:4.5:6,300:6e15:3.5:5"}`
(keys `n_m3`, `te_ev`, `vp_v`, `profile`; these exist only in the sim). Lines
starting with `!` change the plant: `!open 1`, `!fault_hv 1`, `!loop_open 1`,
`!drv_flag_low 1`, `!adc_stall 1`, `!leak S`, `!rail_offset V`, `!v24 V` and a
noise switch (the list is in `sim/probe_sim.c`).

With real hardware, `scan` takes the probe board and the glow-ctl board:

```sh
python3 -m mirror_host scan /dev/ttyACM0 /dev/ttyACM1 --gas ar --pressure 8 --current 2 --purged
```

It asks you to move the probe tip to each position with the glow off (travel
is z = 0 to 270 mm, default positions 0, 30, 60, 90, 120, 140, 180, 210, 240,
270), then arms glow-ctl, fills to the pressure, lights the glow, sweeps and
switches the glow off again. The glow side comes from the glow-paschen package
(`../../glow-paschen/sw/host`), imported only for `scan`; give `none` as the
glow link to hold the glow by hand, or if that package is not there. Gases for
glow-ctl are `air`, `ar`, `he`. Run once with `--magnets on` and once with
`--magnets off` into logs, then `report` each. Te is printed only where the
electron gyroradius at the local B is more than five times the probe radius
(r_ce/r_probe > 5, roughly z = 85 to 200 mm at 3 eV); elsewhere n is computed
with Te taken from the nearest usable positions and flagged `te_assumed`. With
the magnets on, every fit carries `e_shadowed`: the probe sits in the field-line
shadow of its own 3.2 mm sleeve, so the electron side (Te, Vp) is indicative
only and n comes from ion saturation (DESIGN section 3).

Options worth knowing: `--purged` tells `scan` the chamber was purged with
argon (BUILD step 6), so the base gas counts as argon in the logged argon
fraction (`ar_frac_min`; without it the base gas counts as air and the host
warns under 80 %). When the pressure drifts out of its 20 % window, `scan`
turns the glow off and asks you to pump down and refill instead of stopping.
`--park` on `sweep` and `scan` (the board's `set park`, -50 to 0 V, default
-30) sets the voltage the probe waits at between sweeps; at 0 V it would act as a second anode.

## Test

```sh
export PATH=$HOME/.local/bin:$PATH
heavy --quick fw host-test firmware                  # Unity: sweep shapes, every trip, self-test, SAFE at reset
make -C sim                                          # the desktop sim
(cd host && timeout 280 python3 -m unittest discover -s tests -t .)
heavy timeout 600 fw build firmware --qemu           # emulator build
heavy timeout 600 fw qemu firmware --scenario all    # selftest, sweep, lid, driver, hv, host_lost, reset
```

## Build and flash

```sh
fw build firmware
fw flash firmware /dev/ttyACM0
```

The firmware comes up SAFE with NEG_EN and DRV_EN low. The host sends `ready`
(rail up, 20 ms settle), then `selftest` with the glow off, then
`sweep`; it must send any line (`ping`) at least every 3 s during a sweep or the
board trips `host_lost`.

## Decided

- Decided: `set` takes `z_mm`, the operator-reported probe position. The core keeps it and echoes it in sweep records; the sim uses it to move the plant.
- Decided: one `sweep` command gives one record holding the n-run average with steps+1 points. It has no `v` array: it carries the measured probe voltage `vp` and the current `i_ua` (microamperes). The host uses the measured voltage when it is complete and rising, else the nominal staircase.
- Decided: the self-test is a fixed full-range sweep (-50 to +20 V, 70 steps, 1 run) with the glow off. A `selftest` event reports `pass` 1 or 0; a failure is not a trip. Any trip and any reset clear the pass, and `sweep` is refused ("self-test first") until it passes again. In the sim the plasma is opened automatically during the self-test.
- Decided: trips act on the uncalibrated readings; calibration (`ihi_gain`, `ilo_gain`, `ilo_off`, `vp_gain`) applies only to recorded data.
- Decided: the lid trip applies whenever the negative rail is on. The rail trip has a 3 ms debounce, a 20 ms settle and a 500 ms startup timeout; `ready` pulses FAULT_CLR and enters READY after 20 ms of rail OK.
- Decided: in the plant the HIGH channel stays linear to about 10 mA so the 8 mA overcurrent trip can be seen. Electron current into the probe is positive, so ion saturation is negative.
- Decided: records carry `"rec":"status"|"sweep"|"event"|"config"`; replies carry `"reply"` and `ok`.
- Decided: board constants that DESIGN does not give: HIGH +-12 mA (0.100 V/mA) and LOW +-118.8 uA (x101) map to the ADS131M04 +-1.2 V full scale, as in the board's `blocks.md`; the VPROBE and driver-output divider is 84.333:1; V24 uses an 11:1 divider; VNEG is read as `2.5 + (Vpin-2.5)*28`; ADS131M04 clock register 0x0F0E with ADC_CLKIN from LEDC at 8.192 MHz; DAC80501 register 0x04=0x0001, data register 0x08. Check each against the real board before flashing.
- Decided: the default sim plasma has Vp of 4 to 6 V (a few volts above the grounded anode), so the knee lies inside the +20 V sweep end.
- Decided: Te is reported only where r_ce/r_probe > 5 (gyroradius from v = sqrt(2kT/m), 1.05 mm at 3 eV and 5.54 mT, as DESIGN gives); n uses interpolated Te there, flagged `te_assumed`, and electron density is flagged `ne_cut` where the probe is magnetised.
- Decided: the fit's Vp is the peak of dI/dV (about 1 V low from smoothing); `vp_int` (Te line meets the saturation line) is the cross-check, and `vp_disagree` flags a mismatch.
- Decided: host run logs are JSONL with `meta`, `sweep` and `event` lines; `scan` also writes `OUT.glow.jsonl` for the glow side.
- Decided: `scan` holds one glow per position (50 s, under glow-ctl's 60 s default limit) and keeps glow-ctl pinged during every probe wait.
- Decided: the host's `Board` pings every 0.5 s and waits for READY after each record before the next command.
- Decided: Unity and unittest seeds, noise (5 % of Iis for the synthetic fits) and tolerances are my own choices; the default sweep averages 4 runs and reports z_mm 0 until `set` gives a position.
