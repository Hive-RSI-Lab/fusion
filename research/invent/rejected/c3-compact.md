# C3 (bremsstrahlung at small size): mechanisms that do not reach the bar

Bar: whole-plant Q_eng > 1 for a device about 1 m or smaller, built for D-D or aneutronic fuel.

Numbers come from `.envs/sys/bin/python research/invent/rejected/c3_compact_calcs.py` (about 1 s). D-D
reactivity uses the Bosch-Hale fit (Bosch & Hale, Nucl. Fusion 32 (1992) 611; the script integrates the Table IV
S-factor and checks it against the kit at 10 and 50 keV to about 1%). Bremsstrahlung is the Rider form with the
e-e term (arXiv:2601.00241 eq. 10). Ion-electron exchange and the Coulomb log are NRL Formulary. Beam slowing
uses Stix drag with τ_s = 6.27e8 A Te^1.5/(n_cm ln Λ) (Stix, Plasma Phys. 14 (1972) 367). Free-free opacity and
emission follow Rybicki & Lightman, *Radiative Processes in Astrophysics* (1979), eqs. 5.18b and 5.20, Gaunt
factor 1.2. Synchrotron uses the Albajar et al. fit, Nucl. Fusion 41 (2001) 665. All of these are in
research/invent/common/physics.py.

Citations marked UNVERIFIED were given from memory and not reopened this round.

**The wall's two survivors are delivered and both fail.** research/invent/c3-electron-lag-pinch (Q_eng 0.073,
all fusion-off floor) shows that cold electrons at bench density are an exchange sink about 100 times larger than
the bremsstrahlung they save. It also finds that a bench D-D burn whose charged products escape has a
radiation-limited Q_sci ceiling of 1.65, against the 18.7 the bank ledger needs. research/invent/c3-xray-tpv-blanket
(Q_eng 0.436 at an assumed host Q_sci 1 and 5 MW) shows that a W shell with TPV cells turns bremsstrahlung into
electricity at 0.32. It needs ≥ 0.5 MW of non-neutron power to get hot, and the cells see 1e15 n/cm² in seconds.

## Rejected mechanisms

| # | Mechanism | Calculation | Ruling-out number | Sources |
|---|---|---|---|---|
| 1 | **Electron flush**: hold Te << Ti in steady state by removing electron heat (divertor, biased end plates, electron extraction), so the plasma radiates less. | Steady state at fixed Ti. Every watt the ions give the electrons is lost, so the loss is P_ie + P_br. Scan Te for the best P_fus/(P_ie + P_br) at Ti 20/50/100/200 keV. | The best ratio is always at Te ≈ Ti: 0.564, 1.289, 1.680 and 1.551 (the last at Te 187 keV). At Te = Ti/10 it is 0.0013, 0.0081, 0.0255 and 0.0658. Flushing electrons cuts the ratio by 24 to 430 times. The exchange rate grows as (Ti − Te)/Te^1.5 while bremsstrahlung falls only as √Te. | NRL Formulary; Rider (arXiv:2601.00241); Bosch & Hale 1992 |
| 2 | **Hot-ion mode with perfectly confined electrons**: Te is set by P_ie = P_br alone, the best case for D-D at any size. | Solve P_ie(Te, Ti) = P_br(Te) and take P_fus/P_br. Then put that state in a 1 m torus (R 0.3, a 0.2, κ 1.5, β 0.5, flat profiles, R_w 0.9) and add synchrotron. | P_fus/P_br peaks at 2.49 (Ti 200 keV, Te 129 keV). In the 1 m torus, at n 1e20 (B 5.15 T): P_fus 96.8 kW, charged 64.3 kW, bremsstrahlung 38.8 kW, synchrotron 1.32 MW. At n 1e21 (B 16.3 T): P_fus 9.68 MW, synchrotron 96.6 MW. Synchrotron is 10-14 times P_fus and 25-34 times bremsstrahlung. Charged − brems − sync is −1.29 MW and −94 MW, so there is no ignition at any τ_E. | Albajar et al., NF 41 (2001) 665, [extrapolated] to R/a 1.5; research/novel/r2/hot-ion-dhe3 |
| 3 | **Non-thermal beam into a D plasma** (the electron energy balance of every beam, IEC or fast-ion scheme): one fast D slowing down on target D. | Fusion energy per beam-ion energy, G = ∫ n σ v q dE/(dE/dt) / E0, with Stix drag on electrons and ions. G does not depend on n. Grid: E0 30-9000 keV, Te 0.01-100 keV. | Best G is 1.10e-6 at Te 10 eV (fusor-like), 7.53e-4 at 1 keV, 1.72e-2 at 10 keV and 0.222 at Te 100 keV with E0 6 MeV. Even with electrons at 100 keV, which radiate and cost confinement themselves, a fast deuteron returns at most 22% of its energy. Recirculating ions would have to avoid the electrons, which is IEC; IEC's measured Q is about 1e-5 (research/novel/r1). | Bosch & Hale 1992 Table IV; Stix 1972 |
| 4 | **Trap the bremsstrahlung by opacity**: make the D plasma optically thick to its own free-free radiation, so a small device keeps its photons. | Rosseland-mean free-free opacity (R&L eq. 5.20, g 1.2); set κ_R L = 1. | At T 10 keV, L 1 m: n 2.87e31 m⁻³, 480 times solid D2, pressure 9.2e16 Pa. At L 1 cm: 4800 times solid. At L 0.1 mm: 4.8e4 times solid. At 50 keV, L 1 m: 8000 times solid, 7.7e18 Pa. Only ICF-class compressed fuel (more than 10³ times solid, more than MJ drivers) is thick. A 1 m bench device is 10¹⁰ times too dilute. | Rybicki & Lightman 1979 eq. 5.20 |
| 5 | **Plasma-frequency cutoff**: photons below ω_p cannot propagate, so make ħω_p ≥ Te and suppress the spectrum. | n_e = ε0 m_e (Te/ħ)²/e². | Te 10 keV needs n_e 7.25e34 m⁻³ (1.2e6 times solid D2). Te 50 keV needs 1.81e36 m⁻³ (3.0e7 times solid). That is white-dwarf density. | standard dispersion relation |
| 6 | **Landau quantisation**: make ħω_ce ≥ Te so electrons sit in the lowest Landau level and cannot radiate continuum. | B = m_e Te/(ħ e). | Te 10 keV needs B 8.64e7 T. Te 50 keV needs 4.32e8 T. The strongest lab fields are about 1e3 T (destructive). That is magnetar territory. | standard |
| 7 | **X-ray photonic band gap or Purcell suppression** around the plasma, to forbid emission in the bremsstrahlung band. | At hard X-ray energies the refractive-index contrast is δ about 3e-5, so the gap width is about 2δ in relative frequency. Take the share of a 20 keV bremsstrahlung spectrum (dP/dν ∝ e^(−hν/kT)) in a gap at hν = kT. | Gap width 6e-5. Fraction of the spectrum suppressed is at most 2.2e-5, and only for photons along the crystal axes. | X-ray optics δ ~ 1e-5 to 1e-4 (Als-Nielsen & McMorrow, *Elements of Modern X-ray Physics*, 2011, UNVERIFIED) |
| 8 | **Replace the electrons by D⁻ ions**: a negative-ion neutraliser has no light radiator. | D⁻ lifetime against electron detachment by D⁺ and D⁰ impact at 20 keV, n 1e20, with σ_det about 1e-19 m², against the D-D fusion time per ion. | D⁻ lives 5.9e-8 s. One D-D fusion per ion takes 2.0e3 s. The ratio is 3.0e-11. The ions detach long before they could fuse, which returns the electrons. | σ_det order of magnitude (Barnett, ORNL-6086 atomic data, UNVERIFIED) [extrapolated] |
| 9 | **Pure-ion (non-neutral) plasma**: no electrons at all, so no bremsstrahlung. | The Brillouin limit sets the density: n_B = ε0 B²/(2 m_i). Take the D-D power at 50 keV in 0.5 m³. | n_B is 1.32e15 at 1 T, 1.32e17 at 10 T and 1.19e18 m⁻³ at 30 T. D-D power is 5.4e-6 W, 0.054 W and 4.36 W respectively, against about 4.5 kW of bench balance of plant (c3-electron-lag-pinch). Q_eng < 1e-4 even at zero heating power. | Brillouin limit (Davidson, *Physics of Nonneutral Plasmas*, 2001, UNVERIFIED) |
| 10 | **Reflect bremsstrahlung back into the plasma** with mirrors (the X-ray counterpart of synchrotron wall reflection). | Free-free absorption coefficient (R&L 5.18b) at n 1e21, T 20 keV, hν = T. | Absorption length 6.14e19 m. One pass through 1 m absorbs 1.6e-20. A perfect mirror would need about 1e20 bounces, and real normal-incidence X-ray mirrors reflect less than 0.1 above about 1 keV. Reflection cannot return bremsstrahlung to an optically thin plasma. | Rybicki & Lightman 1979 eq. 5.18b |
| 11 | **Cold multilayer photoelectric X-ray converter**: thin high-Z foils emit photo- and Auger electrons that are collected at a voltage. It works at any power, unlike TPV. | A foil one electron range thick (W, R_csda about 5e-4 g/cm², μ/ρ about 93 cm²/g at 20 keV) absorbs 1 − e^(−μρt) of the beam. Per absorbed photon, the collected fraction is (escape ½) × (energy kept on escape ½) × (single-voltage collection ½) = 0.125. | Each foil absorbs 0.046. The electrical yield is at most 0.125 of photon power. With the foil heat still sent to the heat engine, the gain over the engine alone is +0.113 (eta_th 0.1) or +0.100 (eta_th 0.2) of the photon power, which is a few percent of P_fus at Q_sci ≤ 1. It cannot close a device whose Q_eng is 1e-2 to 1e-1. | NIST XCOM and ESTAR values from memory (UNVERIFIED); research/novel/r1/direct-conversion.md |
| 12 | **Thermal p-11B at any size**, the aneutronic route the wall asks about. | Rider bremsstrahlung, Te = Ti, p:B 5:1 (Z_eff 3). Scan Ti. | Best P_fus/P_br is 0.42 at 220 keV. In hot-ion mode with NRL exchange it is 0.85 (Rider) or 0.95 (Stott) (research/novel/r2/hot-ion-dhe3), and 0.871 in c3-xray-tpv-blanket. Even depositing every charged product, Q_sci > 1 needs P_tr < 0.74 P_br, and Q_eng > 1 with a TPV shell needs P_tr < 0.22 P_br (n_e τ_E ≥ 1.3e22). In a 1 m magnet, synchrotron at Te 159 keV is a further 5.6-23 times P_br (c3-xray-tpv-blanket). | arXiv:2601.00241 S-factor and eq. 10; research/novel/r2/hot-ion-dhe3 |

## What the table says

Bremsstrahlung is not the loss that limits a bench D-D device. At the densities and sizes an individual can
reach (n·τ_E ≲ 1e18, T ≲ 10 keV), transport and ion-electron exchange are 10² to 10⁶ times larger. Every scheme
that cools or removes electrons to cut radiation raises the exchange loss by more than it saves (rows 1 and 3, and
c3-electron-lag-pinch). Every scheme that suppresses or recaptures the photons needs densities or fields 10⁶ to
10¹⁰ beyond a bench (rows 4-7 and 10). Every scheme that removes electrons altogether collapses the fusion
density (rows 8-9). Where bremsstrahlung does bind, at Ti ≳ 100 keV for D-D and Ti ≈ 300 keV for p-11B, a 1 m
magnetic device loses 5-34 times more to synchrotron than to bremsstrahlung (rows 2 and 12). Converting the
radiation better (row 11, c3-xray-tpv-blanket) only multiplies a gain that bench devices do not have.
