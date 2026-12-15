# Critique: THz-mirror first wall (W1, r1)

Script: `research/invent/w1-thz-mirror-wall/refute.py` (imports the proposer's `model.py` and leaves it unchanged).
Run: `.envs/sys/bin/python research/invent/w1-thz-mirror-wall/refute.py`

**Verdict: speculative.** The corrected nominal is **Q_eng 1.87**, with a range of 1.84 to 1.92 (ARC 1.84, bar 2.0).
The mechanism is real, but its gain is about +0.03. It does not reach the bar on any consistent set of assumptions.
Reaching the bar from a baseline of R_w 0.8 needs R_eff ≥ 0.989, which is a bare metal wall with no holes.

The proposer's run reproduces: 1.843 / 1.952 / 2.085.

## Flaws and their effect on Q_eng

1. **The metal is not 0.99 at the operating point.** The proposer uses R_metal 0.990 nominal and 0.993 optimistic. The corrections:
   - W at 900 K (vessel temperature with FLiBe cooling) has ρ ≈ 2.9e-7 Ω m [measured, CRC Handbook, interpolated]. Hagen-Rubens absorptance averaged over harmonics 2-10 is 0.0085, with a skin depth of 0.31 µm.
   - Hemispherical absorptance is about 1.25 times normal absorptance (TM-polarisation rise; Siegel & Howell, *Thermal Radiation Heat Transfer*) [measured in the IR, extrapolated here].
   - Plasma-facing W roughens on the micron scale (He bubbles and fuzz: Kajita et al., NF 49 (2009) 095005; erosion and redeposition). That is ≫ 0.3 µm, so the Hammerstad-Jensen roughness factor (IEEE MTT-S Digest 1980, p. 407) saturates near 2 [measured at GHz, extrapolated to THz].
   - Transmutation (Re, Os) and displacement damage raise ρ by ×1.3-2 [invented; no fluence-resolved W resistivity at ARC dose was found].
   - Corrected R_metal is **0.975 nominal** (0.970-0.987). Alone, this takes R_eff from 0.960 to about 0.946.
2. **The divertor throat cannot be closed to THz and is black.**
   - A cut-off channel for 0.5-2.6 THz has to be narrower than λ/2 = 0.06-0.3 mm. A channel that narrow also closes the plasma and pumping path.
   - Behind the throat, a detached divertor plasma (n 1e21 m⁻³, T 3 eV [extrapolated, SOLPS class]) absorbs by inverse bremsstrahlung (ν_ei from the NRL formulary). The absorption coefficient α is 6.0, 1.5 and 0.4 m⁻¹ at 0.5, 1 and 2 THz, so a 1 m leg absorbs 95-100 % below 1 THz on two passes.
   - Two throats 0.10-0.20 m wide around R ≈ 3 m are 1.7-3.5 % of the 218 m² wall. ARC's double-null long-leg geometry is from Kuang et al., FED 137 (2018) 221 [extrapolated, not measured off CAD].
   - The LHCD grill adds 0.2-0.4 %. A THz mesh plug in a 5-8 GHz, MW-class waveguide array is an arcing and heat-load risk, so it is counted as open.
   - In the nominal case 6.9 MW of ICRF is still running, so its antenna and Faraday screen stay in the vessel as absorbers.
   - Corrected values: f_open 0.040 (0.025-0.060) and f_abs 0.010 (0.005-0.020), which give **R_eff 0.926** (0.892-0.957).
3. **The baseline is not on the same wall model** (the decisive flaw). The proposer computes the mirror with R_eff = R_metal(1−f_open) − f_abs but keeps the baseline at the conventional 0.8. Applied to unmodified ARC (same W vessel, same metal, ports and divertor open, both antennas, no chokes: +2 % open and +1 % absorber), the proposer's own formula gives **0.897**. Only two consistent readings exist:
   - **A.** The formula is right. ARC's wall is already about 0.90 and the mirror only gains the plug delta: 0.897 → 0.926 saves 1.3 MW, giving **Q 1.858**.
   - **B.** The conventional 0.8 is right. Then the formula misses about 0.1 of per-bounce loss (deposits, fuzz, gaps, polarisation scrambling), and the mirror also carries that loss unless it removes it. If it removes half [invented], 0.80 → 0.878 saves 2.6 MW, giving **Q 1.880**.
   - Nominal is the mean of A and B, 1.869. The best consistent case (baseline 0.6, optimistic metal and openings, branch B) gives **1.918**.
   - The proposer's optimistic 2.085 needs both a lossy 0.6 baseline and a throat that is closed to THz. Those two are inconsistent.
4. **Albajar fit above R_w 0.9** (Albajar, Johner & Granata, NF 41 (2001) 665). The √(1−R_w) form is used up to 0.98, outside its validated range (the proposer flags this too). A specular mirror also keeps polarisation and direction, unlike the diffuse wall the fit assumes. The sign of that difference is unknown. It is not quantified here.
5. **The heating system cannot be removed.** ICRF is still needed for start-up and burn control. This does not change the steady Q_eng and is not counted.

## Corrected numbers

| Case | Baseline → R_eff | Synchrotron saved (MW) | Q_eng |
|---|---|---|---|
| Nominal A / B | 0.897 → 0.926 / 0.80 → 0.878 | 1.3 / 2.6 | 1.858 / 1.880 |
| Low | chokes buy nothing in service | 0 | 1.836 |
| High (best consistent) | 0.60 → 0.794 | 4.8 | 1.918 |

## Decisive uncertainty

The in-service effective THz reflectivity of the whole first-wall cavity, and its difference from what ARC's design power balance assumed. Only the gap between those two numbers is worth anything. This has never been measured at 0.5-2.6 THz with a divertor throat and plasma-exposed W.

## Cheapest experiment

Two measurements:
- An existing tokamak with a metal wall and a calibrated ECE or THz radiometer (for example a W-wall device) measures the decay time of a THz pulse injected into the vacuum vessel, before and after plasma exposure. That gives the cavity Q, and so R_eff directly.
- FTIR with an integrating sphere measures the hemispherical reflectance of W coupons from a linear plasma device with He exposure, at 0.3-3 THz. That gives R_metal.

The combined cost is in the tens of kUSD.

## Deeper simulation

A 3-D Monte Carlo photon-transport code for the ARC vessel, written in numpy. It is sized to run in under 1 hour with about 2 GB of RAM:
- **Wall kernel:** Fresnel/Hagen-Rubens, polarisation-resolved, with a roughness BRDF.
- **Openings:** explicit divertor throats, LHCD/ICRF/diagnostic openings, and a collisional absorber for the divertor plasma.
- **Plasma:** coupled to EC emission and absorption for harmonics 2-10 on ARC profiles, using the Trubnikov/Albajar local emissivity with ray tracing through the plasma.
- **Size:** about 1e6 rays × 9 harmonics × 2 polarisations on a toroidal mesh of about 200×100 wall cells.

The run checks the √(1−R_w) form above 0.9 and gives P_syn,net for the unmodified ARC wall and for the mirror wall on the same model.
