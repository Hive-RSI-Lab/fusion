# C4 (pulsed-power wall-plug efficiency): mechanisms that do not reach the bar

Bar: whole-plant Q_eng > 1 for a device about 1 m or smaller, built for D-D or aneutronic fuel.

Numbers come from `.envs/sys/bin/python research/invent/rejected/c4_compact_calcs.py` (about 1 s). D-D and D-T
reactivities are Bosch & Hale, Nucl. Fusion 32 (1992) 611, via research/invent/common/physics.py. The nominal
bench circuit (186.7 kJ bank, 37.5 kJ absorbed, 0.52 µH, 500 kA, 30 µs, 65.6 kW recirculating) is the one printed
by research/invent/c4-twin-bank-shuttle/model.py. Citations marked UNVERIFIED were given from memory and not
reopened this round.

**Both delivered mechanisms fail, and they fail for the same reason.**
- research/invent/c4-twin-bank-shuttle: Q_eng 0.061, on the fusion-off floor. The shuttle cuts the driver
  overhead from 4.0 to 0.37 J per J absorbed, and lowers the Q_sci bar from 54 to 14. The bench pinch delivers
  Q_sci 1.7e-7.
- research/invent/c4-adiabatic-spring: Q_eng 0.038. It returns the plasma's pdV work, a ×1.17 multiplier on
  fusion per joule of store loss.

The wall's general result: even a perfect pulsed driver with full recovery leaves a Q_sci bar of
1/(0.9 η_th) − 1 ≈ 10 at a bench ORC η_th of 0.10. A reversible driver turns pulsed gain into steady gain, which
for bench D-D with escaping charged products is capped at P_fus/P_brems = 1.68. **Wall-plug efficiency is not
the wall a bench device hits first.** Driver efficiency becomes the binding constraint only once Q_sci is above
about 10.

## Rejected mechanisms

| # | Mechanism | Calculation | Ruling-out number | Sources |
|---|---|---|---|---|
| R1 | Recycle the confining field (any pulsed magnetic scheme with field recovery) | Fusion energy per joule of field at β = 1: E_fus/E_field = p_fus t/(B²/2μ0) | D-D at 10 T, 10 keV, 10 µs: **1.33e-5**, so field recovery must be **0.9999988** to break even at η_th 0.1. At 25 T, 30 keV, 100 µs: 7.82e-4, recovery 0.99993. D-T reference: 3.10e-3 and 0.1270 at the same two points. Measured recovery is 0.6-0.98 (c4-twin-bank-shuttle scan). | Bosch-Hale; recovery from c4-twin-bank-shuttle model.py |
| R2 | Persistent superconducting bias field plus a pulsed copper trim | The pulsed driver supplies only (B_pk² − B_bias²)/2μ0, so the share saved is 1/C² at C = B_pk/B_bias | Saved 0.25 / 0.111 / 0.040 at C = 2 / 3 / 5, a Q_eng multiplier of **≤ 1.33**. A 4 K cryocooler for 5 W at about 1 kW/W adds 5 kW, 0.076 of the 65.6 kW recirc, against a saving of 0.111 of the driver. Net ≈ 1.0. | 4 K GM cooler class, about 1.5 W for about 7 kW electric (UNVERIFIED); [invented] 5 W heat leak |
| R3 | HTS inductive store with a solid-state SiC opening switch (bench, 500 kA) | Opening into 0.52 µH in 1 µs needs 260 kV: 361 series × 5000 parallel 1.2 kV / 10 mΩ / 100 A devices at 0.6 derating | R_on **722 µΩ**, which dissipates **180.5 MW** at 500 kA. The store's decay time through the switch is **2.8 ms**. Charging 250 kJ at 10 kW takes 25 s and burns **1504 MJ = 6017× the stored energy**. Holding needs a charge in ≪ 3 ms, a 100 MW-class supply, which is a capacitor bank again. Round-1 wall C2 killed the same idea at 2 MA. | SiC MOSFET datasheet class (UNVERIFIED); research/invent/SUMMARY.md |
| R4 | A better crowbarred driver (LTD, Marx, solid-state Marx) | Into an inductive pinch load the bank must hold E_stored/E_abs of the energy, and a crowbarred driver dumps all of it | Stored/absorbed **4.98**, so Q_eng is **0.0184** crowbarred (c4-twin-bank-shuttle). LTD transfer efficiencies of 0.7-0.8 are into matched resistive loads and do not apply to a pinch. At 1 Hz, gap life of 1e5 / 1e6 / 1e7 shots means **315 / 31.5 / 3.1** rebuilds per gap per year. | Mazarakis et al., Phys. Rev. ST Accel. Beams 12 (2009) 050401 (UNVERIFIED); spark-gap life class (UNVERIFIED) |
| R5 | Flywheel, compulsator or homopolar direct drive | A pinch needs πI/T_half = 52.4 kA/µs. A compulsator-class 1 ms rise gives 0.50 kA/µs, 105× too slow, so a store plus opening-switch compression stage is needed | With a compression stage of efficiency 0.3-0.5, the driver loss per J absorbed is **≥ 2.0-3.3 J**, against **1.365 J** for the capacitor shuttle. It is worse than the capacitor at every point. | Opening-switch transfer efficiency class (exploding wire, plasma opening switch) (UNVERIFIED) |
| R6 | Stirling or ORC on the bank and switch heat | Heat at about 330 K into 300 K: Carnot 0.091, practical 0.4 × Carnot | 0.036 of the nominal 11.76 kW gives 0.43 kW, so Q_eng rises by **+0.0065** | Carnot; 0.4-of-Carnot small-engine class [extrapolated] |
| R7 | Inductive direct conversion of D-D charged products back into the bank | The fusion-electric multiplier is (0.664 η_dc + 0.336 × 0.1)/0.1 | **3.66** at η_dc 0.5 and **5.65** at 0.8, against the nominal Q_sci gap of **8.3e7** | D-D branch energies; gap from c4-twin-bank-shuttle |
| R8 | Switchless, continuously ringing LC tank: the pinch re-forms every half-cycle with no switch at all | Tank loss per half-cycle is πE/Q_tank. The rep rate is 1/(2 T_half) = 16.7 kHz | At Q_tank 1e2 / 1e3, the tank loses **98 / 10 MW**, plus **625 MW** of plasma absorption into a 0.5 m device. For tank loss below E_fus per half-cycle, Q_tank must be **9.2e7**, against 1e2-1e3 for a copper tank. | circuit theory; [extrapolated] copper Q |
| R9 | Mechanical or liner rebound recovery | Liner rebound kinetic energy caught by pistons or flux coupling | research/novel/r2 RCL: recovery adds **0.02-0.15** to Q_eng, even at GJ liners. At bench scale the plasma's pdV return is ×1.05-1.33 (c4-adiabatic-spring). | research/novel/r2/focus-jets-ct/README.md |
| R10 | Battery direct drive, or a better charger | Replace the 0.90 charger | A charger at 0.95 / 0.97 gives a multiplier of **≤ 1.056 / 1.078**. A battery buffer adds a 0.90-0.95 round trip in series, so its multiplier is ≤ 1.0. | charger class [extrapolated] |
| R11 | kHz magnetic-pulse-compression micro plasma focus with energy reflux (lithography-source driver) | Plasma focus yield Y ≈ 1e8 (E/2.9 kJ)², from the 2.9 kJ UNU/ICTP focus | E_fus/E_bank **1.39e-10 / 1.39e-9 / 1.39e-8** at 10 J / 100 J / 1 kJ. With perfect reflux the bar is still about 10. | UNU/ICTP PFF yield (Lee, as cited in research/novel/r2) (UNVERIFIED); MPC with reflux, Cymer-type EUV/excimer drivers (UNVERIFIED) |
| R12 | Superconducting quench as the opening switch (self-crowbar store) | The quench turns the stored energy into tape heat by construction | Recovery fraction **0**, and a 0.1-1 s recovery time per shot | HTS fault-current-limiter class (UNVERIFIED) |

## What would change the verdict

On this wall, only a plasma with Q_sci above about 10 at bench scale. With one, the shuttle (recovery 0.92 at
3 mΩ) and a 0.97 charger would put the bar near 10-14 instead of 54-73, and the driver would be worth
engineering. No seed direction on this wall supplies that plasma gain.
