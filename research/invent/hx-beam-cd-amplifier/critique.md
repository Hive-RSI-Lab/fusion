# Critique: hx-beam-cd-amplifier (HX, round r1)

Refuter checks are in `research/invent/hx-beam-cd-amplifier/refute.py`. It imports the proposer's `model.py` and leaves it unchanged. Run it from the repo root with `.envs/sys/bin/python research/invent/hx-beam-cd-amplifier/refute.py`.

**Verdict: killed.** My corrected Q_eng is **1.12** (range 0.78-1.52), against ARC V0's 1.84 on the same ledger and the 2.0 bar. The only lever that is really hybrid is the beam-target fusion credit, worth **+0.04-0.05**. Everything else is a bet on beam technology that rejected/w4.md row 2 (1.24-1.73) and rejected/hx.md row 11 (1.62 at β_N 2.59) already turned down.

The model reproduces its README: 0.888 / 1.818 / 2.273. The slowing-down integral, the Bosch-Hale σ_DT and the Stix critical energy check out. I found no energy double counting: the beam-target energy is new nuclear energy, and the beam power is returned as wall heat exactly once.

## Flaws and their effect on Q_eng

1. **β double standard (main structural flaw).** (refute.py [2])
   - The nominal case lets thermal plus fast β_N rise to 3.0 while keeping ARC's thermal pressure. If β_N 3.0 is really available, ARC itself would spend it on thermal plasma:
     - P_fus = 525 × (3.0/2.59)² = 704 MW;
     - Q_eng **2.23** on the same ledger.
   - The beam concept is then **0.82× ARC** at the same limit. At ARC's own 2.59 it is 0.88×, and at 2.70 it is 0.89×. The multiplier on ARC is below 1 at every limit.
   - The fast ions take pressure that ARC would hold as thermal plasma.
   - Effect: taking ARC's 2.59 as the fair limit costs the proposer's nominal 1.82 → 1.62. The README states this itself.

2. **The beam wall-plug efficiency η_NB = 0.45 is [invented].** (refute.py [3])
   - Measured or design-study values:
     - ITER 1 MeV system about 0.26 [extrapolated: Hemsworth et al. 2009 NF 49 045006];
     - EU-DEMO gas neutraliser 0.30 and plasma neutraliser 0.34 [extrapolated: Veronese et al. 2023, EU-DEMO NBI efficiency study].
   - With everything else at the proposer's nominal, Q_eng is 1.25 / 1.39 / 1.51 at these three values.
   - Citation slip: the README quotes "Siphore 0.64 projected (arXiv:1911.12210)". The Siphore paper (Simonin et al. 2015 NF 55 123020) states a target of "higher than 60 %". No beam has run through a photoneutraliser, so 0.64 is a design aim, not a projection from data.
   - Effect: -0.31 to -0.57 against the proposer's nominal.

3. **γ_NB = 0.30 is the top of the honest band, not its centre.** (refute.py [4])
   - Anchor: JT-60U N-NB at 360 keV gave γ = 0.155 (1e20 A/W/m²) at Te0 about 13 keV [measured: Oikawa et al., IAEA FEC 2000 EX8/3; the README cites NF 40 435 with Te0 about 14 keV, a minor slip that leaves the number right]. ITER 1 MeV projections are 0.2-0.3, and the codes differ by about 25 % [extrapolated: ITER Physics Basis 2007 NF 47 S285].
   - ARC-specific derating:
     - **Low aspect ratio.** A = 2.9. Trapped-electron back current (Start & Cordey 1980 form, as in IPB 1999 ch. 6 [extrapolated]) reduces (1-G) from 0.45 at r/a 0.3 to about 0.3 at r/a 0.5-0.65.
     - **Outboard deposition.** With a beam-stopping σ of about 5e-21 m² at 500 keV/amu [extrapolated, order of magnitude: Suzuki et al. 1998 PPCF 40 2097], the e-folding length is 1.3-1.5 m. About half the beam deposits at r/a > 0.5.
     - **Alfvénic beam.** A 1 MeV D beam travels at 9.8e6 m/s against an Alfvén speed of 1.18e7 m/s, so v_b/v_A = 0.83. That is well past the v_A/3 sideband, so the beam itself drives TAE/RSAE. On DIII-D, AE activity flattened the fast-ion profile and cut NBCD [measured: Heidbrink et al. 2007 PRL 99 245002].
   - Honest band: 0.20-0.30, centre 0.25 [extrapolated].
   - Effect: going from γ 0.30 to 0.25 at η 0.30 costs about -0.15 (1.39 → 1.24). At γ 0.20 the cost is about -0.32 (1.07).

4. **Current-profile mismatch, hidden by 0-D.** ARC's LHCD carries the far off-axis current (r/a about 0.7-0.85) that sets its reversed-shear q profile. NBCD deposits a broad mid-radius profile. Whether 2.89 MA of NBCD can rebuild ARC's equilibrium is not tested. If it cannot, a residual LH or helicon system is needed and part of ARC's H&CD electric returns. Effect: unquantified, and it can only lower Q_eng.

5. **Ducts (an omitted channel, small).**
   - 1 MeV beamlines need tangential ports between ARC's 18 TF coils, through the FLiBe tank. That costs blanket coverage; I raise dMn to 0.02 [invented] from the proposer's 0.01.
   - Duct neutron streaming adds 5-20 kW of coil heating [invented; ARC's whole-coil load is 14 kW]. At 70 W/W for a 20 K plant that is 0.35-1.4 MWe of cryo, which the proposer did not include.
   - Effect: about -0.02 to -0.05.

6. **The beam-target credit is real but not material.** Q_bt = 0.48 at 1 MeV, 16 keV gives +0.04 to +0.05 on Q_eng in every case. This is the only part of the concept that is a hybrid gain, and it is far smaller than the technology terms above.

## Corrected cases (refute.py [6])
| case | γ_NB | η_NB | β_N limit | dMn | Q_eng | without beam-target |
|---|---|---|---|---|---|---|
| low | 0.20 | 0.26 | 2.59 | 0.03 | **0.78** | 0.75 |
| corrected nominal | 0.25 | 0.30 | 2.70 | 0.02 | **1.12** | 1.08 |
| high | 0.30 | 0.34 | 3.00 | 0.01 | **1.52** | 1.47 |
| speculative photoneutraliser | 0.25 | 0.60 | 2.70 | 0.02 | 1.79 | 1.73 |

η_NB needed for Q_eng 2.0 with the other inputs at the corrected nominal:
- 0.92 at γ 0.20;
- 0.73 at γ 0.25;
- 0.60 at γ 0.30;
- 0.51 at γ 0.40.

Even a photoneutraliser at its >60 % target only matches ARC, and only if γ is at least 0.30.

## Decisive uncertainty
Beam wall-plug efficiency at 1 MeV. The concept needs η_NB ≥ 0.6 together with γ_NB ≥ 0.3 in a low-aspect-ratio plasma that has AE activity. No photoneutralised beam has run. Measured and design-class systems sit at 0.26-0.34.

## Cheapest experiment
A bench test of a photoneutraliser cavity on an existing negative-ion test stand. Measure neutralisation fraction against stored laser power, and the cavity's wall-plug cost, at relevant beam current density. This is a laboratory-scale optics and beam experiment; no tokamak is needed. If it cannot show above about 0.55 system efficiency, the concept is closed.

## Deeper simulation
None (killed).
