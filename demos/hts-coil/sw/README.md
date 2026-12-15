# hts-coil firmware and host software

The controller firmware (ESP32-S3, ESP-IDF v5.5.6) and the operator program
(Python) for the hts-coil demo. The design, including every limit the firmware
enforces, is in [../DESIGN.md](../DESIGN.md) sections 4 and 5. Hazards are in
[../safety.md](../safety.md): **read it before building hardware.**

State: tested on the host, against a plant model and in the ESP32-S3 emulator.
It has not run on real hardware.

| Folder | What |
|---|---|
| `firmware/components/hts_core/` | state machine, quench detection, tests, protocol; plain C |
| `firmware/components/hts_plant/` | model of the coil, the shunts, the latch and the comparators |
| `firmware/main/` | ESP32-S3 pins, ADCs, DAC, USB |
| `firmware/test/host/` | unit tests against the plant model |
| `sim/` | the same controller and plant as a desktop program |
| `host/` | operator program, run logs, Ic/n/τ/L fits, CSV export, tests |

## Try it with no hardware

```sh
make -C sim
cd host
python3 -m hts_host run exec:../sim/build-host/hts_sim
```

Type `!reset` (the board's RESET button), then `arm`, `ramp 20`; wait until the
records show the state `HOLD`, then `staircase 2 34` and `stop`. Then `quit`, which ramps to zero before it leaves. Then:

```sh
python3 -m hts_host report run-*.jsonl     # Ic, n, τ, L, k
python3 -m hts_host export run-*.jsonl     # CSV files for a spreadsheet
python3 -m hts_host coil                   # the coil table in DESIGN.md §1
```

`exec:../sim/build-host/hts_sim --ni 1` simulates the no-insulation coil. Lines
starting with `!` change the plant: `!ic 40`, `!n 20`, `!loop_open 1`,
`!out_of_bath 1`, `!adc_dead 1`, `!hang 1` and more (the list is at the top of
`sim/hts_sim.c`). Run the sim at real speed when the host drives it: the host
pings once a second by the wall clock, and the board trips (`host_lost`) after
3 s of board time without a command, so `--speed 10` trips.

## Test

```sh
export PATH=$HOME/modules/bin:$PATH     # the fw module
fw host-test firmware                   # controller unit tests
(cd host && python3 -m unittest discover -s tests -t .)   # host program tests
fw build firmware --qemu
fw qemu firmware --scenario all         # four whole runs in the emulator
```

The host tests need only Python 3.10 or later and a C compiler for the sim.

## Build and flash

`fw setup firmware` installs ESP-IDF v5.5.6. With an ESP-IDF 5.5 environment of
your own, `idf.py set-target esp32s3 build flash` in `firmware/` does the same.

```sh
fw build firmware
fw flash firmware --port /dev/ttyACM0
```

- Plug into the board's **built-in USB** port (USB Serial/JTAG). It carries the
  protocol; the boot log is on UART0.
- There is no Wi-Fi: a run is watched and stopped from the computer on the cable.
- To run the firmware on a bare dev board with the plant model, turn on
  "HTS coil controller" → `HTS_SIM` with `fw idf firmware -- menuconfig` and
  connect through the UART port. No pin is driven. **Turn it off again before
  the board goes on the coil.**
- Check the pin map in `firmware/main/hal_pins.h` against DESIGN.md §3.3.

## Run

Needs Python 3.10 or later; `pyserial` for a serial link. From `host/`:

```sh
python3 -m hts_host run /dev/ttyACM0       # COM5 on Windows
```

Press RESET on the board before `arm`. Type `help` for the commands. Each run
is logged to `run-DATE-TIME.jsonl` (or `--log FILE`); `note TEXT` adds a line
to it.

| Type | Effect |
|---|---|
| `arm`, `disarm` | close or open the current loop (disarm needs setpoint 0) |
| `set A`, `ramp A [A/S]` | move the setpoint; at most 20 A/s |
| `stop` | end any test and ramp to zero |
| `trip` | trip the latch now: the coil dumps through the diode |
| `reset` | after a trip, once the current is under 1 A; then press RESET |
| `staircase STEP TOP [MS]` | V-I curve: stop at 1.5 × the criterion or at TOP |
| `step A [MS]` | one step, field logged at 1 kHz, for the NI delay τ |
| `heater MS` | heater pulse while holding a current (a quench test) |
| `cal` | ramp to 10 A and back: L and k |
| `cal tau MS`, `cal l UH`, `cal k K` | set them by hand |
| `quit` | ramp to zero, then leave |

The host pings the board every second, but only while records are arriving.
If the cable is pulled, or the program is killed, the board stops hearing it
and dumps the coil after 3 s. That is meant: nobody is watching.

**NI coil, in this order:** `step 15` from a hold at 10 A; in a second
terminal `python3 -m hts_host report run-*.jsonl` for τ; back in `run`,
`cal tau τ`, `stop` (`cal` runs only from zero current), then `cal`. Without τ the board measures L about 15 % low. The
report says so when it sees it.
