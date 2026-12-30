#!/usr/bin/env python3
"""Writes the averaged outer-loop decks loop_*.cir (run: python3 gen_loop.py, then pcb-flow sim_run --dir .).
One shared model, three cases. Averaged: no switching; the LM5116 is its real FB network, its error amp
(Rc 180k / Cc 2.2n / Chf 100p) and a current-mode modulator; the bridge + transformer + 3-stage CW is a
Thevenin source fitted to sim/cw (52.23 kV at 20.09 mA from a 42.1 V bus, 59.82 kV at 2.38 mA from 44 V):
1375 V per bus volt behind 282 kohm, one-directional (diodes), 10.2 nF output capacitance (conservative).
HV_MON reads 2 % low (sim/tia: 2.938 V at 60 kV, from the leak into hv-metering's R31 100k), so it is
0.9794 x V/20000 here; hv_kv measures are TRUE kV (node b3). The fault latch is in every deck: the HV OVP
(R_OVP 3.48k, HV_MON > 2.154 V) and the load-compensated bus OVP (R_BUSOVP 158k / 11k vs BOVP_TH from
REF 22.1k and I_MON 100k, 10n) set it; while set, SHUT is high (buck held off, bridge stopped).
Cases: the original four, steady 40 kV at 0, 10, 20 mA (must not trip), HV_MON stuck at 0 V (must trip),
and the plasma dropping out at 20 mA (trips, fail safe)."""
from pathlib import Path

HEAD = r"""* hv-inverter averaged outer kV/mA loop: {title}
* {desc}
* Positive-voltage model: HV and currents are magnitudes (the real output is negative).
.param gbw=1meg
.subckt opa inp inn out vcc vee
* TLV9062-class rail-to-rail op amp (GBW lowered to 1 MHz for run time; loop crossover is about 5 Hz)
G1 0 n1 inp inn 1m
R1 n1 0 100meg
C1 n1 0 {{1m/(6.2832*gbw)}}
Dh n1 vcc DCL
Dl vee n1 DCL
* output limited exactly to the rails (the soft clamp diodes alone let it sit 40 mV outside)
B1 o2 0 V='min(max(v(n1),v(vee)),v(vcc))'
Ro o2 out 20
.model DCL D(IS=1e-14 N=0.05)
.ends
.model BAT54 D(IS=2e-7 N=1.05 RS=2 CJO=10p BV=30)
.model SWR SW(VT=2.5 VH=0.1 RON=10 ROFF=1g)
V5 v5 0 5
Vref ref 0 2.495
* setpoints, already filtered (firmware sets the PWM before HV_ENABLE)
Vsp vsp 0 {vsp}
Visp isp 0 {isp}
* HV_EN low (SHUT high) until HV_ENABLE at 10 ms; SHUT = NOT(HV_EN) OR fault latch
Vshut shut0 0 PWL(0 5 10m 5 10.01m 0)
Bshut shut 0 V='max(v(shut0),{latch}*max(v(lat_bus),v(lat_ovp)))'
* bridge runs only while SHUT is low (SG3525 SHUT pin)
Bbr br 0 V='1-0.5*(1+tanh((v(shut)-2.5)*20))'
* ---- fault latch flags (74LVC1G74 stand-ins): set when a comparator trips and then hold themselves (Q fed back), cleared only by HV_EN low ----
* bus OVP: U15B, BUSDIV (158k/11k) vs BOVP_TH = (100k x REF + 22.1k x I_MON)/122.1k
R_BUSOVP bus busdiv 158k
Rbd busdiv 0 11k
Cbd busdiv 0 10n
Rbt1 ref bovp_th 22.1k
Rbt2 imon bovp_th 100k
Cbt bovp_th 0 10n
Blb 0 lat_bus I='2m*0.5*(1+tanh(max((v(busdiv)-v(bovp_th))*2000,(v(lat_bus)-2.5)*20)))'
Clb lat_bus 0 1n
Dlb lat_bus v5 DCLG
Rlb lat_bus 0 1g
* HV OVP: U15A, HV_MON vs REF x 22k/(22k + R_OVP 3.48k)
R_OVP ref ovpth 3.48k
Rov2 ovpth 0 22k
Blo 0 lat_ovp I='2m*0.5*(1+tanh(max((v(hvmon)-v(ovpth))*2000,(v(lat_ovp)-2.5)*20)))'
Clo lat_ovp 0 1n
Dlo lat_ovp v5 DCLG
Rlo lat_ovp 0 1g
.model DCLG D(IS=1e-14 N=0.05)
* ---- kV integrator: + = V_SP, - = HV_MON via 100k, 330 nF from N to - ----
XUk vsp xk ok v5 0 opa
Rk hvmon xk 100k
Ck n xk 330n
Sk n xk shut 0 SWR
Dk n ok BAT54
* ---- mA integrator: + = I_SP, - = I_MON via 75k, 330 nF from N to - ----
XUi isp xi oi v5 0 opa
Ri imon xi 75k
Ci n xi 330n
Si n xi shut 0 SWR
Di n oi BAT54
* 4.7k pull-up so that, with both integrators at the rail, N reaches 4.89 V and Vc bottoms at 0 V (10k only gave N 4.78, Vc 0.09 V, bus 34.2 V)
Rpn v5 n 4.7k
* ---- Vc stage: inverting, + = REF: Vc = 2.495 x 2.346 - 1.21 N ----
XUc ref xc vc v5 0 opa
Rin n xc 100k
Rfb xc vc 121k
Ro xc 0 887k
* ---- LM5116 FB network: R1 100k bus-FB, R_CEIL 6.98k FB-GND, R3 7.32k FB-Vc ----
R1 bus fb 100k
R_CEIL fb 0 6.98k
R3 vc fb 7.32k
* soft start 10 uA into 100 nF, held low by SHUT; error amp reference = min(SS, 1.215 V)
Iss 0 ss 10u
Css ss 0 100n
Sss ss 0 shut 0 SWR
Bvr vr 0 V='min(v(ss),1.215)'
XUe vr fb comp v5 0 opa
Rc comp cz 180k
Cc cz fb 2.2n
Chf comp fb 100p
Scomp comp 0 shut 0 SWR
* current-mode modulator: CS gain 10 on RS 2 mohm (R34) -> 50 A per volt above 1.0 V; diode emulation (no reverse);
* the 33.8 A clamp stands in for the cycle-by-cycle limit at its MINIMUM (36.2 A peak less half the 4.8 A ripple,
* VCS(TH) 94 mV, with CRAMP 2.2n / RRAMP 121k); max duty 90 % of 48 V caps the bus at 43.2 V
Bil 0 ilr I='max(min((v(comp)-1.0)*50,33.8),0)*(1-0.5*(1+tanh((v(bus)-43.2)*20)))'
Ril ilr 0 1
Cil ilr 0 8u
Bl 0 bus I='v(ilr)'
* bus bank: C42-C44 3x470u + C82-C87 6x100u polymer + 4x2.2u = 2.02 mF; R75+R76 bleeder 9.4k (tau 19 s)
Cbus bus 0 2.02m
Rbleed bus 0 9.4k
Resr bus 0 1meg
* ---- bridge + transformer + CW as a one-directional Thevenin source ----
Bcw 0 b3 I='v(br)*max((1375*v(bus)-v(b3))/282k,0)'
Bbus bus 0 I='v(br)*1375*max((1375*v(bus)-v(b3))/282k,0)/0.93'
Cout b3 0 10.2n
* 3 Gohm hv-metering divider into the TIA (current = V/3G), TIA 150k||1n -> HV_MON = V/20000
Rdiv b3 0 3g
Bmon 0 tia I='v(b3)/3g'
Rtf tia 0 150k
Ctf tia 0 1n
* the TIA op amp drives HV_MON from a low impedance (100 ohm series); 0.9794: reads 2 % low (sim/tia)
{hvmon}
* load: ballast 98.7k + cathode
Vsi b3 b3a 0
Rbal b3a cath 98.7k
{load}
* I_MON: hv-metering shunt 100 ohm (30 mA -> 3 V) with a 1.6 kHz filter, buffered
Bim 0 imr I='i(Vsi)*100'
Rim imr 0 1
Rimf imr imf 10k
Cimf imf 0 10n
* buffered (spare TLV9062 half) so the 75k integrator input does not load the filter
Eimb imon 0 imf 0 1
.tran 20u {tstop} 0 100u
"""

HVMON_OK = "Ehm tiab 0 tia 0 0.9794\nRhm tiab hvmon 100"
OK = dict(latch=1, hvmon=HVMON_OK)
# no-trip check, added to every deck that must not trip: lowest margin of the bus OVP, in bus volts
NOTRIP_MEAS = """
.measure tran bovp_margin_v MIN par('(v(bovp_th)-v(busdiv))*169/11') from=10m to={tstop}
.measure tran latch_max MAX par('max(v(lat_bus),v(lat_ovp))') from=0 to={tstop}
"""
NOTRIP_BOUNDS = [
    ("bovp_margin_v", 1.0, None, "bus stays at least 1 V under the load-compensated bus OVP"),
    ("latch_max", None, 1.0, "no trip"),
]

def hold(ma, rcath):
    return dict(
        title=f"steady 40 kV at {ma} mA",
        desc=f"V_SP 2.0 V, I_SP 2.4 V (24 mA, so the mA loop does not limit), cathode {rcath} (+98.7k ballast) gives {ma} mA at 40 kV on HV_MON. Pass: settles, no trip of the bus OVP or the HV OVP.",
        vsp=2.0, isp=2.4, tstop="0.6", load=f"Rload cath 0 {rcath}", **OK,
        meas="""
.measure tran hv_final AVG v(hvmon) from=0.5 to=0.6
.measure tran hv_kv AVG par('v(b3)/1000') from=0.5 to=0.6
.measure tran im_final AVG v(imon) from=0.5 to=0.6
.measure tran bus_final AVG v(bus) from=0.5 to=0.6
.measure tran bovp_th_bus AVG par('v(bovp_th)*169/11') from=0.5 to=0.6
.measure tran hv_max MAX v(hvmon) from=10m to=0.6
.measure tran overshoot_pct param='(hv_max/hv_final-1)*100'
""" + NOTRIP_MEAS.format(tstop="0.6"),
        bounds=[
            ("hv_final", 1.98, 2.02, "holds V_SP 2.0 V (40.8 kV true: HV_MON reads 2 % low)"),
            ("im_final", ma/10 - 0.1, ma/10 + 0.1, f"{ma} mA"),
            ("overshoot_pct", None, 5.0, "no overshoot above setpoint by more than 5 %"),
        ] + NOTRIP_BOUNDS)

CASES = {
    "loop_cv_light": dict(
        title="constant-voltage step from HV_ENABLE, light load",
        desc="V_SP 2.0 V (40 kV), I_SP 2.0 V (20 mA), load 100 Mohm (0.4 mA). Pass: rises to 40 kV with under 5 % overshoot, bus under the 35.2 V ceiling, no trip.",
        vsp=2.0, isp=2.0, tstop="0.6", load="Rload cath 0 100meg", **OK,
        meas="""
.measure tran hv_final AVG v(hvmon) from=0.5 to=0.6
.measure tran hv_max MAX v(hvmon) from=10m to=0.6
.measure tran overshoot_pct param='(hv_max/hv_final-1)*100'
.measure tran sp_error_pct param='(hv_final/2.0-1)*100'
.measure tran t90 WHEN v(hvmon)=1.8 RISE=1
.measure tran t90_ms param='(t90-10m)*1000'
.measure tran bus_max MAX v(bus) from=10m to=0.6
.measure tran bus_final AVG v(bus) from=0.5 to=0.6
.measure tran hv_off_max MAX v(hvmon) from=0 to=10m
""" + NOTRIP_MEAS.format(tstop="0.6"),
        bounds=NOTRIP_BOUNDS + [
            ("hv_final", 1.98, 2.02, "settles to V_SP: 2.0 V = 40 kV"),
            ("overshoot_pct", None, 5.0, "no overshoot above setpoint by more than 5 %"),
            ("t90_ms", 20.0, 300.0, "smooth ramp, no step at enable"),
            ("bus_max", None, 35.3, "bus never above the R_CEIL ceiling (35.22 V)"),
            ("hv_off_max", None, 0.01, "nothing before HV_ENABLE"),
        ]),
    "loop_cv_heavy": dict(
        title="constant-voltage step from HV_ENABLE, heavy load",
        desc="V_SP 2.0 V (40 kV), I_SP 2.0 V (20 mA), cathode 2.4 Mohm (16 mA at 40 kV). Pass: under 5 % overshoot, current under the limit.",
        vsp=2.0, isp=2.0, tstop="0.6", load="Rload cath 0 2.4meg", **OK,
        meas="""
.measure tran hv_final AVG v(hvmon) from=0.5 to=0.6
.measure tran hv_max MAX v(hvmon) from=10m to=0.6
.measure tran overshoot_pct param='(hv_max/hv_final-1)*100'
.measure tran im_final AVG v(imon) from=0.5 to=0.6
.measure tran im_max MAX v(imon) from=10m to=0.6
.measure tran bus_max MAX v(bus) from=10m to=0.6
""" + NOTRIP_MEAS.format(tstop="0.6"),
        bounds=NOTRIP_BOUNDS + [
            ("hv_final", 1.98, 2.02, "settles to 40 kV"),
            ("overshoot_pct", None, 5.0, "no overshoot above setpoint by more than 5 %"),
            ("im_max", None, 2.0, "current stays under the 20 mA limit (I_SP 2.0 V)"),
            ("bus_max", None, 35.3, "bus under the ceiling"),
        ]),
    "loop_cc_strike": dict(
        title="current limit takes over when the plasma strikes",
        desc="V_SP 2.0 V (40 kV), I_SP 1.0 V (10 mA). Light load (100 Mohm) to 400 ms, then the plasma strikes (cathode 2.5 Mohm + 98.7k ballast). Pass: current settles to 10 mA +/- 5 %, peak below the 28 mA hard trip, kV falls back to what 10 mA gives.",
        vsp=2.0, isp=1.0, tstop="1.4", load="Rload cath 0 100meg\nRplasma cath pl 2.5meg\nSpl pl 0 strike 0 SWR\nVstrike strike 0 PWL(0 0 0.4 0 0.4001 5)", **OK,
        meas="""
.measure tran hv_pre AVG v(hvmon) from=0.3 to=0.4
.measure tran im_final AVG v(imon) from=1.2 to=1.4
.measure tran im_max MAX v(imon) from=0.4 to=1.4
.measure tran hv_final AVG v(hvmon) from=1.2 to=1.4
.measure tran im_over_pct param='(im_max/1.0-1)*100'
.measure tran t_settle WHEN v(imon)=1.05 FALL=LAST
.measure tran t_settle_ms param='(t_settle-0.4)*1000'
.measure tran bus_max MAX v(bus) from=10m to=1.4
""" + NOTRIP_MEAS.format(tstop="1.4"),
        bounds=NOTRIP_BOUNDS + [
            ("hv_pre", 1.98, 2.02, "before the strike, constant voltage at 40 kV"),
            ("im_final", 0.95, 1.05, "after the strike the mA loop holds 10 mA +/- 5 %"),
            ("im_max", None, 2.5, "strike transient stays below the 28 mA hard over-current trip (I_MON 2.8 V)"),
            ("hv_final", 1.20, 1.40, "kV falls to what 10 mA into 2.6 Mohm gives (26 kV + divider share; HV_MON reads 2 % low)"),
            ("t_settle_ms", None, 500.0, "current inside +5 % within 0.5 s of the strike"),
            ("bus_max", None, 35.3, "bus under the ceiling"),
        ]),
    "loop_ceiling": dict(
        title="setpoint above what the bus ceiling allows",
        desc="V_SP 2.9 V (58 kV, beyond reach), I_SP 2.0 V, light load, fault latch DISCONNECTED (double fault: both the HV OVP and the bus OVP dead). Pass: the kV integrator winds to its rail, the bus stops at the R_CEIL ceiling (35.2 V), HV about 48 kV true at no load, under the 50 kV feedthrough rating. With the latch connected, both OVPs would trip (bovp_margin_v negative, ovp margin negative).",
        vsp=2.9, isp=2.0, tstop="0.6", load="Rload cath 0 100meg", latch=0, hvmon=HVMON_OK,
        meas="""
.measure tran bus_final AVG v(bus) from=0.5 to=0.6
.measure tran bus_max MAX v(bus) from=10m to=0.6
.measure tran hv_final AVG v(hvmon) from=0.5 to=0.6
.measure tran n_final AVG v(n) from=0.5 to=0.6
.measure tran hv_kv AVG par('v(b3)/1000') from=0.5 to=0.6
.measure tran bovp_margin_final AVG par('(v(bovp_th)-v(busdiv))*169/11') from=0.5 to=0.6
""",
        bounds=[
            ("bus_final", 35.0, 35.4, "bus held at the R_CEIL ceiling (35.22 V by hand)"),
            ("bus_max", None, 35.4, "the ceiling holds with no overshoot"),
            ("hv_kv", 46.0, 49.0, "about 48 kV true at no load: the double-fault bound, under the 50 kV feedthrough rating"),
            ("bovp_margin_final", None, -1.0, "the bus OVP (31.5 V at light load) would trip well before the ceiling: it is the single-fault bound"),
        ]),
    "loop_hold_0ma": hold(0, "1t"),
    "loop_hold_10ma": hold(10, "3.9013meg"),
    "loop_hold_20ma": hold(20, "1.9013meg"),
    "loop_hvmon_fail": dict(
        title="HV_MON fails low (open divider string or dead TIA)",
        desc="HV_MON stuck at 0 V, V_SP 2.0 V, light load 100 Mohm. The kV integrator winds up and pushes the bus toward the 35.2 V ceiling (about 48 kV true). Pass: the load-compensated bus OVP latches first, near 31.5 V, and HV peaks under the 44 kV hardware limit.",
        vsp=2.0, isp=2.0, tstop="0.6", load="Rload cath 0 100meg", latch=1, hvmon="Rhm hvmon 0 100",
        meas="""
.measure tran t_trip WHEN v(lat_bus)=2.5 RISE=1
.measure tran t_trip_ms param='(t_trip-10m)*1000'
.measure tran bus_at_trip FIND v(bus) WHEN v(lat_bus)=2.5 RISE=1
.measure tran bus_max MAX v(bus) from=10m to=0.6
.measure tran hv_kv_max MAX par('v(b3)/1000') from=10m to=0.6
.measure tran hv_kv_final AVG par('v(b3)/1000') from=0.5 to=0.6
.measure tran bridge_final AVG v(br) from=0.5 to=0.6
""",
        bounds=[
            ("t_trip_ms", None, 200.0, "the bus OVP latches"),
            ("bus_at_trip", 31.0, 32.2, "at about 31.5 V (I_MON near 0)"),
            ("hv_kv_max", None, 44.0, "HV never above the 44 kV hardware limit"),
            ("bridge_final", None, 0.01, "after the trip SHUT is high: bridge stopped, HV bleeds down through the divider and load"),
        ]),
    "loop_dropout": dict(
        title="plasma drops out at 20 mA",
        desc="V_SP 2.0 V, I_SP 2.4 V, 20 mA load (1.9013 Mohm + ballast) until 0.4 s, then the plasma goes out (only 100 Mohm left). The bus (about 33 V, 2.02 mF) cannot fall as fast as BOVP_TH (tau 0.18 ms after the 1.6 kHz I_MON filter), so the bus OVP latches: a fail-safe trip. Pass: it trips, and HV never exceeds 44 kV true.",
        vsp=2.0, isp=2.4, tstop="0.6", latch=1, hvmon=HVMON_OK,
        load="Rload cath 0 100meg\nRpl cath pl 1.9013meg\nSpl pl 0 plon 0 SWR\nVplon plon 0 PWL(0 5 0.4 5 0.4001 0)",
        meas="""
.measure tran bus_pre AVG v(bus) from=0.35 to=0.4
.measure tran im_pre AVG v(imon) from=0.35 to=0.4
.measure tran hv_kv_pre AVG par('v(b3)/1000') from=0.35 to=0.4
.measure tran latch_pre MAX par('max(v(lat_bus),v(lat_ovp))') from=0 to=0.4
.measure tran t_bus WHEN v(lat_bus)=2.5 RISE=1
.measure tran t_bus_ms param='(t_bus-0.4)*1000'
.measure tran ovp_max MAX v(lat_ovp) from=0.4 to=0.6
.measure tran hv_kv_max MAX par('v(b3)/1000') from=0.4 to=0.6
.measure tran hv_kv_final AVG par('v(b3)/1000') from=0.55 to=0.6
.measure tran bridge_final AVG v(br) from=0.55 to=0.6
.measure tran il_final AVG v(ilr) from=0.55 to=0.6
""",
        bounds=[
            ("latch_pre", None, 1.0, "no trip while running at 20 mA"),
            ("im_pre", 1.9, 2.1, "20 mA before the dropout"),
            ("t_bus_ms", 0.0, 5.0, "bus OVP latches within 5 ms of the dropout"),
            ("hv_kv_max", None, 44.0, "HV never above 44 kV true"),
            ("bridge_final", None, 0.01, "then the bridge is stopped (SHUT high; firmware must cycle HV_EN to restart)"),
            ("il_final", None, 0.1, "and the buck delivers nothing; the output bleeds down through the 3 Gohm divider and load"),
        ]),
}

import json
here = Path(__file__).resolve().parent
for name, c in CASES.items():
    deck = HEAD.format(**c) + c["meas"] + ".end\n"
    (here / f"{name}.cir").write_text(deck)
    b = []
    for m, lo, hi, msg in c["bounds"]:
        e = {"measure": m}
        if lo is not None: e["min"] = lo
        if hi is not None: e["max"] = hi
        e["severity"] = "error"; e["msg"] = msg
        b.append(e)
    (here / f"{name}.bounds.json").write_text(json.dumps(b, indent=1) + "\n")
print("wrote", ", ".join(CASES))
