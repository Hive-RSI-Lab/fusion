# Critique: c1-velocity-matched-channeling (wall C1, refuter)

Run: `.envs/sys/bin/python research/invent/c1-velocity-matched-channeling/refute.py` (about 4 s). It imports the
proposer's model.py and the corrected held-beam physics in research/invent/c1-held-resonant-beam/refute.py. It
reproduces the proposer's run (nominal p-B11 Q_eng 0.1266 to 0.1265).

**Verdict: killed.** The proposer's own label was "fails", and the corrections push it further down. On the corrected
host (the held beam with its refute corrections, beam energy kept in the velocity-matched window):

| Point | Q_sci | Q_eng base | Q_eng with channeling | ceiling (all confined alpha power, no loss) | no-fusion Q_eng |
|---|---|---|---|---|---|
| pessimistic | 0.0020 | 0.0127 | 0.0127 | 0.0127 | 0.0127 |
| nominal | 0.0112 | 0.0345 | 0.0345 | 0.0344 | 0.0343 |
| optimistic | 0.0239 | 0.0547 | 0.0544 | 0.0536 | 0.0532 |

Corrected nominal: Q_eng 0.034 at Q_sci 0.011. The range is 0.013 to 0.054, at Q_sci 0.002 to 0.024. Almost all of
this Q_eng is the ledger recycling drive power through the converters, which a zero-fusion run also gets (see the
held-beam critique, flaw A). Fusion adds 1e-5 to 1.5e-3 to Q_eng. Channeling adds a negative amount at every point.
The proposer had 0.1265 nominal and 0.2174 optimistic. Of that, 0.09-0.17 comes from the held-beam host flaws, and
the channeling claims add nothing.

## Flaws

### V2. The Landau sign is wrong for any isotropic alpha population (law-level; f_ch for the bucket wave <= 0)

The README gives the energy-flow sign as the decisive uncertainty. The sign follows from a theorem, so it is not
open. The bucket is a travelling wave with phase velocity v_b along B, so its resonance with the beam protons is
n = 0. For any isotropic f(|v|), the reduced distribution is F(u) = 2 pi ∫_|u|^∞ f(v) v dv. Its slope is
dF/du = -2 pi u f(u) <= 0 for every u > 0, however inverted f is in |v|. Landau power flows from particles to the
wave in proportion to +dF/du at u = v_ph (Stix, Waves in Plasmas, AIP 1992, ch. 8) [measured, textbook].

So the isotropic slowing-down alphas *absorb* bucket-wave power. They never give it. refute.py builds the
slowing-down distribution from the sampled birth spectrum and confirms dF/dv_par < 0 at all v_par > 0. Born
isotropic, the alphas become one more load on the RF drive, not a source.

The "velocity coincidence" also does no work for n = 0. Any alpha faster than v_b meets v_par = v_b at some pitch
angle, and that is 65 % of alphas at E_b 622 keV.

The only allowed route is Fisch-Rax channeling: an n != 0 resonance, finite k_perp, and a radial alpha gradient, so
that alphas move down in energy and out in radius (Fisch & Rax, PRL 69 (1992) 612). That wave is not the bucket wave.
Its power must be moved into the beam by a second resonance, which is a second parasitic channel the model leaves
out.

Effect on Q_eng: the proposer's f_ch is not available on the bucket wave. On a separate wave it is unproven and
needs the conditions in V3. Numerically the effect is below 1e-3, because the alpha power is tiny (next sections).

### V1. "2.89 MeV mean alpha" is a misread spectrum

8.68/3 MeV is an average, not a population. At the 675 keV resonance the decay is sequential, through the broad Be-8
2+ state (E_x 3.03 MeV, Gamma 1.51 MeV; Tilley et al., Nucl. Phys. A 745 (2004) 155) [measured]. Stave et al.
(Phys. Lett. B 696 (2011) 26) measured a spectrum peaked near 4 MeV that reaches about 6.7 MeV [measured].

refute.py samples the two-step kinematics with the lab boost:

| Alpha | Mean | 10-90 % range |
|---|---|---|
| primary | 4.10 MeV | 2.9-5.4 MeV |
| secondary | 2.63 MeV | 0.7-4.7 MeV |

The overall mean is 3.12 MeV, which is (Q + E_cm)/3 and checks the sampling. The maximum is 6.9 MeV.

Only 7.6 % of alphas (6.1 % of power) fall within ±5 % of v_b in speed, and 24 % (20 % of power) within ±15 %.

The cited source, Sikora & Weller, J. Fusion Energy 35 (2016) 538, exists and is a reaction-rate evaluation. It does
not give the alpha spectrum. The citation is real but supports only the Q-value.

Effect: this does not matter once V2 holds. It removes the "almost exactly the same speed" premise.

### V3. Alpha orbits leave little to channel at the corrected host

| Point | B | Gyroradius, 3.7 / 4.9 MeV alpha | Share that clears the side wall on the first orbit (f_dir) |
|---|---|---|---|
| pessimistic | 2.0 T | 13.9 / 15.9 cm (plasma radius 15 cm) | 8 % |
| nominal | 4.0 T | 6.9 / 8.0 cm | 36 % |
| optimistic | 6.0 T | about 5 cm | 100 % |

A further 13-18 % of alphas are born in the mirror loss cone, 1 - sqrt(1 - 1/R_m) [standard mirror geometry].
Fisch-Rax diffusion paths need rho_alpha << a, and here rho_alpha/a is 0.3 to 1.

refute.py uses a generous ceiling: everything that clears the wall, less the loss cone, is channelable. That ceiling
is 0.08 / 0.36 / 0.87. Channeling takes its power from the direct-conversion stream (eta_p), so it only trades
converter output for drive savings.

### V4. The host is the corrected held beam, and the threshold rule kills channeling at every point

The host corrections are carried over from research/invent/c1-held-resonant-beam/critique.md:

- derived bucket leak k_sc 18 / 12 / 5 for p on B-11, against 1.0 / 0.5 / 0.2 assumed
- hot, leaky mirror target (T_i 90-660 keV)
- mirror coil set 6.3 / 25 / 93 MW
- measured end converter eta_i 0.35-0.60 (Barr & Moir, Nucl. Technol./Fusion 3 (1983) 98)
- eta_e 0.10-0.48 [invented]
- product wall-strike geometry and gas load

Uncorrected, the corrected Q_sci optimum moves to E_b about 3.9 MeV at the optimistic point. There the beam outruns
every alpha and velocity matching is gone. refute.py therefore holds E_b at 0.58-0.73 MeV.

The proposer's rule is that channeling raises Q_eng only if Q_eng > (eta_p - eps_par eta_e) eta_rf/(1 - eps_par).
With the corrected eta_e that threshold is 0.20 / 0.35 / 0.58. The corrected host Q_eng is 0.013 / 0.034 / 0.055,
a factor 10-16 below. The drive multiplier is 1.00003 / 1.0008 / 1.0065, against a host that is short of Q_eng 1 by
a factor of 18-80.

### Smaller points

- The ceiling 1/(1 - Q_sci) and the energy bookkeeping in ledger_ch are correct. There is no double counting: the
  channeled alpha power is taken out of the direct-converter stream, and nonneutron = P_ch + P_drive.
- The proposer gives Q_eng to four digits on an [invented] f_ch and eps_par. With the sign in V2, any f_ch > 0 on the
  bucket wave is not supported, and f_ch = 0 is the defensible nominal.
- Gardner, Phys. Fluids 6 (1963) 839 is cited correctly. Hay, Schiff & Fisch, Phys. Plasmas 22 (2015) 102108 exists,
  titled "Maximal energy extraction under discrete diffusive exchange". The README's UNVERIFIED tag can be lifted.
  Both bound the free energy, and neither gives a mechanism for it.
- Stix slowing-down formula: correct as coded (A = 4, Z^2 = 4).

## Corrected numbers

| | Q_eng | Q_sci |
|---|---|---|
| nominal | 0.034 | 0.011 |
| range | 0.013-0.054 | 0.002-0.024 |
| fusion-attributable part of Q_eng | at most 1.5e-3 | |
| channeling increment | <= 0 at every point | |

## Decisive uncertainty

None that could change the verdict. The open physics question is whether a Fisch-Rax wave with n != 0 could take
alpha energy from a radial gradient in a plasma where rho_alpha/a is 0.3-1, and pass it to the beam bucket through a
second resonance. Even at 100 % efficiency it is capped at 1/(1 - Q_sci) <= 1.025 on the corrected host. It costs
direct-converter output, and it only pays once the host already has Q_eng above about 0.35.

## Cheapest experiment

Not worth running for this wall. If a host ever reaches Q_eng of about 0.5: co-propagate an H+ beam and a He++ beam
of equal speed (0.7 / 2.8 MeV, university tandem) through a slow-wave structure. Measure the energy-exchange sign
directly with a magnetic spectrometer, once with an isotropised He++ beam and once with an anisotropic one. Cost
30-80 kUSD of beam time. V2 predicts no transfer from the isotropic beam.

## Deep simulation

None (killed).
