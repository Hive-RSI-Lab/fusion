# Doubts: probe-drv

What could make this board fail, each question answered by a check that re-runs (`hwde doubt run`; reference/doubt.md). Written by doubt.py: edit the ledger through it.

| Id | Domain | Question | State | Answer |
|---|---|---|---|---|
| lib.floating_controls | digital | Is any IC control pin (enable, reset, shutdown, mute, select, address, mode) left unconnected? | answered | 4 control pin(s) on 20 IC(s); 4 connected |
| lib.ground_ties | power | Is every ground net tied to the board's main ground? | disposed | /LOOP_RTN (3 pins) is not joined to GND by any 0 R, net tie, ferrite or jumper -- justified: LOOP_RTN is the interlock loop's return on the far side of the J4 optocoupler; it must not join GND (a3fae post 121521425a1e, item 1). The isolation is the design, kept at 4 mm or more at layout. |
| lib.polarized_caps | power | Does every polarised capacitor sit with its + pad on the higher rail? | answered | 2 polarised cap(s) |
| dac_span_vs_firmware | fw | Does the DAC span the firmware sets map the -50..+20 V setpoints onto the probe through the driver's gain network? | answered | worst setpoint error 0.004 V |
| dac_ref_headroom | analog | Does the DAC's 2.5 V reference fit the headroom its +5V supply allows with the REF-DIV setting the firmware writes? | answered | 2.465 V of reference headroom |
| i_high_scale_vs_firmware | fw | Does the firmware's HIGH-range full scale match the board's shunt, INA149 and U11B gain, so its 8 mA overcurrent trip can fire? | answered | scale within 0.01% |
| i_low_scale_vs_firmware | fw | Does the firmware's LOW-range full scale match the board's x159 stage on HIGH? | answered | scale within 0.02% |
| vprobe_scale_vs_firmware | fw | Does the firmware turn the VPROBE and VDRV channels into volts with the board's divider ratio and its VMID offset? | answered | ratio within 0.2 %, offset applied |
| vneg_mon_scale_vs_firmware | fw | Does the firmware's VNEG monitor ratio and offset match R20/R21 off VREF, so its -58/-50 V rail limits mean what they say? | answered | -0.00 V at the nominal rail |
| neg_snubber_power | thermal | Does the LM5164 switch-node RC snubber resistor dissipate within its power rating at the set switching frequency? | disposed | R12 burns 0.18 W against 0.25 W whenever the converter runs continuous (start-up, overload), and passes its rating from 129 mA of load; at idle it is 12 mW -- accepted: R12/C23 are DNP: fitted only if the switch node rings at bring-up. At this board's load (a few mA on VNEG) R12 burns 12 mW; continuous mode happens only at start-up or overload, briefly, and R12 at 0.18 W is still under its 0.25 W rating. |
| l2_isat_vs_ilim | power | Does the -55 V converter's inductor saturate below the LM5164 peak current limit? | answered | Isat +100% over the limit |
| l1_isat_vs_ilim | power | Does the +5 V buck's inductor saturate below the LMR16030 current limit? | answered | Isat +23% over the limit |
| gdt_tvs_coordination | safety | Does the probe's GDT spark over below what the TVS chain beside it clamps to, so a cathode arc goes to the GDT and not the TVS? | answered | no E1 on the board: no GDT to coordinate; the D8/D9 pair is the only surge part on /PROBE |
| drv_compliance | analog | Can the driver hold the probe at +20 V while it sources the 6 mA full-scale electron current through the 2 kOhm shunt and ballast? | answered | 0.8 V to spare |
| probe_fault_thermal | thermal | With the cathode's 10 mA pushed into the probe, do D9, R32 and R33 stay inside their ratings with no time limit? | answered | D10 30 C under its limit; resistors at 36% or less |
| vneg_fault_pulldown | safety | When the cathode pushes the probe below -55 V, does the current through R33/R32 and U7's clamp drag /VNEG past what the LM5164 and OPA455 survive? | answered | 5% at the tightest |
| v24_clamp_vs_ratings | power | Does every part on +24V survive the input TVS D2's clamp voltage? | answered | +6% at the tightest |
| tvs_standoff | power | Does each TVS stand off the highest steady voltage its node sees, so it neither conducts nor leaks into the measurement? | answered | +4% at the tightest |
| trip_latch_polarity | safety | Does the hardware trip latch drive the driver enable from the right Q pin, set on a window fault and clear on FAULT_CLR? | answered | all 12 links of the trip path read right |
| hw_trip_window | analog | Do the TLV7022 window thresholds sit outside the driver's swing and inside the TVS clamps, so a cathode fault trips and a sweep never does? | answered | tightest: high trip to the clamp, 1.6 V |
| low_range_floor | analog | Do the leakage and offset terms on the shunt's probe side stay below the 0.1 uA the LOW range must read? | answered | divider and offsets subtracted in firmware |
| ina149_input_range | analog | Does the INA149 stay inside its input common-mode range over the driver's whole swing on its single 24 V supply? | answered | 7.2 V at the tightest |
| current_clamp_polarity | safety | Do U12 and D11/D12 pull the driver input the right way: down on too much sourced current, up on too much sunk current? | answered | all 7 links read right |
| vneg_enable_levels | power | Does the LM5164's EN pin, which floats with /VNEG, get a valid on and off level at start-up and at -55.6 V? | answered | 2.3x the threshold at start-up, 86% at the top |

## Rail facts

- +24V = 24.0 V (README/DESIGN.md: 24 V input; the supply is the LRS-75-24 of ../../../glow-paschen/BOM.csv line 31)
- +3V3 = 3.3 V (LDL1117S33R fixed 3.3 V output)
- +5V = 4.965 V (LMR16030 SNVSAH9A p.5 VFB 0.750 V x (1+R5 56.2k/R6 10k))
- /V12 = 12.0 V (CJ78L12 fixed 12 V output)
- /VMID = 1.25 V (U11A follower of R22/R23 10k:10k from /VREF)
- /VNEG = -55.6 V (via R13 10R from /VNEG_RAW; LM5164 SNVSAU4D p.5 VREF 1.2 V x (1+453k/10k))
- /VNEG_RAW = -55.6 V (architecture/blocks.md: LM5164 FB 453k/10k, 1.2 V x 46.3)
- /VREF = 2.5 V (REF5025 2.5 V output on /VREF)
