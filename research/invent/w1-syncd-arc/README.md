# W1: partial synchrotron current drive from a blazed wall on ARC (multiplier)

**Wall:** W1, radiation (bremsstrahlung and synchrotron). **Kind:** multiplier on the ARC V0 bar.
**Label: speculative.** Nominal Q_eng **1.89** (pessimistic 1.85, optimistic 2.11) against the bar of 2.0.
It crosses the bar only if γ_sy·D·P_net ≥ 8.6 MW. That needs a near-ideal asymmetric wall (D ≳ 1.5)
and an ECCD-class current-drive efficiency for the reabsorbed high-harmonic light. No one has measured either.

Run: `.envs/sys/bin/python research/invent/w1-syncd-arc/model.py` (under 1 s). Every number below is printed by it.

## 0. Why this is not the idea r1 killed

The r1 loss-first round proposed synchrotron current drive (SyCD) from an asymmetric wall. Its critique
(research/novel/r1/cross-field.critique.md and research/novel/r1/loss-first.critique.md) killed it because:

1. **Passivity bound.** A passive wall with mean reflectivity σ0 can only split σ± around σ0 by δσ ≤ 2(1 − σ0).
   With D = δσ/(1 − σ0) ≤ 2, the directed absorbed power is P_dir = ½·D·P_net ≤ P_net.
2. **Pool too small.** In a D-T tokamak the net synchrotron pool is 5-20 MW, and carrying *all* the non-inductive
   current needs 25-45 MW of current drive. So SyCD could not replace the current-drive system.

Both points are kept here. Point 1 is enforced in the code (`D = min(D, 2)`, P_dir = ½·D·P_net).
The escape from point 2 is numerical. This model asks SyCD to carry only **part** of ARC's 2.89 MA of
non-bootstrap current, displacing some LHCD at the *same* σ0 that ARC already has, so it adds no loss.
The model's own r1 kill check confirms the old verdict: at σ0 0.8, D 2, γ 0.25, SyCD carries only **0.70 MA of
the 2.89 MA** needed. The new claim is weaker. Crossing the bar needs **1.00 MA** (35 %), not 2.89 MA.
The partial version is worth something whenever the blazed wall costs no extra loss. It does not need to replace LHCD.

Prior art: asymmetric-wall synchrotron current drive was analysed by Kernbichler & Kasilov,
Phys. Plasmas 3, 4128 (1996) (title and numbers not re-read for this note, UNVERIFIED).

## 1. Mechanism

Line the outboard first wall with a blazed (sawtooth) metal grating, with facets tilted so that toroidally
co-going THz light is reflected back into the plasma (σ+ ≈ 1), while counter-going light is sent into a shallow
absorbing groove (σ− < σ0). The plasma then reabsorbs a net co-directed photon flux at Doppler-shifted
electron-cyclotron harmonics. That works like electron-cyclotron current drive (ECCD), but it is powered by the plasma's own
synchrotron emission. The driven current displaces LHCD at 0.115 MA per launched MW. The heating that LHCD also
supplied is put back with ICRF, which is the cheaper wall-plug source (0.70 against 0.36).

## 2. Physics chain (nominal numbers, from model.py)

1. ARC non-bootstrap current: 7.8 MA × (1 − 0.63) = **2.89 MA**. If 25 MW of LHCD carries all of it, the implied
   γ_LH is 0.50 (10^20 A/W/m²), i.e. 0.115 MA per MW. This is derived for consistency. It is not a number ARC states.
2. Net synchrotron at σ0 0.8 (Albajar fit): **12.0 MW**.
3. Wall asymmetry D 1.0 (half the passive limit): P_dir = ½ × 1.0 × 12.0 = **6.0 MW**.
4. Current: I_sy = γ_sy·P_dir/(n20·R) = 0.25 × 6.0/(1.3 × 3.3) = **0.35 MA** (12 % of the non-bootstrap current).
5. LHCD is cut by 0.35/0.115 = **3.0 MW**. ICRF is raised to 16.6 MW to keep the same heating.
   One MW of LHCD replaced this way is worth 1.35 MWe.
6. Ledger: H&CD 88.9 → 84.8 MWe, recirculating power 142 → 138 MW, gross 261 MW (unchanged). **Q_eng 1.890.**

## 3. Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| ARC Ip, f_BS, R, n, T, P_LH, P_IC | 7.8 MA, 0.63, 3.3 m, ⟨n⟩ 1.3e20, T0 27 keV, 25 MW, 13.6 MW | Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, Table 1 | [measured] (design values) |
| LHCD γ (MA per MW) | 0.50 (0.115 MA/MW) | derived from Table 1, assuming LHCD carries all 2.89 MA | [extrapolated] |
| Wall-plug LHCD / ICRF | 0.36 / 0.70 | reactor/plant.py | [extrapolated] |
| Mean wall reflectivity σ0 | 0.9 / 0.8 / 0.6 | cfspopcon code value 0.8 (formulas/radiated_power/synchrotron.py), Stott PPCF 47 (2005) 1305 at 0.9, ITER practice 0.6 | [extrapolated] |
| Net synchrotron | 8.5 / 12.0 / 17.0 MW | Albajar et al., NF 41 (2001) 665 (research/invent/common/physics.py) | [extrapolated] |
| Asymmetry D = δσ/(1 − σ0) | 0.5 / 1.0 / 2.0 (bound 2) | passivity bound from research/novel/r1/cross-field.critique.md. The achieved value is unknown | [invented] |
| SyCD efficiency γ_sy | 0.15 / 0.25 / 0.40 (10^20 A/W/m²) | carried over from ECCD: ITER Physics Basis Ch. 6, Gormezano et al., NF 47 (2007) S285, γ20 ≈ 0.2-0.3 at 20-30 keV (UNVERIFIED citation detail). High-harmonic, edge-weighted absorption may well be lower | [extrapolated] |
| P_dir all absorbed in the plasma | yes | net synchrotron is by definition the part that escapes; the directed part is re-absorbed photons | [extrapolated] |
| τ_E unchanged when heating moves from LH to IC | yes | none | [invented] |

## 4. Ledger result

| Point | σ0, D, γ_sy | P_dir | I_sy | LHCD cut | Q_eng | P_net |
|---|---|---|---|---|---|---|
| ARC bar | n/a | n/a | n/a | n/a | 1.84 | 119 MW |
| Pessimistic | 0.9, 0.5, 0.15 | 2.1 MW | 0.07 MA | 0.6 MW | **1.847** | 120 MW |
| Nominal | 0.8, 1.0, 0.25 | 6.0 MW | 0.35 MA | 3.0 MW | **1.890** | 123 MW |
| Optimistic | 0.6, 2.0, 0.40 | 17.0 MW | 1.59 MA | 13.8 MW | **2.111** | 138 MW |

The dominant load stays heating and current drive: 84.8 MWe nominal and 70.3 MWe optimistic.
The mechanism creates no new power channel. The directed photons are already counted in P_net and are reabsorbed in the plasma,
so the wall heat load is unchanged. The grating facets add no loss above σ0, because σ0 is held fixed.

## 5. Sensitivity

Q_eng grid at σ0 0.8 (P_net 12.0 MW). Rows: D. Columns: γ_sy.

| D \ γ_sy | 0.10 | 0.20 | 0.25 | 0.30 | 0.40 | 0.50 |
|---|---|---|---|---|---|---|
| 0.5 | 1.847 | 1.857 | 1.863 | 1.868 | 1.879 | 1.890 |
| 1.0 | 1.857 | 1.879 | 1.890 | 1.902 | 1.925 | 1.948 |
| 1.5 | 1.868 | 1.902 | 1.919 | 1.936 | 1.972 | 2.009 |
| 2.0 | 1.879 | 1.925 | 1.948 | 1.972 | 2.022 | 2.075 |

- The bar needs I_sy ≥ **1.00 MA**, i.e. γ_sy·D·P_net ≥ 8.6 MW. At the code-default σ0 0.8 that means
  γ_sy·D ≥ 0.72: either the perfect passive wall (D 2) with γ_sy ≥ 0.36, or D 1.5 with γ_sy ≥ 0.48.
- Every assumption on its own moves the result below the bar. That includes D < 1.5, γ_sy < 0.36, and σ0 ≥ 0.8.
  The optimistic point leans on σ0 0.6, and a lossy wall is exactly what the mirror-wall mechanism
  (research/invent/w1-thz-mirror-wall) says to remove first.
- **It loses to the plain mirror.** Per MW of net synchrotron, SyCD at D 2 and γ 0.25 is worth 0.68 MWe,
  while removing that MW with a better mirror is worth 1.43 MWe. The two conflict, since SyCD needs a large P_net and the mirror shrinks it.
  Stacked: nominal (σ0 0.96, D 1, γ 0.25) gives I_sy 0.16 MA, 6.7 MW saved, **Q_eng 1.980**.
  Optimistic (σ0 0.98, D 2, γ 0.4) gives I_sy 0.35 MA, 8.2 MW saved, **Q_eng 2.048**.

## 6. Decisive uncertainty

The current-drive efficiency of re-absorbed, broadband (0.5-2.6 THz), mostly high-harmonic, mixed-polarization
synchrotron light in a 27 keV core. High harmonics are absorbed by suprathermal electrons, which helps
(the Fisch-Boozer efficiency rises with velocity). But much of the net emission and re-absorption happens at
mid-radius, where T and γ are lower. Trapped-electron (Ohkawa) counter-current can cancel part of it off-axis.
No ray-tracing / Fokker-Planck calculation (for example GENRAY+CQL3D with a reflecting-wall boundary)
has been done here. That is the next step on paper.

## 7. Cheapest experiment

Two parts, both small:
1. **Wall:** measure total (specular plus diffuse) absorptance of a blazed metal grating at ±θ in the
   94 GHz-0.5 THz band, with a commercial VNA plus frequency extenders, or with FTIR with an integrating sphere. This gives D directly.
   Rough cost CAD 4-6k in lab time at a university mm-wave lab (estimate from r1).
2. **Plasma:** a CQL3D/GENRAY run of ARC profiles with a reflecting-wall boundary condition gives γ_sy. That is
   compute only, on open codes, and needs a few person-weeks.
An in-tokamak demonstration (an asymmetric tile set on an existing high-field ECE-viewing port) comes later.

## 8. Honest status

Physically allowed, and it escapes the r1 kill by asking for 1.00 MA instead of 2.89 MA. But at plausible
numbers (D ≈ 1, γ_sy ≈ 0.25) it gives +0.05 on Q_eng, and it conflicts with the better-valued mirror wall.
Speculative, below the bar at nominal.
