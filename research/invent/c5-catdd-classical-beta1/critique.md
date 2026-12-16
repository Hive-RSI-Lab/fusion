# Critique: c5-catdd-classical-beta1 (wall C5 refuter, round c1)

**Verdict: killed.** Corrected Q_eng **0.227** nominal (range **0.118 to 0.481**). Q_sci **4.65e-4** nominal
(2.48e-6 to 1.58). The proposer claimed Q_eng 0.284 (0.146 to 0.661) and Q_sci 4.76e-4 (2.51e-6 to 2.59).

Even with classical ions, classical electrons, ash pumped out as fast as energy leaves and the proposer's
η_th 0.22 and η_dc 0.6, Q_eng stays at 0.43 to 0.48. With the corrections, Q_eng = 1 is not reached for any
anomaly factor from 0.01 to 10 (best 0.84 at f_anom 0.1, which is ten times better than classical). The proposer
said f_anom 0.65 was enough. The machine is also not a bench device: a 20 T, 0.9 m bore, 1.9 m long HTS solenoid
storing 192 MJ, a 14 MeV neutron wall load of 8 MW/m², and an HTS life of about 7 full-power days.

Run: `.envs/sys/bin/python research/invent/c5-catdd-classical-beta1/refute.py` (about 1 min). It imports the
proposer's model.py unchanged. Section 0b re-scores the proposer's points in "proposer mode" (single temperature,
no ash, uniform f_dep, all T and He-3 burn, Rw 0.8, no ion split) and reproduces 0.6609 (optimistic) and 0.2840
(nominal), so the differences below come from the corrections alone.

## Flaws and their effect on Q_eng

Single-correction effects are on the proposer's optimistic machine (20 T, classical ions, T 110 keV), where the
proposer's Q_eng is 0.661. The nominal point is at the recycling floor (flaw 1), where no physics correction shows.

| # | Flaw | Q_eng after it | Q_sci after it |
|---|---|---|---|
| – | proposer optimistic, reproduced | 0.661 | 2.59 |
| K2 | escaped products cannot burn (T has the 3 MeV proton's rigidity) | 0.555 | 1.73 |
| K1+K3 | ash and fast-product pressure share the fixed β (on top of K2), k_p 1 | 0.484 | 1.23 |
| K4 | two temperatures, RMF heats electrons, electron τ equal to ion τ (on top of K2) | 0.457 | 1.22 |
| K4' | two temperatures, Braginskii classical electrons (favourable; on top of K2) | 0.680 | 3.73 |
| K5 | synchrotron wall reflectivity 0.6, not 0.8 | 0.612 | 2.31 |
| K6 | direct converter takes only the ion share of the exhaust | 0.586 | 2.59 |

### 1. The nominal Q_eng is a heating-recycling artefact, at 8 GW of RMF power (main flaw of the headline)

The nominal point uses Slough's FRC scaling (τ 4.36e-4 s at n 4.2e21). Holding β = 1 at 15 T then needs
**P_abs = 8.05 GW** of RMF power. At η_rmf 0.5 that is 16 GW from the wall plug, deposited in a 0.94 m² first wall
and two end tanks. The pessimistic Bohm point needs 495 GW. Q_eng 0.284 is not fusion. The ledger recycles the
absorbed heating through the direct converter and the thermal cycle, so it has a fusion-off floor
η_rmf·(f_dc·η_dc + η_th·(1 − f_dc·η_dc)). With the ion-only converter split (K6) the floor is 0.231, and the
corrected nominal is 0.227. A bench device cannot draw 16 GW, so the nominal and pessimistic rows do not
describe a machine that can run. The only physically meaningful rows are those where transport is near classical.

### 2. K2: products that escape cannot burn

model.py applies f_dep (0.3 to 0.7) to the deposited energy but lets every triton and He-3 burn in place
(burn fractions fT 0.643 and fH 0.292 at the optimistic point), whatever f_dep is. The 1.01 MeV triton has rigidity
√(2·3.016·1.01)/1 = 2.47 √(amu MeV), the same as the 3.02 MeV proton (2.46), so it is lost as often. The 0.82 MeV
He-3 (1.11) is lost less often. refute.py gives each product a confined share f_dep^(R_x/R_p3), with R_x its
rigidity [invented scaling, the simplest one that respects the rigidity ordering]. Effect: 0.661 → 0.555.
A lost triton also carries tritium to the wall, which the README does not count.

### 3. K1 and K3: ash and products share the fixed β

At β = 1 the pressure is fixed at B²/2μ0. model.py fills it with D and electrons only. Thermalised T, He-3,
protons and alphas, plus the electrons they bring, take part of that pressure, and so does the slowing-down
population (Stix drag integral, `slowing_energy` in refute.py). With thermal particle confinement equal to the
energy confinement (k_p = 1): the ash is 1.7e19 α and 3.7e19 p per m³, Zeff 1.02, and the fast pressure is 2.6 %.
Effect on top of K2: 0.555 → 0.484.

### 4. Classical transport is inconsistent with ash removal (ash choking)

The proposer assumes classical ion heat transport but lets particles leave as fast as energy. Classical
cross-field particle diffusion is ambipolar and set by electron-ion friction, D = η⊥·p/B² (NRL Plasma Formulary
η⊥, [measured] formula). That is about (m_e/m_i)^½ of χ_i. At the optimistic point refute.py finds
D = 4.0e-5 m²/s, so τ_p = 47.6 s against τ_E 0.79 s, k_p ≈ 61. Classical ions mean that ash stays in.

Self-consistent classical point (ions and particles both classical): best Ti 40 keV, α 7.7e20 and p 8.7e20
against D 5.45e21 m⁻³ (ash about 30 % of the deuteron density), Zeff 1.26, P_abs 53.9 MW. Q_eng **0.330**,
Q_sci 0.336. An FRC loses particles mostly along open field lines in the scrape-off layer. That is a non-classical
channel, and if it is fast enough to remove ash it also removes energy. The proposer cannot have both.
Scanning k_p from 0.3 to 30 gives Q_eng 0.34 to 0.38 and never more.

### 5. K4: two temperatures

RMF current drive works by the electrons following the rotating field, so the RMF power is absorbed by electrons
(Jones 1999, Phys. Plasmas 6, 1950, UNVERIFIED) [extrapolated]. Each product splits its energy between ions and
electrons by the Stix fraction (common/physics.py `stix_ion_fraction`), and the two species exchange energy at the
NRL rate (`p_ie`). Te then sits above Ti (134 keV at Ti 110 keV), which raises bremsstrahlung and synchrotron.
model.py set Te = Ti [invented, and stated so in its README].
- If electrons are lost at the ion τ: 0.555 → 0.457.
- If electron heat transport is Braginskii classical (χ_e = 4.66 ρ_e²/τ_e, about 0.04 χ_i), it is favourable:
  0.680.

FRC experiments report near-classical ions but anomalous electrons (Gota et al., C-2W, Nucl. Fusion 2021,
UNVERIFIED). The favourable case is therefore not the nominal, and it is still used for the high bound.

### 6. K5: synchrotron reflectivity

A column with open ends, a direct converter and RMF antennas cannot hold a closed reflecting wall. Rw 0.6 is
nominal and 0.5 low; the proposer used 0.8 (Albajar et al. 2001, Nucl. Fusion 41, 665, via common/physics.py;
the reflectivity is [invented] in both files). Effect: 0.661 → 0.612.

### 7. K6: the converter only takes the ion share

The end exhaust carries Ti + φ per ion and about 2Te per electron. The electrons' share reaches the end plate as
heat, not as converted current. Ion share (Ti + 4.5 Te)/(Ti + 6.5 Te), with E_pair = Ti + 6.5 Te for an open
field line sheath [extrapolated; same form as the bubble-mirror critique]. Effect: 0.661 → 0.586.

### 8. Q_eng = 1 is out of reach at any transport level

Section 4 of refute.py scans f_anom (transport multiplier on classical) from 0.01 to 10 at the 20 T machine
with all corrections and the best Ti.
- Electrons at the ion τ: best 0.363 at f_anom 1 and 0.844 at f_anom 0.1. Q_eng = 1 is never reached.
- Classical electrons: 0.415 at f_anom 1 and 0.799 at 0.1. Never reached.

Below classical the column becomes radiation-dominated (bremsstrahlung, synchrotron and 14 MeV neutrons cannot
be recycled through the converter), so Q_sci saturates at a few. With η_th 0.22 and η_dc 0.6 that caps Q_eng
below 1. The proposer's shield scan (Q_eng 0.73 to 3.78 at f_anom 0.1) needs transport ten times below
classical, which no FRC has measured. Its top value needs a 0.6 m shield, so a coil bore of about 1.5 m.

### 9. K7: engineering limits the 0-D model does not enforce

At the corrected optimistic-classical point:

| Quantity | Value | Comparison |
|---|---|---|
| 14 MeV neutron wall load | 8.0 MW/m² | ITER 0.57 average, DEMO designs 1 to 2 [measured design values] |
| Neutron fraction of P_fus | 0.41 to 0.50 (in-situ D-T burn) | catalysed D-D is not low-neutron |
| First-wall surface heat | 11.7 MW/m², steady, on 0.94 m² | divertor-target class, here on the first wall |
| HTS fast-fluence life | 0.019 full-power years, about 7 days | at the proposer's 0.3 m shield; fluence limit 3e18 n/cm² (Fischer et al. 2018, Supercond. Sci. Technol. 31, 044006, UNVERIFIED) |
| HTS solenoid | 20 T, bore radius 0.45 m, winding ≥ 0.12 m at 600 MPa hoop stress, OD 1.14 m, length 1.9 m | – |
| Stored field energy | 192 MJ | the class of the CFS TFMC test coil (Hartwig et al. 2024, UNVERIFIED), tens of millions of dollars |
| FRC s̄/E | 3.1 | at the edge of the s̄/E ≲ 3 to 4 regime where kinetic effects are thought to stabilise tilt (Tuszewski 1988, Nucl. Fusion 28, 2033, UNVERIFIED) |

The concept also extrapolates FRC operation from external fields near 0.1 to 1 T, where all FRC data sit, to 20 T
at n 5e21 and Ti 60 keV [extrapolated far outside data].

The column is about 1.9 m long, which is not "about 1 m or smaller". It is not a low-cost individual build.

## Corrected points

| Point | Assumptions | Ti (keV) | Te (keV) | P_fus (MW) | P_abs (MW) | Q_sci | Q_eng |
|---|---|---|---|---|---|---|---|
| low | 12 T, Bohm, Rw 0.5, η_dc 0.3, k_p 1 | 50 | 50 | 1.23 | 4.95e5 | 2.48e-6 | 0.118 (floor) |
| nominal | 15 T, Slough τ_N as τ_E, Rw 0.6, k_p 1 | 50 | 50 | 3.73 | 8.02e3 | 4.65e-4 | 0.227 (floor) |
| optimistic, classical ions | 20 T, f_anom 1, electrons at ion τ, k_p 1, Rw 0.6 | 60 | 80.5 | 15.0 | 23.4 | 0.643 | 0.363 |
| consistent classical | as above, k_p from classical D (≈ 61) | 40 | 51.2 | 18.1 | 53.9 | 0.336 | 0.330 |
| high (with ion split) | classical ions and electrons, k_p 1, Rw 0.8 | 70 | 94.4 | 15.2 | 9.60 | 1.58 | 0.429 |
| high (no ion split) | as above with η_dc on all exhaust | 60 | 79.8 | 17.3 | 11.7 | 1.47 | 0.481 |
| D-D floor | nominal machine with P_fus → 0 | – | – | 0 | – | 0 | 0.231 |

The nominal stays on the Slough scaling, because that is the only FRC confinement law with data behind it
(Slough, OSTI 1038663, eq. 3, a particle-lifetime scaling; see research/novel/r2/frc-pulsed/README.md). Using
τ_N as τ_E is itself generous: lost particles carry about (5/3)·W/N each, so τ_E ≈ 0.6 τ_N [extrapolated]. That
would only push the nominal further onto the floor. The range runs from Bohm to the fully classical,
fully favourable high bound.

## Decisive uncertainty

Whether FRC ion and electron cross-field heat transport is classical at 15 to 20 T and n ~ 5e21. Nothing
measured supports it: FRCs are 10 to 1000 times above classical by Slough's scaling. Even granting it, the label
does not change: ash at fixed β, product escape and the radiation ceiling hold Q_eng at or below 0.48.

## Cheapest experiment

A desk study first. Take published C-2U and C-2W profiles and energy balances (Gota et al., UNVERIFIED) and
compute f_anom for ions and electrons separately, and τ_p/τ_E. If τ_p ≈ τ_E with near-classical ion χ, the
particle loss is anomalous or open-field-line loss, and ash removal at classical ion confinement (section 4) is
ruled out. No hardware is needed, and it settles whether the "classical" premise is self-consistent.

## Citations checked in this critique

- Slough FRC scaling as a particle-lifetime scaling, and r2's τ_E = τ_N choice: checked in
  research/novel/r2/frc-pulsed/README.md and REVIEW.md.
- Classical η⊥ and the ambipolar D form: NRL Plasma Formulary (standard) [measured].
- Product rigidities: computed in refute.py from the reaction kinematics.
- UNVERIFIED in this critique: Jones 1999 (RMF power on electrons), Gota et al. (C-2W anomalous electrons),
  Tuszewski 1988 (s̄/E), Fischer et al. 2018 (HTS fluence limit), Hartwig et al. 2024 (TFMC).
