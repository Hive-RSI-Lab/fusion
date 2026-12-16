# probe-drv blocks

Spec: `../../../DESIGN.md` §4 (board table, hardware off-switch, pin map) and §5 (firmware limits),
`../../../safety.md` M6. Every value below is computed by hand (P2, updated at P4 to match kicad/gen/root.py) and checked by the P4 sims. Where this table and log/decided.jsonl disagree, the later decided line wins.

| Block | Parts | Function and numbers |
|---|---|---|
| 24 V in | J_PWR KF2EDGR-5.08-2P, F1 1.1 A PTC (1812L110), Q AO3401A reverse FET + BZT52C10, D SMBJ24A, 47 µF + 10 µF. Input window 23.3–25.2 V: below it +20 V sweep runs out of headroom, above it D2 (24 V standoff) starts to leak | +24V; V24_MON = 24 V × 10k/110k = 2.18 V → GPIO1 |
| 5 V | LMR16030 buck, 22 µH (Isat 7 A, above the 5.7 A current limit), SS36, FB 56.2k/10k | 0.75 V × 6.62 = 4.97 V (DAC VDD, REF5025 in, spectrometer header) |
| 3.3 V | LDL1117S33R from 5 V | ESP32, ADC, logic, OPA2388/OPA4388, comparator |
| −55 V | LM5164 inverting buck-boost from +24 V, 100 µH (Isat 3.5 A, above the 1.75 A current limit), FB 453k/10k (1.2 V × 46.3 = 55.6 V), RON 499k, ripple RA 270k / CA 10 nF 100 V (C18 sits at VNEG_RAW, so it needs the 100 V rating) / CB 100 nF, 2 × 2.2 µF 100 V; 47 µF 100 V electrolytic; 10 Ω + 2.2 µF post-filter; SS110 start-up clamps on VNEG_RAW and VNEG, SMBJ58A clamp | VNEG ≈ −55.6 V; IC sees VIN−GND = 79.6 V (100 V part). EN via MMBT3904 + MMBTA92 level shift from NEG_EN (100k pull-down: off at reset) |
| VNEG_MON | 10k from VREF, 270k 1206 to VNEG, 100 nF | 0.43 V at −55.6 V, 0.63 V at −50 V, 0.34 V at −58 V, 2.41 V when off → GPIO2 |
| 2.5 V ref | REF5025AIDGKR from 5 V | VREF: sweep offset, thresholds, VMID, VNEG_MON |
| VMID | VREF / 2 (10k/10k 0.1 %) into OPA4388 section A (follower) | 1.250 V, the ADC's N inputs (Kelvin to each divider bottom) |
| DAC | DAC80501ZDGSR (zero code at power-up), internal 2.5 V ref, 0–2.5 V | 10k series into the driver's +IN |
| Sweep driver | OPA455 (150 V, ±45 mA, E/D + flag) on +24 V / VNEG; Rf 200k, Rg 26.7k to GND, Ro 9.53k to VREF (0.1 %) | VDRV = 29.48·VDAC − 52.47: −52.5 to +21.2 V (firmware limits the span to −50..+20 V). 100k bleed VDRV→GND so a disabled output (160 kΩ) sits near 0 V |
| Driver enable | 74LVC1G08: DRV_EN AND HWTRIP → E/D (E/D Com = GND), 10k E/D pull-down; DRV_EN 100k pull-down | driver disabled at reset and while HWTRIP is low (floating E/D would mean enabled, so it is always driven) |
| Driver flag | OPA455 flag (open drain), 10k to 3.3 V | DRV_FLAG → GPIO7, low on over-temperature or current limit |
| Current limit | 2 × OPA2388 clamp integrators (HIGH vs 2.148 V and 0.352 V from VREF by 1k/5.1k/1k 0.1 %, 1 nF), BAS416 diodes into the driver's +IN | pulls the setpoint back when the shunt current passes ±9 mA |
| Shunt | 909 Ω 0.1 % 1206 (RT1206BRD07909RL, 250 mW) between VDRV and VSH | 0.909 V/mA; 91 mW (36 %) during a held 10 mA fault |
| Protection | R_PROT 1 kΩ 2 W pulse 2512 between VSH and PROBE and an anti-series TVS pair SMBJ26A (cathode at PROBE) + SMBJ58A (cathode at GND), PROBE→GND at the BNC jack. No GDT: the TVS pair holds the probe below 100 V, so a 230 V GDT could never fire | safety.md M6: clamps about +28..30 V and −65..−72 V |
| VSH buffer | second OPA455 as a follower (10k at +IN, E/D held on) | the INA149's 380 kΩ inputs would otherwise draw up to 160 µA through the shunt |
| Current amp | INA149 (±275 V CM) on +24 V/GND, REF = 12 V (CJ78L12, fed through 470 Ω with a BZT52C27 so a clamped surge on +24V stays under its 35 V limit) | INA_OUT = 12 V + 0.909 V/mA × I |
| HIGH | OPA4388 section B difference amp 100k/11k 0.1 % (gain 0.11) (INA_OUT on +IN, V12 on −IN) about VMID | HIGH = 1.25 + 0.09999 V/mA: 0.65–1.85 V at ±6 mA, ±12.0 mA at ±1.2 V → ADC CH0 |
| LOW | OPA4388 section C non-inverting ×101 (100k/1k) of HIGH about VMID, on 3.3 V (rails clamp it) | ±0.61 V at ±60 µA, ±118.8 µA at ±1.2 V → ADC CH1 |
| VPROBE | HV121WF1005T4E 10 MΩ 3 kV 2512 from PROBE over 120k 0.1 % to VMID (VPDIV); 1k to VPD_C with a BAV99 clamp to GND/+3V3 and 1 nF | VPDIV = 1.235 V + 0.011858·VPROBE: −58 V → 0.547 V, +28 V → 1.567 V. VPD_C → OPA4388 section D follower (VPD_BUF) → ADC CH2, and → the comparator |
| VDRV sense | 1 MΩ 1206 over 12k 0.1 % to VMID | → ADC CH3 (driver check) |
| HW off-switch | TLV7022 (dual, open drain) window on VPD_C: 0.565 V (about −57 V) and 1.544 V (about +26 V) from VREF by 37.4k/38.3k/22.1k; wire-AND to /SD of a 74LVC1G74 (100k pull-up, 100 nF: starts tripped) | latch D = GND, CLK = FAULT_CLR, /Q = HWTRIP → GPIO8 and the E/D AND |
| ADC | ADS131M04IPWR, 1.5k + 100 nF per input, CLKIN from GPIO17 (8.192 MHz LEDC) | CH0 HIGH, CH1 LOW, CH2 VPD_BUF, CH3 VDSNS; N inputs to VMID |
| Loop sense | J_LOOP B2B-XH-A {LOOP_IN, LOOP_RTN}, 6.8k 1206, EL357N(C) optocoupler with a reverse diode, 10k + 100 nF, 74LVC1G17 | taps the arm loop's return after the lid switch (glow-ctl's LOOP_RET) with no shared ground, ≥ 4 mm between the sides: 24 V → 3.4 mA in the LED, transistor saturated into 10k; LOOP_OK high only with the loop closed and powered, low if any part is open or unplugged |
| MCU | ESP32-S3-WROOM-1-N16R2 (C2913205, quad PSRAM: GPIO35-37 stay free), TYPE-C-31-M-12 + USBLC6-2, 22R series on D+/D− between the ESD array and the module (MCU_DP/MCU_DM, limits strike current into the ESP32's own diodes), 5.1k CC, EN/BOOT buttons | pin map as DESIGN §4 |
| LEDs | LED_STATUS (green), LED_FAULT (red), power LED D4 (green KT-0805G, on +3V3) | GPIO38/39 |
| Spectrometer | 2×5 header PZ254V-12-10P, not fitted in v1 | 5V, 3V3, GND×2, GPIO40 CLK, 41 ST, 42 EOS, 47 TRG, 48 spare, VIDEO → GPIO18 (ADC2_CH7, shared with the test header) |
| Test header | 1×6 PZ254V-11-06P | GPIO18, 21, 35, 36, 37, GND |
