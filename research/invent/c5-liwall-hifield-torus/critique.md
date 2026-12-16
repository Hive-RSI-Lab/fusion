# Critique: c5-liwall-hifield-torus (wall C5 refuter, round c1)

**Verdict: killed.** Corrected Q_eng **0.036** nominal (range **0.020 to 0.080**). Q_sci **1.72e-3** nominal
(2.5e-4 to 7.4e-3). The proposer claimed Q_eng 0.0429 (0.0238 to 0.0828) and Q_sci 3.64e-3 (2.51e-4 to 4.28e-2).

The proposer already labels this "fails" and shows that confinement is not the lever. That is correct: D-D
radiation caps Q_sci at 0.29 even at H = 1e4. This critique corrects the inputs and adds limits that make the
nominal machine unbuildable as specified, in addition to unproductive:
- The lithium H-factor is misread.
- Lower hybrid current drive is assumed far outside its database.
- The exhaust is three to eight times the ITER design limit.
- An inductive fallback needs a 15 T central solenoid.

Run: `.envs/sys/bin/python research/invent/c5-liwall-hifield-torus/refute.py` (about 3 s). It imports model.py
unchanged and reproduces 0.0238 / 0.0429 / 0.0828 first.

## Flaws and their effect on Q_eng (nominal, proposer 0.0429)

| # | Flaw | Q_eng with this flaw alone corrected | Q_sci |
|---|---|---|---|
| F1 | H98 1.5, not 2 | 0.0428 | 1.7e-3 |
| F2 | charged-product deposition 0.4, not 0.7 | 0.0429 | 3.6e-3 |
| F3 | current-drive wall plug 0.30, not 0.36 | 0.0358 | 3.6e-3 |
| – | η_th 0.08 (low end of the proposer's own range) | 0.0286 | 3.6e-3 |
| all | corrected nominal | 0.0358 | 1.7e-3 |

### F1. The lithium H-factor is misread

The README takes "H about 2 to 3" from TFTR lithium supershots (Mansfield et al. 1996, Phys. Plasmas 3, 1892) as
H98 = 2, with 4 [invented]. The TFTR figure is an enhancement over the L-mode scaling (ITER89-P) [from search
excerpts of the paper, not the full text; UNVERIFIED]. IPB98(y,2) is an H-mode scaling about twice L-mode
(ITER Physics Basis 1999, Nucl. Fusion 39, 2175), so TFTR's 2 to 3 × L-mode is H98 ≈ 1 to 1.5 [extrapolated].

LTX-β reports τ_E 2 to 4 times the scalings (OSTI report excerpt, UNVERIFIED). That is at:
- Te 0.3 to 0.4 keV
- ne ~ 1e19 m⁻³
- R 0.4 m, ohmic or low-power NBI

Here the extrapolation is to 1.3e21 m⁻³, 12 T and 39 MW. Corrected H98: 1.5 nominal, 1 to 2 range.

Effect: nil on Q_eng (0.0428) because the plant is on the heating-recycling floor. Q_sci halves.

### F2. Charged-product deposition

The 3.02 MeV proton has a poloidal gyroradius of 11.8 cm at B_p 2.13 T against a = 20 cm (14.1 cm at the
pessimistic point). First-orbit loss is a large fraction [extrapolated from the gyroradius ratio]. f_dep is
0.3 / 0.4 / 0.5, against the proposer's [invented] 0.5 / 0.7 / 0.9. Q_eng alone: 0.0429, no change.

### F3. Current-drive wall-plug efficiency

The proposer's figures are all [invented]:
- 0.36 nominal, 0.45 optimistic for LHCD.
- A CW klystron at 5 to 8 GHz is about 0.5.
- Transmission and coupling is about 0.7.
- The high-voltage supply is about 0.9.

That gives about 0.30 [extrapolated, UNVERIFIED vendor-class figures]. This is the only correction that moves
Q_eng, because Q_eng ≈ η_th·η_CD at the floor (0.12 × 0.30 = 0.036). Effect: 0.0429 → 0.0358.

### F4. Limits the 0-D model does not enforce (each one stops the nominal machine)

**Lower hybrid accessibility and propagation.**
- At ne 1.33e21 and 12 T the lower hybrid frequency is 3.9 GHz, so 2 f_LH = 7.7 GHz, at the 8 GHz source.
  The wave then damps on ions instead of driving current on electrons.
- The accessibility condition needs n∥ ≥ 2.2.
- LHCD has been demonstrated only up to about 1.5e20 m⁻³ (Alcator C-Mod and Tore Supra range, UNVERIFIED), and
  this point is nine times that.
- The γ = 0.3e20 A W⁻¹ m⁻² figure of merit is therefore [invented] at this density, not [extrapolated].

**Inductive fallback.** Without LHCD the current must be driven inductively and pulsed. Ramping 3 MA in R 0.6 m
needs 3.8 Wb (internal plus external inductance, Ejima term C_E 0.4). In the 0.20 m radius left inside the TF leg
and shield [invented build], that is a double-swing CS at 15.3 T (17.8 T at the optimistic point). Inside a 12 T
TF set at R 0.6 m, that is beyond any built CS.

**Exhaust.**
- P_sep/R = 63 MW/m nominal (43 optimistic, 120 pessimistic), against ITER's design point of about 15 to 20 MW/m
  (ITER Physics Basis 1999, UNVERIFIED).
- A lithium wall or capillary-porous lithium target is limited to roughly 10 MW/m² and a surface temperature of
  about 450 °C before evaporation raises Zeff and dilution [extrapolated; not modelled].
- The proposer's Zeff 1.1 is [invented] and would not survive this heat flux.

**D-D ceiling.** The proposer's own H scan gives Q_sci ≤ 0.29 at H = 1e4 and Q_eng ≤ 0.05. At 30 T, Q_sci is 0.36.
No confinement improvement can lift a 12 T, R 0.6 m D-D tokamak toward Q_eng 1.

## Corrected points

| Point | H98 | f_dep | η_CD | T (keV) | ne (m⁻³) | P_fus (kW) | P_abs (MW) | Q_sci | Q_eng | P_sep/R (MW/m) |
|---|---|---|---|---|---|---|---|---|---|---|
| low | 1.0 | 0.3 | 0.25 | 5 | 7.7e20 | 18.3 | 73.0 | 2.5e-4 | 0.0199 | 120 |
| nominal | 1.5 | 0.4 | 0.30 | 5 | 1.33e21 | 68.2 | 39.6 | 1.7e-3 | 0.0358 | 63 |
| high | 2.0 | 0.5 | 0.45 | 5 | 2.41e21 | 237 | 31.8 | 7.4e-3 | 0.0803 | 43 |
| fusion-off floor | – | – | – | – | – | 0 | – | 0 | 0.0357 | – |

The nominal Q_eng equals the fusion-off floor to three figures, so fusion contributes nothing measurable to it.

## Decisive uncertainty

None can change the label. The D-D Q_sci ceiling (below 0.3 at any confinement for this field and size) is set
by bremsstrahlung and synchrotron, which are [measured] physics. The remaining physics question, the H98 that
a lithium wall gives at reactor density, only moves Q_sci.

## Cheapest experiment

A desk re-analysis of published LTX-β confinement data: compute H98(y,2), not the multiplier over ohmic or
L-mode scalings, against line density. If H98 falls toward 1 as density rises toward the Greenwald limit, the
lithium boost does not carry to the 1e21 regime. No hardware is needed.

## Citations

- Used here, from search excerpts only (UNVERIFIED in full text): Mansfield et al. 1996 (TFTR Li, enhancement
  over L-mode); LTX-β τ_E 2 to 4 times the scalings (OSTI excerpt).
- Standard, [measured]: IPB98(y,2) and the L-mode/H-mode ratio (ITER Physics Basis 1999); LH dispersion
  (refute.py `lh_checks`, standard cold-plasma formulas).
- UNVERIFIED: LHCD density range, ITER P_sep/R, lithium target heat-flux limit.
