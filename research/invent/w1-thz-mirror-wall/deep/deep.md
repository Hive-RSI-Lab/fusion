# Deep simulation: THz-mirror first wall (W1, r1)

**Outcome: the claim does not hold.** The test puts the unmodified ARC wall and the mirror wall on one 3-D
photon-transport model. The mirror saves **1.32 ± 0.05 MW** of net synchrotron power, so nominal **Q_eng is 1.858**
(ARC 1.836, bar 2.0). Across the pessimistic and optimistic wall sets the saving is 1.3-1.5 MW and Q_eng is 1.857-1.860.
Granting the proposer every point at once gives 1.904, still under the bar:
- a polish that stays as new;
- a THz-closed throat;
- the ICRF antenna removed;
- the bulk resistivity of new metal.

The bar needs a saving of 9.15 MW.

On the √(1−R_w) form above 0.9: it holds roughly, but the loss falls faster than Albajar says.
- The local exponent p in P_net ∝ (1−R_w)^p is 0.58-0.59 between R_w 0.9 and 0.99, against 0.5 in the fit.
- A specular wall that keeps polarisation radiates 8 % less than the fit at R_w 0.9 and 26 % less at 0.99.

These errors favour the mirror. They are already inside the 1.32 MW, because the model computes both walls directly
rather than through the fit. The result rests on the [invented] in-service opening and absorber inventory below, so it is
**speculative**. Neither the ARC design power balance nor any measurement has validated that inventory.

Run: `.envs/process/bin/python research/invent/w1-thz-mirror-wall/deep/run_deep.py` (add `--quick` for a 10× smaller check).
- Full run: 2187 s CPU, 353 s wall on 20 threads, 306 MB peak RSS. No GPU. `heavy` was not needed because the run stays under 1 GB.
- The first run also builds the EC table (27 s).
- Output: `deep/results.json`. The 200×100 wall-load meshes and the EC table are cached in `deep/_cache/`, which git ignores.

## Method

Files: `deep/ectable.py` (emissivity table), `deep/raytrace.py` (transport kernels), `deep/run_deep.py` (driver and ledger).
The hot loops are compiled with numba over numpy arrays.

**Plasma.** ARC profiles and parameters come from the proposer's `model.py`:
- R0 3.3 m, a 1.13 m, κ 1.84, B0 9.2 T;
- n0 1.8e20, T0 27 keV, α_n 0.385, α_T 0.929.

The plasma is an elliptic torus. Its volume of 153 m³ is 8.5 % above ARC's 141 m³ [extrapolated: no triangularity].
B is taken as B0 R0/R, so the toroidal field only [extrapolated].

**Emission and absorption.**
- Single-electron cyclotron emission sums harmonics n = 1…40 per mode. It is averaged over a Maxwell-Jüttner distribution
  (Bekefi, *Radiation Processes in Plasmas*, 1966, ch. 6; Bornatici et al., NF 23 (1983) 1153) [measured physics].
- X and O are split as vacuum linear polarisations across and along B [extrapolated: N ≈ 1, since ω_pe²/ω² < 0.06].
- Absorption follows from Kirchhoff per mode, α = j/B_ω with B_ω = ω²T/(8π³c²). This is exact for a thermal plasma.
- The table stores G bin-integrated in y = ω/ω_ce0 (0.4-40, Δy 0.01) × 31 angles × 30 temperatures (0.1-50 keV).
  Bin integration conserves optical depth across narrow resonance lines.

This is the local relativistic emissivity, not Trubnikov's global fit. Albajar (NF 41 (2001) 665) is used only as the
benchmark curve.

**Transport.** The code runs backward (adjoint) Monte Carlo from the wall:
- Rays start on the wall, cosine-weighted, with frequency stratified uniformly over y0 ∈ [0.7, 29]. That covers harmonics
  2-10 and their relativistic down-shift, and both polarisations.
- Each ray collects ∫ j e^{−τ} along its path through the plasma (step 3 cm, 3 mm floor near resonances).
- At each wall hit the ray reflects with the wall's Jones matrix. The adjoint Jones vector is carried, and the X/O
  projection is redone at every plasma entry, with the mode kept along each chord.
- Russian roulette applies below weight 0.02.
- Estimator: P_net = S_wall · π · Δω · ⟨2 A I⟩.

The S1 scan ran 1e6 rays on the nominal unmodified and mirror walls, 1e5 on each variant, and 1-2e4 per R_w point. Each
ray samples one frequency and one polarisation, so 1e6 rays give about 1.7e4 rays per harmonic and polarisation.

**Wall kernel.**
- Exact Fresnel coefficients for a metal with ε = 1 + i/(ε0 ω ρ), resolved into s and p.
- The roughness absorptance factor is Hammerstad-Jensen, K = 1 + (2/π) atan(1.4 (σ/δ)²) (IEEE MTT-S Digest 1980, p. 407)
  [measured at GHz, extrapolated to THz].
- The roughness BRDF is a specular lobe plus a Lambertian part. The diffuse fraction is
  D = 1 − (1 − D_struct) exp(−(4πσ cosθ/λ)²), with ⟨cosθ⟩ = 2/3 (Davies/Beckmann total integrated scatter [measured physics]).
- D_struct stands for tile edges and ribs: 0.3 on the unmodified wall, 0.05 on the mirror [invented].
- Resistivity of W at 900 K is 2.05e-7 Ω m (CRC Handbook) [measured]. Damage multipliers are 1.0 / 1.5 / 2.0 [invented],
  so the nominal 3.1e-7 Ω m sits near the critique's 2.9e-7.

**Openings** are patches on the wall surface. Each is a diffuse albedo except the throats.
- **Divertor throats** (two, θ = ±103°, R ≈ 3.0 m; Kuang et al., FED 137 (2018) 221 [extrapolated]).
  - Albedo = f_geom · R_ch^N · exp(−2 α L_det).
  - α = ν_ei ω_pe²/(ω² c) is inverse bremsstrahlung, with ν_ei from the NRL formulary.
  - Detached plasma: n 1e21 m⁻³, T 3 eV [extrapolated, SOLPS class].
  - Channel: N = 6 metal bounces, f_geom 0.3/0.5/0.7, L_det 1.0/0.5/0.2 m, width 0.20/0.15/0.10 m [invented].
- **LHCD grill**: 0.8/0.65/0.5 m² on the high-field side, black (Sorbom et al., FED 100 (2015) 378 for the HFS launch).
- **ICRF antenna and Faraday screen**: 2.0/1.5/1.0 m², albedo 0.3/0.5/0.7 [invented].
- **Diagnostic and fuelling ports**: 1.5/1.0/0.5 m².
  - Unmodified wall: black.
  - Mirror wall: THz mesh plugs with albedo 0.95/0.97/0.98 [invented].
- **Tile gaps**: area fraction 0.010/0.005/0.0025.
  - Unmodified wall: albedo 0.3.
  - Mirror wall: choked, albedo 0.9 [invented].

Nominal open area is 4.3 % of the 232.8 m² wall.
- **Unmodified wall**: the same metal with as-built roughness σ = max(case σ, 3 µm) [invented].
- **Mirror wall**: in-service roughness σ = 2.0/0.75/0.2 µm, or 0.05 µm as new [invented]. He fuzz and redeposits are
  represented only through σ and ρ.

**Ledger.** `model.plant(dP)` in the proposer's model takes the saving as a cut in ICRF heating. That power is replaced
at η_IC 0.70 and capped at 13.6 MW, while LHCD stays.

Every energy channel is accounted for:
- The power the mirror saves is reabsorbed by the plasma.
- The rest is deposited by region: wall metal, throats (that power goes to the divertor), LHCD, ICRF and ports
  (see the region table).

## Validation (known cases)

| Check | Result |
|---|---|
| V1. Fresnel normal absorptance of W vs the Hagen-Rubens in `model.py` | Fresnel is **1.406-1.412×** model.py at 0.5-1 THz, and equals √(16π ε0 f ρ) to 0.5 %. model.py uses √(8π ε0 f ρ), which is low by √2. Hemispherical/normal is 1.31 (critique: 1.25). |
| V2a. Optically thin uniform plasma, black wall (α 1e-3 m⁻¹): P = 8π α B_ω V exactly | backward/analytic **0.9987 ± 0.0035** |
| V2b. Backward vs an independent analog forward MC (uniform plasma, grey wall). α 1e-3 to 100 m⁻¹, R 0, 0.9 and 0.98, diffuse and specular, 9 cases | All agree within **\|z\| ≤ 0.97**. Example: α 0.3, R 0.9, specular: 0.1090 vs 0.1098 ± 0.0018 |
| V3. Plasma step 3 cm vs 1.5 cm on ARC profiles | 9.931 vs 9.931 ± 0.081 MW |
| V4. Benchmark against Albajar on a uniform diffuse wall | Sim/Albajar falls from 1.12-1.17 at R_w ≤ 0.95 to 0.98 at 0.99 and 0.90 at 0.995. At R_w 0.99: 2.64 vs 2.69 MW. The 8.5 % extra plasma volume accounts for roughly half of the 12-17 % excess at low R_w. The rest is within what one expects between a local-emissivity transport code and a global fit; the fit's stated accuracy was not checked here. |

Of these, V2 and V3 test the transport. V4 tests the physics against the standard ARC-class result. The plasma-plus-wall
model reproduces Albajar to within 2-17 % over R_w 0.5-0.995 with no tuning.

## √(1−R_w) above 0.9 (scan S1, uniform grey wall, ARC plasma)

| R_w | Albajar | diffuse | specular, polarisation scrambled | specular, polarisation kept |
|---|---|---|---|---|
| 0.80 | 12.04 | 14.10 ± 0.20 | 12.57 ± 0.28 | 11.48 ± 0.28 |
| 0.90 | 8.51 | 9.93 ± 0.13 | 8.67 ± 0.18 | 7.79 ± 0.18 |
| 0.95 | 6.02 | 6.81 ± 0.08 | 5.85 ± 0.11 | 5.23 ± 0.11 |
| 0.98 | 3.81 | 4.01 ± 0.04 | 3.41 ± 0.06 | 3.03 ± 0.06 |
| 0.99 | 2.69 | 2.64 ± 0.03 | 2.23 ± 0.04 | 1.98 ± 0.04 |
| 0.995 | 1.90 | 1.71 ± 0.02 | 1.44 ± 0.02 | 1.28 ± 0.02 |

All values are P_net in MW.

Local exponent p (P ∝ (1−R_w)^p):

| wall | R_w 0.6-0.9 | R_w 0.9-0.99 |
|---|---|---|
| diffuse | 0.483 | 0.576 |
| specular, scrambled | 0.517 | 0.589 |
| specular, kept | 0.548 | 0.594 |

The form does not flatten above 0.9, which was the proposer's own worry; it steepens slightly. From R_w 0.9 to 0.99,
P_net falls to 0.27 (diffuse) or 0.25 (specular, kept) of its 0.9 value, against 0.32 in the fit. Answer to the critique's flaw 4 on the sign: a specular wall
that keeps polarisation loses less than a diffuse wall of the same R_w. Its X-mode fraction of the escaping power stays
at 0.70, against 0.81-0.88 for the diffuse wall.

Even a bare, smooth, closed W vessel at 900 K with no holes radiates 2.43 ± 0.03 MW, with 176 bounces per ray. That is the
floor for this metal.

## Unmodified vs mirror wall on one model

| Case | Unmodified P_net (R_equiv) | Mirror P_net (R_equiv) | Saved (MW) | Q_eng |
|---|---|---|---|---|
| Pessimistic | 8.58 ± 0.14 (0.924) | 7.11 ± 0.13 (0.946) | 1.47 ± 0.19 | 1.860 |
| **Nominal** | **7.35 ± 0.04 (0.942)** | **6.03 ± 0.03 (0.959)** | **1.32 ± 0.05** | **1.858** |
| Optimistic | 5.92 ± 0.09 (0.960) | 4.65 ± 0.07 (0.974) | 1.28 ± 0.11 | 1.857 |

R_equiv is the uniform diffuse R_w that gives the same P_net on this model. If the R_equiv pairs are instead read off
Albajar's curve, the savings fall to 1.17/1.02/1.03 MW and Q_eng to 1.855/1.853/1.853.

The saving is nearly flat across cases. Better metal helps both walls, and the black throats and LHCD set the floor in
every case.

Nominal power absorbed by region (MW):

| region (area) | unmodified | mirror |
|---|---|---|
| wall metal (222.8 m²) | 3.90 | 3.58 |
| two divertor throats (5.7 m²) | 1.89 | 1.68 |
| LHCD (0.65 m²) | 0.35 | 0.37 |
| ICRF (1.5 m²) | 0.36 | 0.35 |
| ports (1.0 m²) | 0.48 | 0.01 |
| gaps (1.2 m²) | 0.37 | 0.05 |

The mirror's whole gain comes from plugging ports and gaps: 0.79 MW of the 1.32 MW. Better metal adds the rest.
- The throats, LHCD and ICRF (3.4 % of the wall area) take 40 % of the mirror's loss.
- The mean wall load falls from 31.6 to 25.9 kW/m² (200×100 mesh, `deep/_cache/mesh.npz`).
- The saving sits at ω/ω_ce0 ≈ 2-9, where the plasma is optically thick. Above y ≈ 11 the two walls give the same P_net,
  because the openings dominate the loss there.

Nominal variants (1e5 rays each):

| Variant | P_net (MW) | Saved (MW) | Q_eng |
|---|---|---|---|
| ICRF antenna removed | 5.72 ± 0.09 | 1.64 | 1.863 |
| Polish stays as new (σ 0.05 µm) | 5.02 ± 0.11 | 2.34 | 1.875 |
| Throats THz-closed (albedo 0.99), REFERENCE only | 5.07 ± 0.07 | 2.29 | 1.874 |
| Everything granted together, REFERENCE only | 3.36 ± 0.06 | 4.00 | 1.904 |

Notes on the variants:
- Removing ICRF is not consistent: a 1.6 MW saving cannot replace 13.6 MW of ICRF (critique flaw 2).
- The THz-closed throat is not physical (critique flaw 2), so it is a reference only.
- The everything-granted row combines a new polish, a closed throat, no ICRF, ρ ×1.0 and gaps at 0.99.

## Ledger

| | Q_eng |
|---|---|
| ARC reference (`model.py`) | 1.836 |
| Proposer nominal (Albajar, baseline 0.8 → 0.960) | 1.952 |
| Critique nominal (formula, branches A/B) | 1.869 |
| **Deep simulation nominal (same model, both walls)** | **1.858** |
| Deep simulation range (pessimistic / optimistic) | 1.860 / 1.857 |
| Everything granted at once (not physical) | 1.904 |
| Bar | 2.0, which needs 9.15 MW saved |

The proposer's 1.952 needs a 7 MW saving, which requires the conventional R_w = 0.8 baseline. On one consistent wall
model, the unmodified ARC vessel already behaves like R_equiv 0.942 (0.924-0.960). That is the critique's branch A,
which the transport reproduces: R_equiv 0.942 → 0.959 here, against 0.897 → 0.926 from the critique's formula.

If ARC's design really carried R_w 0.8, the missing ~0.14 of loss would have to come from something not modelled here,
such as deposits, fuzz or large structures. The mirror would then gain only the part of that loss it removes, which is
critique branch B and is not resolved by this simulation.

## Assumptions that carry the result

All of these are [invented] unless tagged otherwise:
- Opening areas and albedos.
- Plug albedos.
- Gap fraction.
- Roughness and D_struct.
- Resistivity multipliers.
- Divertor plasma: n and T are [extrapolated].

The decisive input is still the one named by the critique: the in-service THz reflectivity of the whole vessel compared
with what ARC's power balance assumed. A cavity ring-down measurement of a vessel mock-up with 2-5 % open area would
settle the opening part directly.

## Finding for the proposer's model

`model.py`'s `hagen_rubens` gives 1 − √(8π ε0 f ρ). The correct normal-incidence form is 1 − √(16π ε0 f ρ)
(2√(ε0 ω ρ) for the absorptance), so the model understates metal absorptance by √2. This is confirmed against exact
Fresnel in V1. The deep simulation uses Fresnel directly, so its numbers do not depend on this.
