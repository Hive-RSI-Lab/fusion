# Critique: c1-held-resonant-beam (wall C1, refuter's report)

Run: `.envs/sys/bin/python research/invent/c1-held-resonant-beam/refute.py` (about 1 min). It imports the
proposer's `model.py` unchanged and adds corrections R1-R6. Every number below comes from that run.

**Verdict: killed.** Corrected nominal D-He3 is **Q_eng 0.021, Q_sci 0.053** (proposer: 0.173 / 0.105). With the
coils, the range over the three points and both build fuels is Q_eng 0.003-0.036 (Q_sci 0.002-0.212). Even with the
coils made free, the best case is Q_eng 0.54 (optimistic D-He3). Of that, 0.485 comes from the plant recycling its
own RF power with no fusion at all. At the corrected nominal point, fusion adds less than 0.001 to Q_eng.

## 0. Reproduction

The proposer's nominal D-He3 reproduces exactly: Q_eng 0.174, Q_sci 0.104, B 3.96 T, coil 3904 kW.

## 1. Flaws, each with its effect on Q_eng

In the table below, effects are at the nominal D-He3 point, with Q_sci re-optimised as the proposer does
(section 2b of the output). Each row turns on one correction; the proposer-physics row reads Q_eng 0.253 at
Q_sci 0.154 (no-fusion Q_eng 0.221).

| # | flaw | correction | Q_eng (Q_sci) with only this fix |
|---|---|---|---|
| A | **Recycling artefact (structural).** With P_site_ref 0 and the drive power partly recovered, the ledger rewards pushing RF power around a loop. If Q_eng is maximised directly on the proposer's own physics, the result is **0.356 at Q_sci 0.000**, above the proposer's own fusion point. A fusion-free recirculator scores higher than the fusion concept, so the 0.173 headline is mostly round-trip efficiency, not fusion. | Every row of `refute.py` prints the no-fusion Q_eng beside it. The fusion-attributable part is the difference. | proposer nominal: 0.253 vs 0.221 with no fusion, so fusion adds 0.032 |
| R1 | **k_sc invented and too small.** An RF bucket is Hamiltonian: it cancels mean drag, not diffusion (Liouville). Energy straggling out of a bucket of half-height h E_b and pitch scattering into the loss cone lose ions at full E_b. Derived: k_E = gamma_m/(lnL h^2) (Bohr straggling, Sigmund 2006, ch. 9), plus k_pitch = c_rf (m_t/m_b)/dtheta^2 (NRL Formulary 2019, nu_perp/nu_eps at x >> 1). | k_sc D-He3 3.78 / 2.23 / 0.89; **p-B11 18.4 / 12.2 / 5.1**, because pitch scattering on B-11 goes as m_t/m_b = 11 (proposer: 1.0 / 0.5 / 0.2 [invented]). | 0.316 (0.119). Q_eng rises only through artefact A (no-fusion 0.284). Q_sci falls 23 %. |
| R2 | **The target is treated as cold and as perfectly confined.** The beam's drag on target ions heats them. In a 0.6 m open (mirror-class, README) device they leave on tau_p = tau_ii log10 R_m (Post, Nucl. Fusion 27 (1987) 1579). Electrons leave ambipolarly, each carrying (phi/Te+1)Te, and each refuelled ion costs about 50 eV of ionisation. The target pressure also takes up beta. Self-consistent T_i is 91 keV for D-He3 and 459 keV for p-B11, so the target becomes a hot thermal plasma that burns beta and drags the beam less per unit pressure. The optimiser moves to n_b/n_t 3. | target T_i balance, ambipolar end loss with phi/Te 5/4/3 [extrapolated], n_t T_i added to beta | **0.119 (0.061)** |
| R3 | **A 1 m copper solenoid does not confine a mirror.** The proposer's coil is an ideal infinite solenoid (3904 kW). The exact finite 1.0 m coil already needs 4885 kW at the centre. A mirror with R_m 3 needs 12 T throats. The cheapest coil set from a small geometry search (0.5 m central coil plus two 0.3 m throat coils, 1.1 m overall, rho 2e-8, fill 0.8) costs 12.2 / **24.6** / 40.7 MW at R_m 2 / 3 / 4 and B 4 T, with throat current density 64-128 A/mm^2. The Fabry optimum (G 0.179, Montgomery 1969) gives about 8 MW per 12 T throat coil alone, so the search is within a factor of about 1.5 of ideal. | mirror coil set | **0.089 (0.154)** |
| R4 | **Converter efficiencies above the measured value.** The only measured end-loss plasma direct converter is TMX single-stage, 48 % net (Barr & Moir, Nucl. Technol./Fusion 3 (1983) 98) [measured]. The proposer's eta_i 0.4/0.6/0.8 sits above it at nominal and optimistic. No electron end-loss converter has ever been measured, yet the proposer's eta_e is 0.3/0.5/0.7. | eta_i 0.35/0.48/0.60; eta_e 0.10/0.30/0.48 [invented, capped at the measured ion figure] | 0.191 (0.154) |
| R5 | **Product first-orbit loss.** A 14.7 MeV proton has a gyroradius of 0.14 m at 4 T, comparable to a = 0.15 m. Products whose gyro-diameter exceeds the gap to the wall hit the side wall in their first orbit, so they become ORC heat (eta_th 0.1), not converter current. | wall fraction f_direct from the gyro geometry [extrapolated]; only 10 % of D-He3 product power reaches the end converter at nominal | 0.229 (0.154) |
| R6 | **Gas throughput / pumping** | 0.1 kW per mbar L/s [invented]. The self-consistent hot target confines for 78 ms, so throughput is only 0.55 mbar L/s. | 0.253: negligible |

With everything on (section 3 of the output), the results are:

| point | D-He3 Q_eng / Q_sci | p-B11 Q_eng / Q_sci | D-T ref Q_eng / Q_sci | D-He3 no-fusion Q_eng |
|---|---|---|---|---|
| pessimistic | 0.017 / 0.009 | 0.013 / 0.002 | 0.031 / 0.170 | 0.016 |
| **nominal** | **0.021 / 0.053** | 0.036 / 0.011 | 0.081 / 0.738 | 0.021 |
| optimistic | 0.018 / 0.212 | 0.003 / 0.040 | 0.084 / 1.862 | 0.016 |

The optimistic point scores lower than nominal because its 6 T field costs 93 MW of mirror coils. The nominal
D-He3 power list (kW) is: P_fus 73, beam ion drag 87, electron drag 531, scatter-out 213, external electron
heating 536, electron end loss 850, ionisation 301, coil 25 100, total recirculating 28 200, gross electric 599.

Coil-free ceiling (section 4, bench loads kept, all physics corrections): D-He3 0.082 / 0.257 / 0.536, with
no-fusion values 0.082 / 0.253 / 0.485. The structural bound is eta_rf x max(eta) x (1+Q_sci) = 0.14 / 0.32 /
0.68.

## 2. Other findings (not all in the numbers)

- **He-3 consumption is misquoted.** At P_fus 221 kW, D-He3 burns 32.5 mg of He-3 per day, not "micrograms per
  day" as the README says. That is about 12 g/yr at the proposer's own nominal point. World supply from tritium
  decay is of order 1 kg per year (US allocations of order 10^4 L STP; 1 L STP = 0.134 g) [extrapolated], and
  it is allocated to neutron detectors and cryogenics. It is a fuel bill,
  not a rounding error.
- **Beam-beam and thermal D-D side reactions are omitted.** With n_b/n_t 0.3-3, D-D among the beam deuterons and a
  91 keV thermal D target makes 2.45 MeV neutrons and tritium (which then burns D-T). The "aneutronic" D-He3 row
  is a few-percent-neutron row. This lowers Q_eng slightly, because neutron power goes only to the ORC, and it
  turns a bench build into a shielding problem.
- **Instabilities the 0-D model hides.** A sloshing/held beam with n_b ~ n_t in a simple mirror is the textbook
  case for the drift-cyclotron loss-cone (DCLC) and Alfven ion-cyclotron modes (Post 1987, sec. 5; 2XIIB and TMX
  history). A beam held in a narrow energy bucket is also a bump-on-tail in energy, which is a free-energy source
  for ion-cyclotron emission. Each of these broadens the bucket, raises k_sc, and is not modelled. All of them
  push Q_eng down.
- **Synchrotron fit used far outside its range.** Albajar et al. (Nucl. Fusion 41 (2001) 665) is fitted to tokamaks
  with R/a ~ 3 and Te of tens of keV. The proposer flags this as extrapolated. It does not decide anything here,
  because the optimiser keeps Te at 7-34 keV, where synchrotron is a small channel.
- **The ledger's plant fractions are double-counted** (README sec. 3). This is acknowledged, small, and goes
  against the proposer, so it is left as is.
- **Citations checked.** Barr & Moir 1983 (48 % TMX) holds, and it is the number that should set eta_i. The
  proposer's "Moir & Barr 1973 class" for 0.6-0.8 is a design projection, not a measurement. The Bosch-Hale and
  Rider brems references hold.

## 3. Corrected numbers

- Nominal: **Q_eng 0.021 (Q_sci 0.053)**, D-He3, with coils.
- Range with coils, build fuels: 0.003-0.036. p-B11 nominal is 0.036 / 0.011, and nearly all of that is the
  recirculation artefact (no-fusion 0.036).
- Coil-free upper bound: 0.54, of which fusion contributes 0.05.

## 4. Decisive uncertainty

The ion holding problem itself does not decide this. Two things do: (i) the confinement of the target and the
electrons in a 1 m open device (R2, which halves Q_sci), and (ii) the coil power of a field shape that confines
anything (R3, 25 MW). Neither can be fixed below about 1 m with copper. The decisive physics number for the class
is the bucket leak coefficient k_sc (R1): whether an RF bucket can restore pitch angle at a cost below about
1x P_bi. On p-B11 the theory gives 5-18, so the 3.3 ion-only Rider ratio drops below 0.3 before any electron cost.

## 5. Cheapest experiment

A round-trip converter test on a borrowed beamline would not kill or save this concept; the corrected Q_eng is
already 0.02. The cheapest experiment that measures the decisive physics number is a test-particle bucket-leak
measurement:

- Inject a 30-100 keV H+ beam into a small existing mirror or Penning-Malmberg trap with a weak RF bucket.
- Measure the out-of-bucket loss rate against the drag rate with an end-loss energy analyser.

It needs no fusion and no He-3, at about 20-50 kUSD on an existing machine. The prediction to falsify is a loss
rate of k_E + k_pitch of about 2 (D on He-3) to 12 (p on B-11) times P_bi/E_b.

## 6. Deeper simulation

None. The concept is killed. If someone revives it, the test would be a 2-D (v, pitch) bounce-averaged
Fokker-Planck code for the beam plus target in a mirror with an RF bucket term, to check R1 and R2 together.
