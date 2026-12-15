# Critique: partial synchrotron current drive from a blazed wall (W1, r1)

Script: `research/invent/w1-syncd-arc/refute.py` (imports the proposer's `model.py` and leaves it unchanged).
Run: `.envs/sys/bin/python research/invent/w1-syncd-arc/refute.py`

**Verdict: killed.** The corrected standalone Q_eng is **1.86**, with a range of 1.84 to 1.93 (ARC 1.84, bar 2.0). Wherever γ_sy is below 0.26, the same wall used as a symmetric mirror beats it, so the SyCD idea adds +0.000 to +0.0004 over the mirror across the corrected range.

The proposer's run reproduces: 1.847 / 1.890 / 2.111.

## Flaws and their effect on Q_eng

1. **Asymmetry is not free: σ0 cannot be held fixed** (fatal). A passive grating reflects no more than a polished facet of the same metal with the same openings, so σ+ ≤ σ_max. The relevant comparison is therefore the symmetric wall at σ_max, which is the mirror mechanism. Every δσ of asymmetry lowers the mean to σ0 = σ_max − δσ/2 and raises the net synchrotron loss, and ICRF must replace that loss at 0.70 wall-plug.
   - With Albajar's √(1−R) form, each MW of directed power costs 0.5 MW of extra net loss at the margin, which is **0.71 MWe**.
   - Each directed MW is worth 0.27 MWe at γ 0.10 and 0.68 MWe at γ 0.25.
   - **Break-even is γ_sy = 0.26**, just to tie with the mirror.
   - Optimised over δσ for σ_max 0.88/0.93/0.96 and γ ≤ 0.25, the best asymmetry is δσ ≤ 0.04, worth ≤ +0.0004 on Q_eng.
2. **The proposer's points need σ+ that no real wall reaches.**

   | Point | σ+ | σ− |
   |---|---|---|
   | Nominal | 0.90 | 0.70 |
   | Optimistic | 1.00 | 0.20 |
   | Stack nominal | 0.98 | 0.94 |
   | Stack optimistic | 1.00 | 0.96 |

   σ+ = 1.00 is a lossless, hole-free facet. From `w1-thz-mirror-wall/refute.py`, a real wall reaches 0.88-0.96, so the optimistic and both stacked points (2.111, 1.980, 2.048) are not reachable.
3. **γ_sy is carried over from a narrow ECCD beam.** The ECCD figure is γ20 ≈ 0.2-0.3 at optimised N_∥ and 20-30 keV (ITER Physics Basis ch. 6, Gormezano et al., NF 47 (2007) S285; citation detail UNVERIFIED).
   - Wall-returned synchrotron light is broadband (harmonics 2-10) and spread over N_∥ ∈ [−1, 1].
   - Averaging the Fisch-Boozer efficiency over that cone gives roughly half the beam optimum.
   - The optically thick low harmonics deposit in the outer half radius, where T is lower and trapped-electron (Ohkawa) counter-drive subtracts.
   - Corrected **γ_sy 0.10 (0.05-0.25)** [invented with this rationale]. The proposer's own grid already needs γ ≥ 0.36 at D 2.
4. **Reciprocity.** A reciprocal grating has symmetric specular (zero-order) reflectance for ±θ (r1 cross-field critique). Asymmetry can only come from non-specular orders or from asymmetric absorption, and both are covered by flaw 1. A blaze that works across a 5:1 frequency band is also not demonstrated.
5. **Profile.** The SyCD deposition profile is not interchangeable with ARC's off-axis high-field-side LHCD. Not quantified here.

## Corrected numbers (proposer's framing: σ0 = 0.8 held, σ+ capped, γ corrected)

| Case | σ+ / σ− | γ_sy | I_sy (MA) | Q_eng SyCD | Q_eng same wall as mirror |
|---|---|---|---|---|---|
| Pessimistic | 0.88 / 0.72 | 0.05 | 0.06 | 1.844 | 1.881 |
| Nominal | 0.93 / 0.67 | 0.10 | 0.18 | 1.864 | 1.920 |
| Optimistic | 0.96 / 0.64 | 0.25 | 0.56 | 1.925 | 1.952 |

The mirror column uses σ_max values more optimistic than the mirror critique's corrected nominal. That makes the comparison generous to SyCD, and SyCD still loses.

## Decisive uncertainty

γ_sy for wall-returned, broad-N_∥ synchrotron light on ARC profiles. SyCD adds anything over a plain mirror only if γ_sy > 0.26, about the best value for a narrow, optimised ECCD beam.

## Cheapest experiment

Not recommended. If anyone revisits the idea: run CQL3D/GENRAY (or a bounce-averaged Fokker-Planck code) with a reflecting, anisotropic wall boundary on ARC profiles to get γ_sy. Then measure the ±θ total absorptance of a blazed W grating with a VNA and frequency extenders at 0.1-0.5 THz.

## Deeper simulation

None, because the mechanism is killed. Its only route back is γ_sy > 0.26, which a Fokker-Planck calculation would test.
