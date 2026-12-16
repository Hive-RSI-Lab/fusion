# C5 (confinement at bench volume): mechanisms that do not reach the bar

Bar: whole-plant Q_eng > 1 for a device about 1 m or smaller, built for D-D or aneutronic fuel.

Numbers come from `.envs/sys/bin/python research/invent/rejected/c5_compact_calcs.py` (under 1 s).

- **Reactivity.** D-D uses the Bosch-Hale fit (Bosch & Hale, Nucl. Fusion 32 (1992) 611; kit `sigv_bh`). Row 6 uses
  the Table IV S-factor directly. p-B11 uses the kit S-factor (arXiv:2601.00241).
- **Radiation.** Bremsstrahlung is the Rider form with the e-e term (arXiv:2601.00241 eq. 10).
- **Collisions.** The Coulomb log, Spitzer resistivity (η = 5.2e-5 lnΛ / T_eV^1.5 Ω m) and τ_e = 3.44e5 T_eV^1.5 /
  (n_cm lnΛ) are from the NRL Plasma Formulary.
- **P_min.** This is the fusion power that just covers a 10 kW bench balance of plant (pumps, chiller, controls,
  supplies idle) at η_th 0.15, with no heating at all: **66.7 kW**. A bench device that cannot make P_min at
  perfect confinement cannot reach Q_eng = 1 at any confinement.

Citations marked UNVERIFIED were given from memory and not reopened this round.

**The wall's three delivered mechanisms all fail.**

- **research/invent/c5-diamagnetic-bubble-mirror** (Q_eng 0.199, Q_sci 1.34e-2). A β = 0.9 bubble lifts a bench
  mirror's lifetime 3.8 times above the classical mirror floor. The D-D fusion power (6.6 kW) is still far below
  the end loss, and Q_sci saturates near 1.8 even with perfect radial confinement.
- **research/invent/c5-liwall-hifield-torus** (Q_eng 0.0429, Q_sci 3.64e-3). A lithium-wall H factor on a 12 T,
  0.6 m HTS tokamak does not help. At the β limit D-D radiates more than it makes, so Q_sci stops at 0.29 (12 T) to
  0.36 (30 T) for any H.
- **research/invent/c5-catdd-classical-beta1** (Q_eng 0.284, Q_sci 4.76e-4). A β ≈ 1 catalysed D-D column in a
  15 to 20 T HTS solenoid reaches Q_eng 1 only if ion transport falls below 0.65 times the classical value. Measured
  FRC confinement (Slough scaling) is 452 times classical. At classical transport the optimistic point gives
  Q_eng 0.661.

## Rejected mechanisms

| # | Mechanism | Calculation | Ruling-out number | Sources |
|---|---|---|---|---|
| 0 | **Any bench magnetic device at its β limit** (frame for the rows below). | D-D power density at fixed pressure β B²/2μ0 with T_e = T_i. The best T maximises ⟨σv⟩E/T², which gives **16 keV**. Then find the volume that makes P_min. | Volume for 66.7 kW at perfect confinement: bench ST (β 0.2, 1 T) **291 m³**; HTS tokamak (β 0.037, 12 T) **0.41 m³**; dipole plasma (β 0.5, 0.1 T) **4.6e5 m³**; mirror centre (β 0.9, 2 T) **0.90 m³**; FRC in 15 T (β 0.755) **4.0e-4 m³**. Only fields of 10 T or more at the plasma with β of about 0.04 or more fit P_min in 1 m. Low-field bench devices are ruled out before transport is considered. | Bosch & Hale 1992; definition of β |
| 1 | **Copper high-field compact tokamak** (Ignitor-type), R 0.6, a 0.2, κ 1.7, D-D at β_N 3. | TF ampere-turns 2πRB/μ0 through a copper centre post of radius 0.3 m (fill 0.8 [invented]), outer legs +50 % [invented], ρ_Cu 1.7e-8 Ω m (293 K) or 0.21e-8 (77 K) plus 10 W/W for LN2 [invented]. P_fus at the β limit with perfect confinement, 20 keV. | At 10 T the TF dissipates **103.5 MW** at 293 K or **140.6 MW** at 77 K including the cryo plant, against **62.6 kW** of fusion: TF/P_fus = **2248**. At 13 T: 237.7 MW against 178.7 kW (1330). At 6 T: 50.6 MW against 8.1 kW (6244). Resistive coils are out by three orders of magnitude at bench size. | Ignitor design (Coppi et al., Nucl. Fusion 41 (2001) 1253, UNVERIFIED) for the geometry class; kit `ip_from_q95` |
| 2 | **Bench spherical tokamak** (copper, R 0.3, A 1.5, κ 2, B 1 T, β_t 0.2, START-class). | Same as row 1 at 20 keV. | P_fus at perfect confinement **106 W** against **6.34 MW** of TF ohmic power. The ST's high β does not make up for B⁴: a 1 T machine needs **297 m³** to make P_min. | START β_t 40 % (Sykes et al., Nucl. Fusion 39 (1999) 1271, UNVERIFIED) |
| 3 | **Ohmic or helicity-sustained spheromak** (a 0.3 m, Taylor state λa = 4.49, β 0.1, B 2 T; no auxiliary heating). | Spitzer ohmic heating with j = λB/μ0 = **2.38e7 A/m²**, set against the thermal energy 3nkT. This gives the τ_E, and from it the χ = a²/5.8τ, at which ohmic heating holds T. | Ohmic balance at 10 keV needs **τ_E 0.464 s, χ ≤ 0.034 m²/s**. At 50 keV it needs **τ_E 4.56 s, χ ≤ 3.4e-3 m²/s**. Measured spheromak χ_e is about 1 to 10 m²/s at T_e ≈ 0.3 to 0.5 keV (SSPX). Ohmic balance holds only at 0.5 keV (χ ≤ 2.2 m²/s), which matches the measured temperatures. Reaching D-D temperatures needs χ 300 to 3000 times lower. With auxiliary heating it becomes a low-field torus, and row 0 applies. | Taylor 1974 PRL 33, 1139 (UNVERIFIED); SSPX, Hudson et al., Phys. Plasmas 15 (2008) 056112 (UNVERIFIED); NRL Formulary |
| 4 | **Dense plasma focus** as a bench energy source. | Lee yield scaling Y_n = 3.2e11 I_pinch^4.5 (MA), I_pinch = 0.7 I_peak, I_peak = 1.8 MA × (E0/1 MJ)^0.5 [extrapolated from PF-1000 class]; 7.30 MeV per neutron (both branches). | Gain (fusion energy / bank energy) is **3.35e-9** at 10 kJ, **5.95e-8** at 100 kJ, **1.06e-6** at 1 MJ and **1.88e-5** at 10 MJ. Even I^4.5 scaling held to 10 MJ leaves the plant 5 orders short. r2 measured the best shot (FF-1, D-T-equivalent) at Q_eng 0.355, equal to its zero-fusion floor of 0.354. | Lee & Saw, Appl. Phys. Lett. 92 (2008) 021503 (UNVERIFIED); research/novel/r2/focus-jets-ct |
| 5 | **Bench sheared-flow Z pinch** (D-D, 1 m column, 10 µs flat-top, Bennett equilibrium, N = 1e19 /m). | Bennett T from μ0I²/8π = 2NkT. Fusion energy per metre in 10 µs against the field energy ½L'I² (b/a = 50). No losses counted. | At FuZE-like radius (0.3 mm) the ratio is **8.6e-4** (0.5 MA), **8.2e-3** (1 MA) and **1.5e-2** (1.5 MA). It reaches **1.49** only at 1.5 MA with a = 30 µm, n 3.5e27 m⁻³ and **p = 4.0e13 Pa**, which is 1.7e4 times FuZE's measured 2.4 GPa, held quiescent for 10 µs. r2 found the same wall for D-T (33 TPa needed). | Bennett 1934; research/novel/r2/sfs-pinch (FuZE pressure [measured] there) |
| 6 | **IEC / Polywell** (non-thermal recirculating ions in a 1 m well). | Fusion against Coulomb momentum-transfer per D-D encounter: σ_m = 4π b90² lnΛ (lnΛ 20, b90 = e²/8πε0E_cm). G = σ_f Q / (σ_m E_lab) is the fusion energy per unit of beam energy that scattering randomises and the driver must restore. | G = **1.25e-7** at 10 keV, **2.24e-3** at 100 keV, **2.0e-2** at 300 keV and **0.117** at 1 MeV. Ions scatter 30 to 3e9 times per fusion, so the beam is thermalised long before it fuses. That leaves a thermal plasma (row 0) or a driver that restores each ion at < 12 % return. Rider's bound is the same result with the electrons added. | Rider, Phys. Plasmas 2 (1995) 1853 (UNVERIFIED); Bosch & Hale 1992 Table IV; research/invent/rejected/c3-compact.md row 3 |
| 7 | **Bench levitated dipole** (coil radius 0.15 m at 1 T, plasma shell 0.3 to 0.6 m, β 0.5). | Dipole field B ∝ r⁻³; D-D power density at β 0.5 and 16 keV. | B is **0.125 T** at 0.3 m and **0.016 T** at 0.6 m. The whole shell makes **8.8e-3 W**, against P_min of 6.7e4 W: **7.6e6 times** short. The floating superconducting coil also needs its own cryo cycle. | LDX β (Garnier et al., Phys. Plasmas 13 (2006) 056111, UNVERIFIED) |
| 8 | **Compact HTS stellarator** (R 0.6, a 0.15, B 12 T, ι 1, ⟨β⟩ 0.05). | ISS04 τ_E = 0.134 a^2.28 R^0.64 P^-0.61 n19^0.54 B^0.84 ι^0.41; power balance at 20 keV with bremsstrahlung. | n 4.47e20, P_fus **77.5 kW**, P_br **150.3 kW**. ISS04 needs **913 MW** of heating (τ_E 1.25 ms), so Q_sci = **8.5e-5**. Even at perfect confinement P_fus/P_br = **0.516**: the same radiation ceiling as the delivered torus. | Yamada et al., Nucl. Fusion 45 (2005) 1684 (UNVERIFIED) |
| 9 | **Bench micro-ICF / MagLIF** (D-D, fuel at 1000 times solid, 200 g/cm³). | Thermal energy 3N kT of a sphere with the needed ρR, then a driver at 5 % fuel coupling [invented, MagLIF-class]. The energy scales as (ρR)³/ρ². | D-T reference (ρR 0.3, 10 keV): 3.3 kJ in the fuel, a 0.07 MJ driver. D-D (ρR 1, 30 keV): **452 kJ**, a **9.0 MJ** driver. D-D (ρR 3, 50 keV): **20.3 MJ**, a **406 MJ** driver. A bench bank (≤ 100 kJ) is 90 to 4000 times short before compression work is counted. | Atzeni & Meyer-ter-Vehn, *The Physics of Inertial Fusion* (2004) ch. 4 for D-D ρR (UNVERIFIED) |
| 10 | **Wall-confined dense D plasma** (no field, a 0.5 m, 50 keV, Spitzer electron conduction). | χ_e = 3.16 kT τ_e/m_e, τ_E = a²/5.8χ, so nτ_E ∝ n² (up to lnΛ). Solve for nτ_E = 1e21. | n τ_E is **7.5e4** at 1e20 m⁻³ and **4.8e16** at 1e26. Reaching 1e21 needs n = **1.64e28 m⁻³** at **p = 2.6e14 Pa** (2.6 Gbar) held by a wall. | NRL Formulary; Braginskii 1965 (UNVERIFIED) |
| 11 | **Thermal p-B11 at bench scale** (any confinement, T_e = T_i). | Scan T 100 to 800 keV and n_B/n_p 0.05 to 0.3 for the best P_fus/P_br. Synchrotron is left out, which favours it. | Best P_fus/P_br = **0.459** at 200 keV, n_B/n_p 0.1. Q_sci < 1 at any τ_E and any size, so bench confinement does not matter. | arXiv:2601.00241 (S-factor and Rider bremsstrahlung) |
| 12 | **Centrifugal mirror cut to 1 m.** | r2's best D-T point makes 89 kW over 20 m, and MCTrans is linear in length. Scale to 1 m and to D-D (⟨σv⟩E ratio at 10 keV and equal density). | **4.45 kW** of D-T per metre, or **19 W** of D-D per metre, against P_min of 66.7 kW. CMFX-class rotation does not give bench-length confinement. | research/novel/r2/centrifugal-mirror |

## What the table says

Three things rule out bench confinement, and they act before any transport question.

1. **Power density at the β limit.** p_fus ∝ β² B⁴ ⟨σv⟩/T². A device has to make at least P_min ≈ 67 kW, or the fixed
   bench loads alone keep Q_eng below 1. In under a cubic metre that needs B ≥ 10 T at the plasma and β of a few
   per cent or more. This rules out copper coils (rows 1 and 2, coil power over 1000 times P_fus), low-field
   devices (dipole, spheromak, ST) and short slices of long devices (row 12).
2. **The D-D radiation ceiling.** At T_e = T_i a D-D plasma radiates more bremsstrahlung than its charged products
   deposit: P_fus/P_br is about 0.5 even before synchrotron (row 8, and the delivered torus at 0.29 to 0.36).
   Better confinement cannot fix this. Only catalysed D-D (tritium and He-3 burned in place, the
   c5-catdd-classical-beta1 folder) gets over it, and that needs n τ ≥ 2e21 m⁻³ s, about classical transport at
   β ≈ 1. Thermal p-B11 is worse (row 11, 0.459).
3. **Pulsed and non-thermal routes** move the problem to driver energy. The DPF, the pinch and ICF each need
   10⁴ to 10⁵ times more stored energy or pressure than a bench can supply (rows 4, 5 and 9). IEC beams thermalise
   30 to 3e9 times faster than they fuse (row 6).

The one mechanism on this wall whose failure depends on an unmeasured number is the classical-transport FRC. It
reaches Q_eng 1 only if ion χ is at or below 0.65 times Braginskii's value at β ≈ 1, while measured FRCs sit about
450 times above it. Even then it is about 2 m long, stores about 0.2 GJ in its HTS coil and makes about 1e19 n/s.
Under the honesty rules it is labelled fails; the transport question is listed as its decisive uncertainty.
