# C2 (grid and electrode loss and heating): mechanisms that do not reach the bar

Bar: whole-plant Q_eng > 1 for a device about 1 m or smaller, built for D-D or aneutronic fuel.

Numbers come from `.envs/sys/bin/python research/invent/rejected/c2_compact_calcs.py` (under 1 s). It imports
three things from research/invent/c2-current-shielded-grid/model.py: the D-D cross-section (Bosch & Hale,
Nucl. Fusion 32 (1992) 611, Table IV), the D+ + D2 charge-exchange curve (Barnett 1990, ORNL-6086, +-30 %
[extrapolated]) and the D-in-D2 stopping. The reactivities come from research/invent/common/physics.py.

**One bench-scale fact sets the bar for every row.** In a bench thermal plant every watt that goes in ends as
heat, and it can be recycled at eta_th:

Q_eng <= eta_th eta_s (1 + Q_sci)

With a small ORC at eta_th 0.08 (Quoilin et al., Renew. Sust. Energy Rev. 22 (2013) 168) and an 0.85 supply,
Q_eng = 1 needs **Q_sci >= 13.7**. A 2 kW bench balance of plant also needs **P_fus >= 25 kW**, even if the
input power cost nothing.

**The delivered mechanisms all fail:**

- research/invent/c2-current-shielded-grid has Q_eng 6.8e-6. The grid wires carry kA currents that turn
  ions away magnetically. The passes rise, but charge exchange and MW coils remain.
- research/invent/c2-kingdon-counterorbit has Q_eng 1.5e-7 and Q_sci 6.9e-8. The space-charge cap on the
  line charge of a grid-free Kingdon trap allows only nW of fusion.
- research/invent/c2-penning-space-charge-cap has Q_eng 3.6e-3. That is a fusion-off floor; Q_sci is
  2.0e-13. The Brillouin limit caps a Penning virtual cathode at P_fus <= 5.6e-4 W, even at 300 kV and 10 T.

The rows below are the other routes around the grid.

## Rejected mechanisms

| # | Mechanism | Calculation | Ruling-out number | Sources |
|---|---|---|---|---|
| 1 | **A perfect or absent grid in a gas-target fusor, at any voltage up to 1 MV.** Infinite passes; only beam-on-gas physics remains. | The yield per ion is independent of density. Before the first charge exchange it is Y = 2 sigma_DD / sigma_cx. A thick target, which counts the fast neutral after charge exchange until it stops, gives Y = integral of 2 sigma_DD / eps_stop dE. Q_sci = Y E_DD / E. Scanned from 20 to 1000 keV. | Thick-target Q_sci is 4.3e-6 at 60 keV, 3.6e-5 at 300 keV and **8.3e-5 at 1 MeV, the best case**. Before the first charge exchange it is 7.6e-9 at 60 keV and at most 4.3e-7 (at 600 keV). The best case is **1.7e5 short of 13.7**. Removing the grid cannot help: the gas the ions pass through stops them 1e5 times faster than they fuse. | Bosch & Hale 1992; Barnett 1990 ORNL-6086 [extrapolated]; stopping from Bethe and Lindhard-Scharff, as in the c2-current-shielded-grid README |
| 2 | **Radiation-cooled tungsten grid run at 3000 K** (no water feed). | Wire surface = pi (1 - T) 4 pi r_g^2 at T = 0.95. The grid sheds eps sigma T^4 with eps = 0.35. At 20 or more passes nearly all the ion power ends on the grid, so P_in <= P_rad. Then P_fus <= Q_sci,ceiling(60 keV) x P_rad. | Grid radius 2.5 / 5 / 10 cm sheds 2.0 / 7.9 / 31.7 kW. P_fus <= **8.6e-3 / 3.4e-2 / 0.14 W**, against the 25 kW needed. Even a 10 cm grid that never melts is 1.8e5 short. | Stefan-Boltzmann; W total emissivity of about 0.35 at 3000 K (Touloukian & DeWitt 1970, TPRC vol. 7, UNVERIFIED); row 1 |
| 3 | **Pulsed grid**: let the grid's heat capacity absorb each pulse, then cool between pulses. | 5 cm grid, T = 0.95, 1 mm wire, so 1.23 cm^3 of W. rho c_p = 19300 x 150 J/(m^3 K), heated from 300 to 3000 K. | It stores **9.6 kJ per pulse**. Average power is still the row 2 radiative limit (7.9 kW). Q_sci per pulse is the same density-free yield as row 1. Pulsing moves the melt limit in time but adds no fusion per joule. | CRC Handbook W properties [measured]; row 1 |
| 4 | **Actively cooled, liquid-metal or sacrificial grid**: heat removal is no longer a limit. | At the best row 1 ceiling, the input for P_fus = 25 kW is 25 kW / Q_sci. Q_eng is bounded by eta_th eta_s (1 + Q_sci). | Input **3.0e8 W** for 25 kW of fusion. Q_eng <= **0.068**, and that bound comes from recycling the input heat; fusion supplies 8.3e-5 of it. A metal vapour or ablating grid also raises the neutral density, which shortens the charge-exchange path; that is not counted here. | row 1; Quoilin et al. 2013 |
| 5 | **Suppress secondary electrons at the cathode** (biased shields, low-gamma coatings, magnetic electron traps). | Each ion that strikes the cathode releases gamma electrons, which the full potential accelerates outward. Removing them reduces the input power by at most a factor of 1 + gamma. | For gamma = 1 / 2 / 3, the nominal plain fusor's Q_sci rises from 4.3e-9 to **8.6e-9 / 1.3e-8 / 1.7e-8**. That is a factor of at most 4, against the 3e9 needed. | Baragiola 1993, NIM B 78, 223 (gamma of order 1-3 for keV-100 keV H on metals); c2-current-shielded-grid model |
| 6 | **Bench copper Polywell**: six copper coils (R 0.15 m) form a magnetic grid that holds an electron well (10 kV, T_e 10 keV). | Coil power is 6 rho (NI)^2 2 pi R / A, with NI = 2RB/mu0 and a 5 x 5 cm copper section at 0.7 fill. The electron density is held at beta = 1. Electron loss goes through 14 point cusps with hole radius rho_e, at a flux of n v / 4 divided by a wiffle-ball factor G. Ions sit at n_e and T_i 5 keV inside r 0.1 m. | The cusp loss at G = 1 is **33 MW at every B**, because n is proportional to B^2 and the hole area to 1/B^2. At G = 100 it is 333 kW. The coils draw 31.7 kW at 0.1 T, 285 kW at 0.3 T and 3.2 MW at 1 T. The best case is 1 T with G = 100: P_fus 13.7 W and **Q_sci <= 4.1e-5**. Q_eng is then only the heat-recycle floor below eta_th eta_s = 0.068, and fusion supplies about 4e-5 of the gross. | Bussard 1991, Fusion Technol. 19, 273; Krall 1992, Fusion Technol. 22, 42; Haines 1977, Nucl. Fusion 17, 811 (cusp hole width of order a gyroradius); G = 100 [invented], generous |
| 7 | **Electrostatic ion-beam trap** (Zajfman type): D+ bounces between two electrostatic mirrors, with no electrode in the beam path. | The beam's own potential, e n r_b^2 / (4 eps0), must stay below a small fraction f of V, or the mirrors defocus it. Counter-moving halves give E_cm = E_lab. L 0.4 m, 30 kV. | n = 6.6e16 m^-3 at r_b 1 mm with f 1 %, and 2.2e16 at 3 mm with f 3 %. P_fus = **3.7e-9 W** in both cases, because P is proportional to f^2 / r_b^2 x r_b^2. That is 7e12 short of 25 kW. | Zajfman et al. 1997, Phys. Rev. A 55, R1577; f [extrapolated] from the stored-current limits of electrostatic traps |
| 8 | **Electron Orbitron**: a positive central wire, with orbiting electrons whose space charge forms the ion well. | The well cannot be deeper than the potential the electron line charge itself makes: lambda = 2 pi eps0 Phi / ln(R / r_w), with R 0.1 m and r_w 1 mm. The mean n_e follows from that. Ions are placed at n_e and T_i = Phi/4. | P_fus = **2.7e-11 W/m at 30 kV and 3.9e-9 W/m at 100 kV**. This is the same space-charge cap as the Kingdon trap, with the signs reversed, and electrons striking the wire add a further loss. | Same bound as research/invent/c2-kingdon-counterorbit; Gauss's law |
| 9 | **Counter-streaming D beams in a Penning-Malmberg trap**: magnetic and electrostatic confinement only, no grid. | A single-species plasma is held radially only up to the Brillouin limit n_B = eps0 B^2 / (2 m_D). Two 50 keV beams (E_cm 100 keV), each at n_B / 2, in r 5 cm x 0.5 m. | n_B = 1.3e15 m^-3 at 1 T and 1.3e17 at 10 T. P_fus = **3.1e-8 W at 1 T and 3.1e-4 W at 10 T**, 8e7 short. Neutralising the beams with electrons removes the Brillouin cap. But the device then becomes a quasi-neutral mirror plasma, and the beam-on-electron drag from row 3 of rejected/c3-compact.md applies. | Davidson 2001, Physics of Nonneutral Plasmas, ch. 3; Dubin & O'Neil 1999, Rev. Mod. Phys. 71, 87 |

## What the wall reduces to

Grid loss is not the controlling wall at bench scale. With the grid removed entirely, charge exchange and
stopping in the fill gas hold Q_sci at or below 8e-5 (row 1). Every grid-free well that holds its charge
with fields alone has a space-charge cap on fusion power:

- Kingdon trap: line charge
- Orbitron: line charge
- electrostatic ion-beam trap: beam potential
- Penning trap: Brillouin limit

That cap is between 1e-11 and 1e-3 W across the bench parameter range. A neutral plasma escapes the cap but
brings back the electron losses that walls C3 and C4 treat.
