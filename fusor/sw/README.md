# Fusor F1 firmware and host software

The controller firmware (ESP32-S3, ESP-IDF v5.5.6) and the operator program
(Python) for the F1 D-D fusor. Signals follow `../INTERFACES.md`. What the
software does about high voltage and safety is in
[SAFETY-LOGIC.md](SAFETY-LOGIC.md): **read it before building hardware.**

State: tested on the host, in a plant simulation and in the ESP32-S3 emulator.
It has not run on real hardware.

| Folder | What |
|---|---|
| `firmware/components/fusor_core/` | state machine, gauges, protocol; plain C |
| `firmware/components/fusor_plant/` | model of the supply, chamber and pulse counters |
| `firmware/main/` | ESP32-S3 pins, ADC, PWM, pulse counters, USB and TCP |
| `firmware/test/host/` | unit tests against the plant model |
| `sim/` | the same controller and plant as a desktop program |
| `host/` | operator program, logs, plots, statistics, calibration, tests |

## Try it with no hardware

```sh
make -C sim
cd host
python3 -m fusor_host run exec:../sim/build-host/fusor_sim --gas d2
```

Type `pump on`, wait for READY (about a minute; the loop closed and J_HV connected), then `arm` and, about 2 s later, `start 30`. `arm` raises K1_PERMIT and runs the K1 self-test (K1 drops and the enable readback is checked); `start` is refused with "arming: K1 self-test running" until it has passed since the last restart.
In the simulator, lines starting with `!` inject faults:
`!interlock_open 1`, `!arc`, `!leak 50`, `!gas_empty 1`, `!gm_extra 200`,
`!p2 dead`, `!arcs_above 25 2`, `!h2 1`.

## Test

```sh
export PATH=$HOME/modules/bin:$PATH     # the fw module
fw host-test firmware                   # controller unit tests
(cd host && python3 -m unittest)        # host program tests
fw build firmware --qemu
fw qemu firmware --scenario all         # full runs in the emulator
```

## Build and flash

`fw setup firmware` installs ESP-IDF v5.5.6. With an ESP-IDF 5.5 environment of
your own, `idf.py set-target esp32s3 build flash` in `firmware/` does the same.

```sh
fw build firmware
fw flash firmware --port /dev/ttyACM0
```

- Plug into the board's **built-in USB** port (USB Serial/JTAG, GPIO19/20). It
  carries only the protocol; the boot log is on UART0.
- Wi-Fi is off by default. To watch over the network, set "Fusor controller"
  → SSID and password with `fw idf firmware -- menuconfig`. They are stored in
  `sdkconfig`, which git ignores. Never put them in `sdkconfig.defaults`.
- To run the firmware on a bare dev board with the plant model, turn on
  `FUSOR_SIM` in the same menu and connect through the UART port. No pin is
  driven. **Turn it off again before the board goes on the machine.**
- Check the pin map in `firmware/main/hal_pins.h` against `../INTERFACES.md`.
- Before first HV, do the checks in SAFETY-LOGIC.md section 10.

## Run

Needs Python 3.10 or later, `pyserial` for a serial link and `matplotlib` for
plots (both optional otherwise). From `host/`:

```sh
python3 -m fusor_host run /dev/ttyACM0 --gas d2      # COM5 on Windows
python3 -m fusor_host run tcp:ADDRESS:3333 --gas d2  # watch, stop, off only
```

| Type | Effect |
|---|---|
| `pump on`, `pump off` | roughing pump, through its relay (off is refused while HV is on) |
| `arm` | needed before each `start`; lapses after 10 s; refused until the loop has been opened once since power-up |
| `start KV [MA [MTORR]]` | 10 s warning, then ramp; default 10 mA, 10 mTorr |
| `set KV [MA [MTORR]]` | change the running point |
| `stop` / `off` | HV off / HV and pump off |
| `reset` | clear a fault once the cause is gone |
| `gas d2`, `gas h2` | record which gas is on the line (HV off only) |
| `note TEXT` | add a note to the log |
| `quit` | stop, then exit |

The operator sits 3 m or more away (`../safety.md`), so use a USB cable of up to
5 m, preferably through a USB isolator. High voltage cannot be commanded over
Wi-Fi.

A run ends by itself after 600 s. Each run writes `run-DATE-TIME.jsonl`: one
record every 100 ms, plus commands and notes.

## Say whether fusion was measured

Take three kinds of data with the tube and moderator left where they are:

1. **Background**: HV off, at least 5 minutes.
2. **Deuterium** run, at least 60 s at the operating point.
3. **Hydrogen control** run at the same voltage, current and pressure, at least
   as long. It has the same X-rays and electrical noise and no D-D neutrons.

```sh
python3 -m fusor_host report run-a.jsonl:d2 run-b.jsonl:h2 --min-kv 28 --png run.png
```

The verdict is **MEASURED** only if all of these hold:

- the times above, and at least 10 signal counts;
- deuterium at least 5 sigma above background and above the hydrogen control;
- the control not above background at 3 sigma;
- the control's mean voltage within 5 %, current and pressure within 10 % of
  the deuterium run's, and both runs steady within those same limits;
- counts scattering no more than Poisson allows.

Report one operating voltage at a time: two setpoints or a voltage scan in one
report count as unsteady.

**CANDIDATE** means 3 sigma above background with something missing;
**NOT_DETECTED** means less. Background is any time with HV off. The first 2 s
of each window, 1 s around each arc and gaps in the telemetry are left out.

Fix `--min-kv` before looking at the counts, and take the background, the
deuterium and the control runs on the same day in the same setup. The gas label
is the operator's word: nothing on the machine can tell which bottle is open.
A `:d2` or `:h2` that contradicts the log, or a log given twice, is an error.
The logged kV is the multiplier top; the cathode is lower by the current times
the 98.7 kOhm ballast (about 2 kV at 20 mA).

A He-3 count alone can be faked by interference. Confirm a first result with a
bubble detector too.

## Calibrate

HV monitor: during bring-up (`../BUILD.md` step 5), set `HV_MON_CAL_PERMILLE`
in `firmware/main/hal_pins.h` to probe kV / (DMM volts on HV_MON x 20) x 1000 (1020 as
designed; 1000 to 1025), then rebuild and flash. Use the meter reading, not the
displayed kV, which already has the stored factor in it. The other calibrations run on the computer:

```sh
# bubble detector: sensitivity is printed on the vial
# (--background-bubbles: same exposure with HV off; --seconds: the RUN only)
python3 -m fusor_host bubble --bubbles 12 --sensitivity 33 --distance-cm 15 --seconds 600 \
    --run-log run-a.jsonl

# He-3 tube bias: CSV of volts,counts,seconds with a source in place
python3 -m fusor_host calib plateau plateau.csv

# counts per source neutron: the runs must pass as MEASURED; the hydrogen control
# rate is what gets subtracted
python3 -m fusor_host calib efficiency --run-log run-a.jsonl run-b.jsonl:h2 \
    --geometry "tube 20 cm from centre, 5 cm HDPE"
```

With a calibrated source instead, give `--source-log`, `--background-log`,
`--source-rate` and `--source-err`. A calibration uncertain by more than 50 % is
refused, as is a bubble reading that was not exposed beside the named log for
the time it counts. Entries go to `calibration.jsonl`; `report`
uses it to turn count rate into neutrons per second. A bubble reading assumes a
point source and carries a large error (20 % sensitivity plus counting).

## The telemetry record

One JSON object per line, every 100 ms:

`t` (ms), `kv`, `ma` (both `null` while the readings are invalid: loop open,
or closed less than 500 ms; the host shows "reading invalid", never 0 kV),
`p1`, `p2` (mTorr; `null` if unreadable), `n_cps`,
`gm_cps`, `n_tot`, `gm_tot`, `state`, `set_kv`, `target_kv`, `p_sp`, `valve`
(0-1), `il` (1 = loop closed), `arcs`, `pump`, `hv`, `armed`, `warn`, `fault`.

Commands are one JSON object per line, for example
`{"cmd":"start","kv":30,"ma":10,"mtorr":10}`; each is answered with
`{"reply":"start","ok":true}` or an `err` (an accepted `ping` is not answered).
