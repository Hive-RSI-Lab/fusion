# Fusor F1 safety logic (firmware and host)

Every behaviour in the software that touches high voltage or safety is listed
here. The values are compiled in from
`firmware/components/fusor_core/include/fc_config.h`; change the two together.

**The firmware is not a safety system.** The hardware protects people: the
interlock loop (door, key, E-stop, oil temperature, vacuum), which drops K1, the
mains contactor and the spring-closed dump with no microcontroller in the path
(`../pcb/HV-DESIGN.md`). The firmware can only ask for HV and take that request
away. It cannot hold HV on against an open loop. Nothing below replaces
`../safety.md`: shielding, distance, the radiation survey or the procedures.

This code has run only on the host, in the plant simulation and in the emulator.
It has not yet driven real hardware.

## 1. What stands between the software and HV

| Layer | Acts on | Needs the MCU |
|---|---|---|
| Interlock loop, E-stop, key | K1, mains contactor, dump to earth | no |
| K1 contact in the HV_ENABLE opto loop | inverter enable | no |
| HV_ENABLE = GPIO7 AND watchdog monostable (about 100 ms) | inverter enable | only to stay on |
| Inverter OVP 44 kV (48 kV only after the lead wrap and a new survey), over-current 28 mA, bridge over-current, load-compensated bus over-voltage (V_bus above 31.46 V + 0.278 V/mA × I_out), all latched | inverter | no |
| Bleeders, time constant 2.7 s | stored charge | no |
| HV-ON beacon, driven from the enable gate and HV_MON | warning light | no |
| Pre-ramp sounder (HV_WARN) | warning sound | **yes** |
| Everything in this file | HV_ENABLE, setpoints, valve | yes |

## 2. Who may command

| Command | USB (the operator) | TCP (Wi-Fi) |
|---|---|---|
| `stop`, `off` | yes | yes |
| `ping` | yes, counts as heartbeat | yes, **not** a heartbeat |
| `pump`, `arm`, `start`, `set`, `reset` | yes | refused |

- The TCP port has no authentication, so it can only watch and make things safe.
  Wi-Fi is off unless an SSID is set in `menuconfig`.
- No command changes a limit, clears an arc ceiling inside a run, or skips a
  state.
- An operator at 3 m or more therefore uses a USB cable (up to 5 m passive
  USB 2.0, preferably through a USB isolator), not the Wi-Fi console.
- Command lines are parsed strictly: unknown, repeated or misplaced keys, bad
  numbers and lines over 200 bytes are refused.

## 3. States

```
SAFE --pump on--> PUMPDOWN <--> READY --arm, start--> HV_RAMP <--> RUN
  ^                  ^                                   |          |
  |                  +------- stop / max run time -------+----------+
  +-- off (any state but FAULT)            any trip --> FAULT --reset--> PUMPDOWN or SAFE
```

- **READY**: P1 <= 100 mTorr and P2 <= 2 mTorr held for 5 s. It drops back to
  PUMPDOWN if either exceeds twice its limit.
- **arm**: needs READY and a closed loop. It lapses after 10 s, when the loop
  opens or when READY is lost.
- **start**: needs READY, armed, loop closed, FAULT line inactive, both gauges
  good, a GM pulse in the last 60 s, `kv` from 5 to 40, `ma` above 0 and up to
  20, `mtorr` from 3 to 25. A `stop` disarms, so every run needs a new `arm`.
- **Pre-ramp warning**: HV_WARN goes on at `start` and HV_ENABLE stays off for
  at least 10 s. It goes off when HV is enabled.
- **HV enable** then needs all of: 10 s elapsed, pressure within 20 % of the
  setpoint for 2 s, HV_MON below 2 kV, FAULT line clear. If the gas does not
  arrive within 60 s: fault `gas_feed`.
- **Ramp**: each enable starts with one step to 2 kV (so a dead HV_MON shows at
  once), then 1 kV/s up, 5 kV/s down. A `set` to a higher value goes back to
  HV_RAMP and is rate limited the same way.
- **Run time**: 600 s after `start`, HV is dropped (to PUMPDOWN, not a fault).

## 4. Limits

| Limit | Value |
|---|---|
| Highest voltage setpoint | 40 kV (a config change cannot raise it above 42, 1 kV under the trip) |
| Highest current limit | 20 mA, default 10 mA |
| Over-voltage trip | 43 kV for 10 ms: the hardware OVP (`hw_ovp_kv`, 44) less a 1 kV margin, so it moves to 47 kV if the OVP moves to 48 |
| Over-current trip | 25 mA for 50 ms |
| Voltage above setpoint | more than 8 kV over, for 2 s |

## 5. Arcs

Detection runs while HV is enabled. Any one of:

1. the inverter's FAULT line goes low (latched by an edge interrupt, so short
   pulses are not missed);
2. HV_MON falls more than 5 kV **and** more than 30 % below its recent maximum,
   when that maximum is above 8 kV;
3. I_MON steps up more than 8 mA;
4. I_MON reaches 24 mA.

Response:

- HV_ENABLE off and setpoints to zero in the same control tick.
- The voltage ceiling becomes the setpoint at the arc minus 2 kV. It only goes
  down during a run. A new `start` resets it to 40 kV.
- Retry after 2 s, once HV_MON is below 5 kV and the FAULT line is clear,
  ramping from the 2 kV first step at 1 kV/s. The warning sounder is not repeated: the
  operator has already armed and the area is already cleared.
- More than 3 arcs in 5 minutes, or a ceiling below 5 kV: fault `arc`.
- `reset` clears the arc history.

The retry needs the inverter's fault latch to **clear while HV_ENABLE is low**.
If it cleared only on the next rising edge, FAULT_n would stay low and every
latched arc would end in FAULT `inverter` after 1 s (safe, but no retry). With
that, a hardware over-current or OVP latch shows up here as an arc and is retried
at a lower ceiling, at most 3 times.

## 6. Trips

Every trip does the same thing: HV_ENABLE off, both setpoints 0, gas valve
closed, warning off, disarmed, state FAULT. The pump is left as it was. The
first cause is the one reported.

| Fault | Condition | Watched in |
|---|---|---|
| `loop` | control loop gap over 100 ms (2 s in the simulator build, which drives no pin) | HV states |
| `interlock` | loop open (also dropped by hardware) | HV states |
| `inverter` | FAULT line low for 1 s | all but FAULT |
| `overvolt` | section 4 | all but FAULT |
| `overcurrent` | section 4; an unreadable current counts as over | all but FAULT |
| `hv_stuck` | HV disabled but above 5 kV for 10 s | all but FAULT |
| `hv_monitor` | setpoint above 1 kV but HV_MON below 0.5 kV for 300 ms, or I_MON above 2 mA with HV_MON below 1 kV for 50 ms | HV enabled |
| `gauge` | P1 or P2 out of range or unreadable for 100 ms | PUMPDOWN, READY, HV |
| `gauge_disagree` | P2 below 1 mTorr while P1 above 500 mTorr for 2 s | PUMPDOWN, READY, HV |
| `pressure` | P2 above 40 or P1 above 100 mTorr for 100 ms | HV states |
| `gas_feed` | valve at its limit for 20 s, or for 5 s with P2 below 1 mTorr, or no gas 60 s after `start` | HV states |
| `xray` | GM rate above 50 cps over 2 s | all but FAULT, including SAFE |
| `gm_dead` | no GM pulse for 60 s | READY, HV |
| `host_lost` | no USB command for more than 3 s | HV states |
| `arc` | section 5 | HV |
| `reset` | the controller restarted abnormally | at boot |

"HV states" are HV_RAMP and RUN, including the warning and arc back-off.

One exception to `gauge`: in PUMPDOWN, P2 reading over range is normal at high
pressure and is ignored until P1 is good and below 50 mTorr (half the READY
limit).

`hv_stuck` waits 10 s because with no plasma the multiplier discharges only
through its bleeders: from 43 kV to 5 kV takes about 6 s.

**Reset** needs: state FAULT, FAULT line inactive, HV_MON below 5 kV, GM rate at
or below 50 cps. It goes to PUMPDOWN (pump on) or SAFE, never to HV. A new
`arm` and `start` are needed.

## 7. Failure of the controller itself

| Event | Result |
|---|---|
| Power-up | All outputs driven off before anything else starts; external pull-downs hold them until then |
| Control task hangs | Watchdog kicks stop, the monostable drops HV_ENABLE within about 100 ms; the task watchdog panics after 1 s |
| Panic, watchdog reset, brownout | Outputs off; boots into latched FAULT `reset` |
| USB unplugged or host program stops | `host_lost` after 3 s |
| ADC calibration missing | Boot halts with HV off |
| One ADC read fails | The value is treated as bad, never as zero |
| Gauge wire open | The pull-up drives the input over range: `gauge` |
| Interlock sense wire open | Reads "open" (fail-safe) |
| HV_MON wire open | `hv_monitor` |
| FAULT wire open | **Reads "no fault" (not fail-safe).** Arcs are still seen on HV_MON and I_MON; a wholly unplugged J_CTRL also removes HV_ENABLE |

## 8. Host software

- The heartbeat is sent only by the operator program's main loop, and only while
  telemetry is less than 2 s old. A frozen program or a dead link therefore
  ends in `host_lost`.
- On quit, Ctrl-C, end of input or closing the plot window it sends `stop`
  (USB and simulator links).
- A TCP link can only watch, `stop` and `off`.
- Nothing in the host can change a limit.

## 9. Not covered

- **One HV divider serves regulation, the HV_MON over-voltage latch and the
  firmware.** If it reads low, all three are wrong together. The independent
  backstop is the inverter's bus over-voltage latch (V_bus above 31.46 V +
  0.278 V/mA × I_out, its own divider and comparator, `../pcb/HV-DESIGN.md`
  s.3), which by design latches at about 43.4 kV ideal output (42.6 to 43.4 kV
  expected) at any load. If HV_MON reads low and I_MON reads high together,
  only the 35.2 V bus ceiling is left, 48.6 kV ideal. The bus-volt to kV ratio
  has to be measured at bring-up (`../BUILD.md` step 6). A wholly dead or
  unplugged HV_MON is caught 300 ms after HV is enabled (every enable, retries
  included, starts at a 2 kV setpoint so the monitor has to answer at once), or
  300 ms after it dies in a run. **In those 300 ms the analog loop may already be
  at full output.** If the bus latch fires first, on the 2 kV step, the firmware
  takes it as an arc with a ceiling under 5 kV and faults `arc` without a retry.
  A partial gain error is **not detected at all**: check HV_MON against a second
  meter at commissioning and after any metering repair, and never lift the OVP on
  the strength of this reading.
- A GM tube in a very heavy flux can fold back and count **less**, which would
  hide the trip. The interlocks, shielding and distance are the protection.
- The GM trip is a nearby-leak alarm, not dosimetry. It is not the survey
  required by `../safety.md`.
- A gauge that freezes at a plausible value is caught only through the valve
  running to its limit.
- There is no firmware test of the dump, the contactor or the bleeders. Test them
  by hand (below).
- The gauge curves and the 50 cps trip are placeholders until the parts exist.

## 10. Checks before first HV on real hardware

1. With no HV transformer drive: each interlock element drops K1, the dump
   closes and INTERLOCK_SENSE reads open.
2. Hold the ESP32 in reset, and separately lift the watchdog kick (GPIO11):
   HV_ENABLE is off in both cases.
3. Sounder and beacon work, and the sounder can be heard from the operator
   position and at the door.
4. Gauge readings against the gauge data sheets at atmosphere, rough vacuum and
   base pressure; unplug each and see `gauge`.
5. HV_MON and I_MON against an independent meter at low voltage. The HV_MON
   factor from the probe goes in `HV_MON_CAL_PERMILLE` (`hal_pins.h`; 1020 as
   designed, because HV_MON reads 2 % low). It corrects the reading and the
   setpoint, not the hardware latch, which trips at 2.159 V on HV_MON, that is
   43.2 kV times the factor (44.0 kV at 1020); so the build takes 1000 to 1025
   only, and a larger error is fixed in the divider or R_OVP. Then unplug
   HV_MON with the inverter on a current-limited bench supply and see that the
   output is removed (`hv_monitor`). With HV_MON connected, confirm it reads
   above 0.5 kV within 300 ms of every enable (the 2 kV first step); a slower
   supply ends each start in `hv_monitor`. Confirm too that the charging current
   of that step does not trip `arc` (it would be a fault with no retry; the
   plant model has no current down there, so only the bench can show it).
6. Set the GM trip from the tube bought and the measured background.
7. Low-voltage run: `stop`, `off`, pulled USB and an open door each remove HV.
8. Time the discharge to under 1 kV after `stop` and after the loop opens.
9. Setpoint polarity, before the transformer is connected: 10 % PWM duty on
   HV_SETPOINT must give 0.25 V at V_SP (not 2.25 V), and the same for I_LIMIT.
   An inverting buffer would turn "zero" into full output.
10. Trip the inverter's latch on the bench and see that FAULT_n goes high again
    while HV_ENABLE is still low.
11. Firmware over-voltage trip, HV off: feed HV_MON from a bench source and see
    `overvolt` above 43 kV (2.11 V with the factor at 1020). There is no build with this trip disabled,
    and no command or build setting can ask for more than 42 kV, so test the
    hardware latch with the controller unplugged: bench sources drive V_SP and the
    enable, and the probe is read on a meter.

## 11. Decisions

- Decided: limits are compile-time only; no command can change them.
- Decided: 40 kV software maximum, matching the no-survey ceiling in
  `../safety.md`; 50 kV hard cap.
- Decided: HV commands over USB only; TCP is watch, `stop` and `off`.
- Decided: 10 s audible warning before HV can be enabled; not repeated on an
  arc retry.
- Decided: the arc ceiling only goes down within a run.
- Decided: the pump keeps its state in FAULT.
- Decided: any abnormal restart latches a fault until the operator resets it.
- Decided: `hv_stuck` delay of 10 s, set by the bleeder time constant.
- Decided: firmware over-voltage trip 1 kV below the HV_MON OVP, so a slow
  over-voltage is reported by name before that latch (the gap is 1 kV at a
  factor of 1020 and 0.2 kV at 1000, where the latch may win). The bus latch (42.6 to
  43.4 kV) may act first; the firmware then sees FAULT_n and handles it as an
  arc. That is safe, but a 42 kV setpoint (the highest a config can give) sits
  close enough for nuisance trips.
- Decided: P2 over range is excused in PUMPDOWN only until P1 reads below
  50 mTorr.
