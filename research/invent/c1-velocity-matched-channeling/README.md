# c1-velocity-matched-channeling: let the p-B11 alphas hold the proton beam

Wall C1 (ion collisional relaxation, Rider's bound). Kind: **multiplier** on research/invent/c1-held-resonant-beam
(the "held beam", called M2 below). Fuel: p-B11. Size: the M2 device, 1.0 m (plasma radius 0.15 m, length 0.6 m).
**Label: fails.** At every point channeling *lowers* Q_eng a little: 0.1266 to 0.1265 at the nominal point,
0.2218 to 0.2174 at the optimistic point. At the hard ceiling, where every alpha watt is channeled with no
loss, Q_eng is 0.1242 and 0.2051.

Run: `.envs/sys/bin/python research/invent/c1-velocity-matched-channeling/model.py` (about 3 s). It imports the
M2 model, so the plasma, drag, coil and balance-of-plant numbers are the same as M2's.

## The mechanism

Rider's cost of a non-thermal state is the power needed to hold it against Coulomb drag. M2 holds a proton beam
at the p-B11 resonance with an RF bucket: a wave whose phase velocity equals the beam velocity, fed from the wall
plug. Most of what remains of M2's wall-plug power is the RF that replaces drag losses.

The coincidence used here: a p-B11 alpha is born with a mean energy of 8.68/3 = 2.89 MeV, so its speed is
1.181e7 m/s. A proton at that speed has 728 keV. M2's best p-B11 beam energy is 613-661 keV, which is
v_b/v_alpha = 0.917-0.953. Alphas and beam protons therefore have almost the same speed, and a wave with phase
velocity near v_b resonates with both. In principle the wave could take energy from the alphas as they slow down
(alpha channeling, Fisch & Rax 1992) and hand it to the beam protons in the bucket. The fusion products would then
pay part of Rider's holding cost, and no one seems to have written this up for a velocity-matched p-B11 beam.

How it could escape the second law: the alphas are a population inversion in energy (born at 2.9 MeV, slowing
down), so they carry free energy. A wave that moves alphas down in energy and out in radius, while moving
protons up in energy, does not sort a thermal plasma. Its ceiling is the Gardner free energy of the alpha
distribution, which is at most the alpha power (Gardner, Phys. Fluids 6 (1963) 839; Hay, Schiff & Fisch,
Phys. Plasmas 22 (2015) 102108, UNVERIFIED). So f_ch ≤ 1.

## Physics chain (numbers from model.py)

1. **Speed match.** Mean alpha energy 2.89 MeV, v 1.181e7 m/s, proton match 728 keV. M2's optimum is E_beam
   661 keV (pessimistic and optimistic, v_b/v_alpha 0.953) and 613 keV (nominal, 0.917). A wave whose phase
   velocity sits in the overlap of the beam and the alpha slowing-down distribution is kinematically allowed.
2. **Alpha confinement.** The alpha gyroradius is 12.5 / 6.3 / 4.1 cm at B 1.95 / 3.90 / 5.97 T, against a plasma
   radius of 15 cm. At the pessimistic point the alphas are barely confined. Alpha slowing on electrons
   (Stix τ_s = 6.27e8 A Te^1.5/(Z² n_cm ln Λ)) takes 479 / 268 / 384 ms. Channeling must take the energy faster
   than that, which needs a wave amplitude the model does not compute.
3. **Power available.** The alpha (charged-product) power is small next to the drag losses it would replace,
   because the M2 Q_sci is 0.0015 / 0.032 / 0.132. With f_ch = 0.03 / 0.10 / 0.30 and parasitic wave loss
   eps_par = 0.5 / 0.3 / 0.1, the alpha power moved into the beam is 0.01449 / 3.081 / 127.5 kW against
   P_abs = 625.5 / 1384 / 3586 kW.
4. **Multiplier on the drive.** The drive multiplier is 1/(1 − f_ch(1 − eps_par) Q_sci): 1.0000 / 1.0022 / 1.0369.
   Its ceiling is 1/(1 − Q_sci) = 1.0015 / 1.0328 / 1.1516. On wall-plug drive, Q_sci goes from 0.0318 to
   0.0319 (nominal) and from 0.1316 to 0.1365 (optimistic).
5. **Why it lowers Q_eng (the channel the invention creates).** In M2 the alpha power already makes electricity
   through the proton/alpha direct converter at eta_p. Each alpha watt channeled into the beam saves
   (1 − eps_par)/eta_rf of wall-plug recirculation: 1.250 / 1.167 / 1.125 W(e). It also removes
   eta_p − eps_par·eta_e of gross electric: 0.150 / 0.350 / 0.630 W(e). Since Q_eng = gross/recirc, channeling
   raises Q_eng only when Q_eng is already above the ratio, 0.120 / 0.300 / 0.560. M2's base Q_eng
   (0.08185 / 0.1266 / 0.2218) is below it at every point. Recycling fusion power into the drive only pays in a
   plant that is already near or above breakeven.
6. **Self-sustained holding is forbidden.** The best p-B11 held beam anywhere in M2 has Q_sci 0.445 (τ_e → ∞, other
   inputs optimistic, E_beam 661 keV, Te 70 keV). Holding the beam with no wall-plug drive needs
   f_ch(1 − eps_par) ≥ 1/Q_sci = 2.25 > 1, above the Gardner ceiling. At that point the drive-multiplier ceiling is
   1.801, and Q_eng goes from 0.08859 to 0.05976 at f_ch = 1.

## Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| p-B11 Q-value 8.68 MeV, three alphas | 2.89 MeV mean | Standard kinematics; Sikora & Weller, J. Fusion Energy 35 (2016) 538 (UNVERIFIED) | [measured] |
| Held-beam plasma, drag, coils, BOP, eta_rf, eta_p, eta_i, eta_e, eta_th | as M2 | research/invent/c1-held-resonant-beam/README.md | as tagged there |
| Fraction of alpha power channeled, f_ch | 0.03 / 0.10 / 0.30 | Fisch & Rax, PRL 69 (1992) 612 (concept, tokamak); no p-B11 or velocity-matched case known | [invented] |
| Parasitic loss of wave power to electrons/background, eps_par | 0.5 / 0.3 / 0.1 | none | [invented] |
| Upper bound on channeled power, f_ch ≤ 1 | 1 | Gardner 1963; Hay, Schiff & Fisch 2015 (UNVERIFIED) | [extrapolated] |
| Alpha slowing time τ_s | Stix formula | Stix, Plasma Phys. 14 (1972) 367 | [measured] |
| Coulomb log ln Λ_e | NRL | NRL Formulary, research/invent/common/physics.py | [measured] |
| Wave launcher idle load | 0.5 kW | none | [invented] |
| Lost wave power to electron end loss | recovered at eta_e | as M2 | [invented] |

## Ledger result

| Point | Q_sci (base) | Q_eng base | Q_eng with channeling | Q_eng at Gardner ceiling |
|---|---|---|---|---|
| pessimistic | 0.002 | 0.08185 | 0.08183 | 0.08179 |
| nominal | 0.032 | 0.1266 | 0.1265 | 0.1242 |
| optimistic | 0.132 | 0.2218 | 0.2174 | 0.2051 |

The dominant loads are unchanged from M2. At the nominal point they are the copper coils (3790 kW), heating and
drive (2302 kW), coil cooling water (113.7 kW) and BOP cooling (30.74 kW). At the optimistic point: coils
8874 kW, drive 4324 kW. Channeling cuts the drive term by a few percent at most and does nothing to the coils.

## Sensitivity

No single input lifts this above M2. Channeling helps only once the base Q_eng is above
(eta_p − eps_par·eta_e)·eta_rf/(1 − eps_par). That needs either a much worse direct converter (eta_p → 0) or a
host already near Q_eng 0.3-0.6. With eta_p = 0 (no alpha direct converter), channeled alpha power would be pure
gain, but the multiplier would still be capped at 1/(1 − Q_sci) ≤ 1.15 at the optimistic point. For any held beam
in M2 the cap is ≤ 1.80, against the factor 4.5-8 that M2 is short of the bar.

## Decisive uncertainty

Whether a single wave can resonate with both 2.9 MeV alphas and 0.6-0.7 MeV protons at the same phase velocity
with the right energy-flow sign. Alphas must lose energy and protons gain it, so in Landau terms the alpha
distribution must have a positive slope (inverted) at the phase velocity while the beam bucket holds protons.
This is not modelled. It would only matter for a host that already has Q_eng ≳ 0.3, which no compact held-beam
point reaches.

## Cheapest experiment

None is worth running for this wall: the ledger kills it before any physics question. For a host that someday
reaches Q_eng ≳ 0.5, the first test would be a velocity-matched wave-particle energy transfer between two ion beams
of equal speed and different charge-to-mass (for example 0.7 MeV H+ and 2.8 MeV He++ from a tandem accelerator)
crossing a slow-wave structure. Beam time at a university tandem plus a slow-wave insert costs roughly
30-80 kUSD.

## Label

**fails.** The mechanism is physically allowed (the alphas carry free energy and velocity matching is real), but
recycling fusion power into the holding drive is capped at 1/(1 − Q_sci), and it costs gross electric from the
direct converter. It lowers Q_eng at all three points.
