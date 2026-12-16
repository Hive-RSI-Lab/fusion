# Critique (W6 r1, refuter): hot He-cooled Be12Ti + Li4SiO4 multiplier bed

Proposer claim: Q_eng 2.183 nominal (2.04 to 2.40), speculative. Reproduce from the repo root:

- `.envs/sys/bin/python research/invent/w6-hot-beryllide-multiplier/refute.py` imports the proposer's
  `model.py` (not edited) and reproduces 2.183 exactly.
- `refute_neutronics.py` is an OpenMC sphere using the proposer's bed materials and the r2 builders. It
  writes `refute_neutronics.json`, with 20000 particles per batch. It ran under `heavy` with the command
  in its docstring.

**Verdict: speculative.** Corrected nominal **Q_eng 2.05**, range **1.94 to 2.14**, as the 2-FPY mean.
The plant still clears the bar of 2.0 at the nominal point. The main problem is elsewhere. At the outboard
coverage the machine can actually host, **a cold 20 cm Be layer in front of the same FLiBe tank gives the
same Q_eng (2.057)**. The hot cycle, with its 1250 K, 8 MPa pebble bed, ducts and pressure boundary, so
far buys tritium-breeding margin (3-D TBR 1.22 vs 1.11), not Q_eng. Most of the claimed Q gain over ARC is
just "more beryllium", which ARC can also adopt.

## What holds up

- The neutronics reproduce. `repro_br01` gives M_bb 1.4179 and TBR 1.455, against the proposer's
  1.4156 / 1.452.
- The pure-Be12Ti TBR collapse is real (TBR 0.79, Ti capture). The proposer's answer, mixing in breeder
  pebbles, is the right one.
- Be12Ti is the right material at 1250 K. Its Be-water and Be-steam reactivity and its swelling are much
  lower than for Be metal (JAEA beryllide development for DEMO, Kawamura and co-workers, early 2000s; exact reference
  not checked here) [measured for unirradiated properties, extrapolated at fusion dose].

## Flaws and their effect on Q_eng

Each correction is applied alone to the proposer's nominal (2.183):

| # | Flaw | Correction | Q_eng effect |
|---|------|-----------|--------------|
| B1 | **Coverage.** The nominal f_cov 0.70 puts the 30 cm bed plus its plenums on the inboard, where ARC has no radial room. The inboard build is set by the TF leg (Sorbom et al. FED 100 (2015) 378, Table 1 / Fig. 1). The outboard share of the first-wall area is ~(R0 + 2a/pi)/(2 R0) = 0.61 [extrapolated]. Times wall-load peaking 1.05 to 1.15, minus the divertor and ICRF launchers, that gives 0.55. | f_cov 0.55 (0.45 to 0.62) | **-0.078**, the largest single correction |
| B2 | **Li-6 burnout of the 1 % breeder.** The bed holds only 118 kg of Li-6 at f 0.70 and burns 28 %/FPY of it. 1-D TBR therefore drifts toward the pure-Be12Ti 0.79. Q actually rises slightly, because Ti(n,g) deposits ~8 MeV more than Li-6(n,t), giving a 2-FPY mean of +0.006. But the minimum 3-D TBR falls to 1.17 at 2 FPY and **0.96 at 4 FPY**. That is a tritium self-sufficiency failure within one blanket life. (Depletion integrated in `burnup()` from the proposer's own interpolated case table [extrapolated, no spectrum feedback].) | fix: 5 % breeder pebbles (7.3 %/FPY, min TBR 1.31) | -0.016 |
| B3 | **Engineered bed.** The proposer's bed is homogeneous pebbles with no structure. A real 8 MPa He box needs stiffening/cooling plates (~8 vol% EUROFER; HCPB breeding zones carry ~10 %, as in r2 `hcpb_bz`), canisters (4 vol% SiC), inlet/outlet plenums, a 2 cm back pressure wall, and pebble fill at 0.82 of nominal [invented engineering fractions]. OpenMC: **eng_br01 M_bb 1.4168 (unchanged), TBR 1.455 -> 1.234**. eng_br01_nosteel gets TBR 1.445 back, so the loss is steel capture in the bed. eng_br05 gives M_bb 1.359 and TBR 1.439, against the homogeneous br05 at 1.376 / 1.586. More of the heat lands in the bed (12.6 to 12.9 MeV) and less in the tank. | eng_br05 stack | -0.008 (br05); TBR -0.15 1-D |
| B4 | **Anchor.** ARC's M_n 1.2 and TBR belong to ARC's own blanket, which has a 1 cm Be multiplier on the outer VV (Sorbom 2015, sec. 5.4.3). The proposer anchors 1.2 to the no-Be r2 tank, which credits the bed with multiplication ARC already has. The matching anchor is halfway to flibe90_bz100_Be2 [extrapolated]. It reproduces ARC's own 3-D TBR, 1.085 on the 0.92 mapping, against ARC's quoted ~1.08. | Be1 anchor | -0.024 |
| B5 | **Leak and tritium recirculation.** The bed's back is at 1250 K, next to a ~900 K FLiBe tank and a steel pressure wall that must stay below ~820 to 870 K (EUROFER/ODS creep [extrapolated]). That needs internal insulation like an HTGR hot duct: 5 % (3 to 8 %) leak [invented]. The ~46 g/day of tritium bred in the bed enters the 119 kg/s turbine helium directly. Permeation through hot recuperator and precooler walls needs a full-flow-fraction purification side stream plus Be/Be12Ti dust filtration: 3 MW (2 to 4) [invented]. | leak 5 %, extra 3 MW | -0.018 |

Unpriced in Q, but each one could stop the design:

- Li4SiO4 at a 1250 K bed outlet is above its usual upper limit of ~1170 to 1190 K. Above that, sintering
  and Li loss by vaporisation set in (EU HCPB design window, ~920 C for Li4SiO4; exact reference not checked here)
  [extrapolated]. The proposer's mixed bed has no temperature window per pebble type.
- Be12Ti/Li4SiO4 contact compatibility at 1250 K is unmeasured [invented].
- About 41 t of Be is needed, with dust and activation handling.

## Corrected points (2-FPY mean, 5 % breeder, engineered stack, ARC-anchored)

| point | f_cov | T_out K | dp | leak | extra MW | anchor | Q_eng | multiplication only | 3-D TBR |
|---|---|---|---|---|---|---|---|---|---|
| pessimistic | 0.45 | 1150 | 0.05 | 8 % | 4 | 2 cm Be | **1.939** | 1.911 | 1.22 |
| nominal | 0.55 | 1250 | 0.04 | 5 % | 3 | 1 cm Be | **2.051** | 1.943 | 1.22 |
| optimistic | 0.62 | 1300 | 0.035 | 3 % | 2 | no Be (proposer's) | **2.144** | 1.974 | 1.21 |

On the corrected nominal the bar is crossed at f_cov 0.438. The pessimistic point fails it.

**Same-basis comparison: cold beryllium, no hot cycle.** r2 sphere scan, FLiBe-90 tank with a Be layer in
front, at ARC temperature, on the same Be1 anchor:

| case | f_cov 0.55 | f_cov 1.0 |
|---|---|---|
| Be15 cold | 2.013 (TBR 1.15) | 2.150 |
| Be20 cold | **2.057 (TBR 1.11)** | 2.226 |
| this hot bed, nominal | **2.051 (TBR 1.22)** | n/a |

Pure Be multiplies more (M_bb 1.59 for Be20) than the breeder-diluted, structured beryllide bed (1.36).
That cancels the ~0.11 the hot extraction adds. Cold Be has its own problems: Be-metal swelling and
tritium retention at ~900 K under 14 MeV dose. Still, the hot bed's Q advantage over the obvious
alternative is zero within the error bars.

## Decisive uncertainty

Coverage, then bed behaviour at 1250 K. Q_eng is set by how much of the 14 MeV source the outboard-only
bed intercepts in 3-D: 0.55 nominal, against the proposer's 0.70. The design's viability then depends on
whether a Be12Ti + Li4SiO4 mixed bed survives 1250 K under irradiation. The risks are sintering, ratcheting
against the plates, Li4SiO4 vaporisation, and tritium release into the turbine loop.

## Cheapest experiment

Out-of-pile bench. A mixed Be12Ti + Li4SiO4 (5 %) pebble bed in a EUROFER/SiC canister at 1250 K under
8 MPa flowing He, run for 1000 to 3000 h with thermal cycling. Measure pebble-pebble sintering, crush
load, the Li4SiO4/Be12Ti interface reaction, Li loss, and pressure drop. Deuterium co-permeation through
the downstream heat-exchanger wall stands in for T. This is a furnace-scale job on existing
HCPB pebble-bed rigs. The computational question (coverage) is cheaper still (below).

## Deeper simulation (sized for 16 GB RAM, 8 GB GPU, < 1 h)

OpenMC 3-D CSG torus of ARC (R0 3.3 m, a 1.13 m, kappa 1.84), built from nested ellipse-revolved
surfaces with a parametric D-shaped plasma source. It includes:

- An outboard-only engineered bed (the eng_br05 stack: plates, plenums, pressure wall), cut by 18 port
  slots and the divertor and ICRF openings.
- The inboard FLiBe tank with ARC's 1 cm Be.

Tallies: fraction of source neutrons entering the bed, heating split (bed / tank / structure), TBR, and
bed (n,t) by poloidal angle for the burnup map. Run a matching cold-Be20 variant. About 3e6 particles on
20 threads, 3 to 4 GB RAM, ~30 to 45 min for both.

Second job, < 20 min: a porous-medium thermal-hydraulics model of one bed module, 2-D axisymmetric
finite-volume with Ergun pressure drop and Zehner-Schlunder effective conductivity, on CPU or GPU. Input is
the OpenMC volumetric heat profile. It gives the pebble-type peak temperatures (is Li4SiO4 above 1190 K?),
the pressure-wall temperature behind the insulation, and the leak fraction to replace the 5 % [invented].
