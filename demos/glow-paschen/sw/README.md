# glow-paschen firmware and host software

The controller firmware (ESP32-S3, ESP-IDF v5.5.6) and the operator program
(Python) for the glow-paschen demo. The design, with every limit the firmware
enforces, is in [../DESIGN.md](../DESIGN.md) sections 3 to 6. Hazards are in
[../safety.md](../safety.md): **read it before building hardware.** The output
is 2 kV and the capacitor stores energy.

State: tested on the host, against a plant model and in the ESP32-S3 emulator.
It has not run on real hardware.

| Folder | What |
|---|---|
| `firmware/components/glow_core/` | state machine, trips, breakdown detector, tests, fill, protocol; plain C. Every limit is in `include/gc_config.h` |
| `firmware/components/glow_plant/` | model of the supply, the gap (Paschen), the Pirani gauge and the dump |
| `firmware/main/` | ESP32-S3 pins (`hal_pins.h`), ADCs, DAC, USB, the simulated HAL |
| `firmware/test/host/` | unit tests against the plant model |
| `sim/` | the same controller and plant as a desktop program |
| `host/` | operator program, run logs, Paschen fit, SVG plot, CSV export, tests |

## Try it with no hardware

```sh
make -C sim
cd host
python3 -m glow_host table                     # the table in DESIGN.md section 1
python3 -m glow_host sweep "exec:../sim/build-host/glow_sim --speed 10" \
    --gas air --gap 10 --from 40 --to 1500 --points 7 --shots 3 --log demo.jsonl
python3 -m glow_host plot demo.jsonl           # demo.svg
python3 -m glow_host export demo.jsonl         # CSV files
```

By hand: `python3 -m glow_host run exec:../sim/build-host/glow_sim`, then `arm`,
`fill 100`, `shot vstart=100 rate=25`, `disarm`, `quit`. Lines starting with `!`
change the plant: `!p 100`, `!gas ar`, `!polarity -1`, `!gap 8`, `!loop_open 1`,
`!adc_dead 1`, `!pir_fault 1`, `!dump_stuck 1`, `!div_open 1`, `!vin 20`, `!pir_gain 0.5`,
`!g2_fs 1`, `!module_scale 1.1`, `!host 0`. The sim takes `--speed N`; the
host pings once per 500 ms of board time, and the board trips (`host_lost`)
after 3 s of board time without a command, so a fast sim needs a host that is
not stalled. After a stall of its own, the sim drops all but 50 ms of the
backlog, so on a loaded machine board time slows down instead of jumping.

## Test

```sh
export PATH=$HOME/.local/bin:$PATH                       # the fw module
heavy --quick fw host-test firmware                      # controller unit tests
make -C sim
(cd host && python3 -m unittest discover -s tests -t .)  # host program tests
fw build firmware --qemu
fw qemu firmware --scenario all                          # six runs in the emulator
```

The host tests need only Python 3.10 or later and a C compiler for the sim.
They include a whole sweep of the sim through the host: the fitted A and B
are within 10 % of the plant constants.

## Build and flash

`fw setup firmware` installs ESP-IDF v5.5.6. With an ESP-IDF 5.5 environment
of your own, `idf.py set-target esp32s3 build flash` in `firmware/` does the
same.

```sh
fw build firmware
fw flash firmware --port /dev/ttyACM0
```

- Plug into the board's built-in USB port (USB Serial/JTAG). It carries the
  protocol; the boot log is on UART0.
- To run the firmware on a bare dev board with the plant model, turn on
  "Run against the plant model" (`GLOW_SIM`) with `fw idf firmware -- menuconfig`.
  No pin is driven. **Turn it off again before the board goes on the rig.**
- Check the pin map in `firmware/main/hal_pins.h` against DESIGN.md section 4.3.
- A negative HV module: send `set polarity -1` while SAFE. The firmware
  multiplies the OUT and ANODE readings by the polarity before any check.
  If the setting and the module disagree, the first shot trips with fault
  `polarity` (OUT more than 50 V the wrong way for 20 ms).

## Run

Needs Python 3.10 or later; `pyserial` for a serial link. From `host/`:

```sh
python3 -m glow_host run /dev/ttyACM0       # COM5 on Windows
python3 -m glow_host sweep /dev/ttyACM0 --gas air --gap 10 --from 40 --to 1500
python3 -m glow_host report run-*.jsonl     # B, A, minimum, Chen comparison
```

Each run is logged to `run-DATE-TIME.jsonl` (or `--log FILE`). Type `help`.

| Type | Effect |
|---|---|
| `arm`, `disarm` | start the arming sequence; open the output (disarm implies stop) |
| `stop`, `trip`, `reset` | end a test; trip now; clear a trip |
| `shot vstart=V rate=V/S vmax=V` | ramp until breakdown; the burst is logged |
| `series N ...` | N shots, same keys |
| `glow i_ma=I s=S` | hold a glow current |
| `decay V rate=V/S` | charge, shut the module down with the dump open, log the fall through the bleeder and dividers; tau and C |
| `fill PA ms=MS gap_ms=MS` | gas pulses until the pressure; refused above 3 kPa |
| `set KEY VALUE`, `gas G`, `polarity P` | ilim_ma, glow_s, ballast, div_out, div_anode, deion_s, gauge2, gas, polarity; gas, polarity and the calibration only while SAFE |
| `meta gas=air gap_mm=10` | note what only the operator knows |

## Decisions

Where the design left a choice open it was made here. Each is a `Decided:` line.

Decided: there is a state ARMING between SAFE and ARMED. A decay shows RAMP throughout; a series between shots stays ARMED.
Decided: `disarm` is allowed in any armed state and implies stop; `reset` is only for TRIP, and only with OUT and ANODE under 50 V.
Decided: arming needs LOOP_OK, VIN 23 to 25 V, a valid gauge, no fault, no dump latch, WDOG_OK, OUT and ANODE under 50 V and an ADC that reads. It waits for VPS (200 ms), opens the dump after 50 ms, then averages 100 ms of OUT and ANODE as the offset (over 20 V is fault `adc`; at least 20 samples are needed).
Decided: the loop, VIN and VPS trips apply only while armed. `host_lost` applies only while the module runs. Any command, ping included, refreshes the host timer (3 s).
Decided: fault names `loop_open` and `vin` are used for the loop and the 24 V supply.
Decided: a `dump` fault is latched until a power cycle. `reset` refuses it with "dump fault latched, power cycle" and the board stays in TRIP.
Decided: a wrong-sign module (an unlabelled swap, or `polarity` left at the wrong value) is caught on the first shot, not at arm: at arm the module is off and OUT reads about 0 V. While a test drives the module, OUT below -50 V (signed, after polarity) for 20 ms trips fault `polarity`, before the tracking error would (mirror-probe `DESIGN.md` §5).
Decided: a setpoint over 2000 V or a ramp over 100 V/s is refused with an error reply; the `setpoint` and `ramp` faults are internal backstops.
Decided: after every test the dump stays closed until OUT and ANODE are under 50 V and the deion time has passed.
Decided: a glow is a PI controller on the current. It ends at `s` seconds or when the current goes out; the `glow_time` trip is a backstop at the limit plus 1 s.
Decided: a fill pulse is 50 ms by default (at most 200), spacing 2000 ms by default (at least 1000), at most 50 pulses per command. The fill pressure is max(Pirani times a fill factor, second gauge); the factors are air 1.0, argon 2.6, helium 1.0. The record `p_pa` is the true pressure: the Pirani reading divided by the gauge model (air 1; argon 1.6 + 0.4 log10(p/10 Pa) above 10 Pa; helium 1.0 - 0.1 log10(p/10 Pa) above 10 Pa), the same model the plant uses. The fill factors stay above that model up to 3 kPa, so the fill limit stays conservative.
Decided: a sweep goes up in pressure (there is no pump); the host loops `fill` on end `pulses`.
Decided: the second gauge is 10000 Pa at 10 V by default; the VIN and VPS monitor dividers are 11:1 in `hal_esp.c`.
Decided: the breakdown detector needs 2 consecutive samples of either criterion: current over 200 uA, or an anode drop of over 15 % from the 20 ms window maximum while that maximum is at least 100 V. The reported V_b is that window maximum.
Decided: the 1 kHz burst is a ring of 256 samples; a breakdown burst is 50 ms before the trigger and 200 lines in all; a decay burst is 10000 lines. The output queue has 32 entries.
Decided: `polarity` is a config key, set only in SAFE (any other state replies "polarity can only be set while SAFE"), and it is 1 or -1.
Decided: the host pings every 500 ms of board time, only while records arrive; a host that cannot see the board lets it trip.
Decided: the sweep starts each series at 0.6 times the predicted V_b, at 25 V/s up to 2000 V, and skips pressures where the formula predicts no breakdown under 1.9 kV or that are below the present pressure.
Decided: the fit is for B and c = ln A - ln ln(1 + 1/gamma) with the left branch (pd under 0.9 pd_min) left out; A is quoted for the table gamma. A and gamma cannot be separated (see below).
Decided: the true pressure is the second gauge when the record has it; otherwise the Pirani, corrected for the gas, and marked `pirani_uncorrected` for a non-air gas above 10 Pa.
Decided: a decay runs with the dump open. The charge falls through the 20 MOhm bleeder and both dividers (about 16.7 MOhm in parallel with the default calibration, tau about 3.8 s); the host takes that resistance from the `cfg` line of the run. C is the charge that left (OUT over that resistance plus the logged gap current, so a dummy load or a glow on the anode is counted) divided by the fall in OUT; with no gap current that is tau over the resistance.
Decided: the plant holds a glow at min(300, 0.7 V_b) + 10 V per mA.
Decided: the breakdown current threshold is 200 uA. A 1 % mismatch between the OUT and ANODE dividers reads as about 100 uA at 2 kV with no discharge.
Decided: the default ballast is 204 kOhm, the four 51 kOhm parts of DESIGN.md §3 in series; the measured value is entered with `set ballast`. `ballast` is set in ohms, 180000 to 230000; `div_out` and `div_anode` are 1800 to 2200. All three, with `gas` and `polarity`, are set only while SAFE ("calibration can only be set while SAFE").
Decided: an open OUT divider trips fault `div_open` in every state: ANODE over 100 V with OUT under 20 V for 5 ms, or ANODE above OUT by more than 20 V plus 25 % of ANODE for 20 ms (magnitudes, so either polarity).
Decided: every line the board loses (result queue full, burst ring overrun, overlong command, full command or output queue) adds to `drops` in the record; the host shows `LOST N lines` in the status line when it is not 0.
Decided: VIN and VPS are filtered on the board (first order, about 4 ms at 1 kHz) before the 20 ms trips, so ADC noise alone does not trip them.
Decided: when the dump closes on more than 200 V, OUT and ANODE must both fall under 50 V within 300 ms, else fault `dump`.

## Where the design was found wrong or unclear

- Section 6 asks for A, B and gamma from the fit. Only c = ln A - ln ln(1 + 1/gamma)
  enters the curve, so A and gamma cannot be told apart: the fit gives B and c.
- The Pirani reads low in argon above about 10 Pa, so "gauge under 3 kPa" alone lets the
  real pressure pass the limit. The fill uses the fill factor and the second gauge.
- The formula's minimum for air is about 207 V at pd 0.57, well under Chen's 327 V and
  under the 300 V sustaining voltage assumed for a glow. The report shows the gap.
- The section 1 table agrees with the formula to about 3.5 % (air, 30 Pa, 10 mm: 1060 V
  against 1080 V in the table).
- "Glow for at most the limit" and "trip on a glow longer than the limit" overlap; the
  first is the test end, the second a backstop.
- No record formats for glow, decay, fill or shot, no fault names for loop and VIN, and no
  VIN and VPS divider ratios were given; the choices are above.
- A 100 uA breakdown threshold is at the size of the reading error from a 1 % divider
  mismatch at 2 kV; the threshold is 200 uA.
