# Critique (W6 r1, refuter): toroidal field-aligned Li heat-pipe outboard blanket

Proposer claim: Q_eng 2.065 nominal (1.90 to 2.21), speculative. Run from the repo root:
`.envs/sys/bin/python research/invent/w6-field-aligned-heatpipe/refute.py`. It imports the
proposer's `model.py` without editing it. It reproduces 2.065 exactly, then reruns the same ledger chain with the corrections below.

**Verdict: speculative.** Corrected nominal **Q_eng 1.98**, range **1.82 to 2.17**. If the tritium breeding
ratio is restored with a 1.3 m zone and FLiBe behind the condensers, the nominal is 2.01 (3-D TBR 1.065).
The best estimate sits on the bar of 2.0, not above it. None of the flaws breaks a physical law. The
mechanism does not die, but it has not been shown to beat ARC.

## What holds up

- Toroidal orientation is the right choice. The mean wick flow along B_t sees only B_p (about 0.63 T)
  across it, so the bank-average MHD drop (582 Pa) is small. This checks out with the proposer's
  formulas (Mueller and Buehler 2001, conducting-wall limit).
- The vapour side has large margins. Bank-average flux is 3.8 MW/m2 against a sonic limit of 159 MW/m2
  (Busse 1973). Even 5x at the front pipes (19 MW/m2) stays below it.
- The cycle model is the W7 helium Brayton with eps 0.87 fitted to ARC's quoted points. That is consistent
  with the W7 baseline, though TIT 1350 K extrapolates past ARC's highest quoted point (1200 K outlet).

## Flaws and their effect on Q_eng

Each correction is applied alone to the proposer's nominal (2.065):

| # | Flaw | Correction | Q_eng effect |
|---|------|-----------|--------------|
| C1 | **Coverage.** f_cov 0.52 means 52 % of all blanket neutrons enter heat pipes, from an outboard-only bank. The outboard area share of an ARC-shaped wall is about (R0 + 2a/pi)/(2 R0) = 0.61 [extrapolated]. The proposer's own F_PORT = 0.25 gives a quarter of that to condenser gaps, which leaves 0.46. Wall-load peaking adds about 10 % [extrapolated]. The divertor and ICRF launchers sit on the outboard too. | f_cov 0.45 (0.40 to 0.50) | -0.030 |
| C2 | **Condenser gaps are counted as FLiBe.** The 18 port gaps, 0.43 m each (36 condensers plus adiabatic walls), make up 15 % of blanket neutrons (f_cov x F_PORT/(1 - F_PORT)). The ledger books them as ordinary ARC tank with M 1.2 and TBR 1.126, but they hold TZM condensers and helium manifolds. | gap M 1.10, 40 % caught hot, 1-D gap TBR 0.4 (0.2 to 0.7) [invented] | +0.014 on Q, but **3-D TBR 1.083 -> 0.967** |
| C3 | **Surface heat share.** f_surf 0.25 of alpha + auxiliary power on 45 % of the wall needs about half of it radiated, and spread evenly. A core radiated fraction of 0.3 to 0.5 [extrapolated] gives 0.13 to 0.23. | f_surf 0.15 (0.10 to 0.20) | -0.013 |
| C4 | **No heat-leak term.** A 1 m zone at 1400 K sits against a ~900 K FLiBe tank and port walls. Radiation across shields is 20 to 40 kW/m2 on 113 m2, plus side walls and supports. | leak 5 % (3 to 10 %) of P_hot [invented] | -0.013 |
| C5 | **Tritium in sealed pipes.** About 50 g/day of T is bred inside the Li at 1400 K. Li holds T as LiT (Veleckis et al. 1974, J. Phys. Chem. 78, 1933), and hot Mo/TZM is very permeable to hydrogen (Steward 1983, UCRL-53441). So each pipe needs a flowing Li bleed to a getter loop, and T will permeate through the condensers into the turbine helium. Purification also has to pull He (0.2 mmol/s) out of 36 condenser ends. | extra recirculating 4 MW (2 to 6) [invented] | -0.028 |
| C6 | **Front pipes dry out.** The bank-average wick margin of 3.27 hides a gradient. Heating falls as exp(-x/0.20 m) over 1 m, so the front pipes carry ~5x the mean heat per unit cross-section (T_BZ/LAMBDA_H). Flow through a tortuous wick also crosses B at the pore scale: pore Hartmann number about 1.3, Hartmann channel factor Ha^2/(3(1 - tanh Ha/Ha)) = 1.7 on crossing segments, so Darcy x1.35 [extrapolated]. Front-pipe margin: **0.65** (5x only), **0.51** (with pore MHD). Below 1 the wick dries out at the plasma-facing wall. Giving the front 20 cm 2.5x the wick share restores 1.28. That wick displaces Li and vapour in the best-breeding layer, so TBR drops further. The cost is unquantified (no OpenMC case). | feasibility; fixable by grading | not in Q (adds to the TBR problem) |
| C7 | **Anchor.** ARC's M_n 1.2 and TBR belong to ARC's own blanket, which has a 1 cm Be multiplier on the outer VV (Sorbom et al. FED 100 (2015) 378, sec. 5.4.3). The proposer anchors 1.2 to the no-Be r2 tank. The matching anchor is halfway to flibe90_bz100_Be2 [extrapolated]. It reproduces ARC's own 3-D TBR, 1.085 on the 0.92 mapping, against ARC's quoted ~1.08. | M_ref 1.148, TBR_ref 1.179 | -0.018 |

All together (corrected points, `refute.py`):

| point | f_cov | f_surf | leak | extra MW | gap (M, hot share, TBR) | anchor | T_sat | Q_eng | 3-D TBR |
|---|---|---|---|---|---|---|---|---|---|
| pessimistic | 0.40 | 0.10 | 10 % | 6 | 1.05, 0.3, 0.2 | 2 cm Be | 1300 K, hp100_f30 | **1.816** | 0.968 |
| nominal | 0.45 | 0.15 | 5 % | 4 | 1.10, 0.4, 0.4 | 1 cm Be | 1400 K | **1.980** | 0.996 |
| optimistic | 0.50 | 0.20 | 3 % | 2 | 1.15, 0.6, 0.7 | no Be | 1500 K, hp130_f50 | **2.165** | 1.047 |
| nominal, TBR restored (1.3 m zone, gap TBR 0.7) | 0.45 | 0.15 | 5 % | 4 | 1.10, 0.4, 0.7 | 1 cm Be | 1400 K | 2.006 | 1.065 |

The **main flaw is breeding.** At the corrected nominal, 3-D TBR is 0.996, against 1.085 for ARC on the
same mapping. The proposer's 1.083 omits the condensers. Restoring TBR needs a deeper 1.3 m zone, which the
outboard radial build may not allow, and FLiBe behind the condensers. Even with both, TBR is 1.065, still
below ARC. Q_eng only gets back to 2.006 because the deeper zone carries more heat hot. The bar needs f_cov
0.50 on the corrected chain, which is the top of my range. Stacking with W7 sCO2 on the cold part gives 2.16,
but a cycle swap is open to ARC too (see the W7 critique).

## Decisive uncertainty

Can a 1.0 to 1.3 m outboard Li heat-pipe bank with 18 port-gap condenser banks reach TBR >= 1.08 at
f_cov >= 0.5? This is a 3-D neutronics question (gaps, condensers, graded front wick). The other numbers
move Q by +/-0.03 each.

## Cheapest experiment

Bench test of one wick segment. A 1 to 2 m Mo/TZM screen-wick Li heat pipe at 1400 K, horizontal, in a
1-6 T solenoid bore. Run it with the wick axis along B and at 2 to 5 degrees off, and measure the
capillary limit against axial heat input. Electron-beam or induction heating can give a front-pipe-class
input, 20 to 40 MW/m3 equivalent. This measures directly the pore-scale MHD factor and the dry-out margin
that the whole field-aligned argument depends on. It costs weeks on an existing high-field magnet test stand. For
the TBR question the cheapest step is computational (below).

## Deeper simulation (sized for 16 GB RAM, 8 GB GPU, < 1 h)

OpenMC 3-D CSG model of a single 20-degree sector of ARC with reflecting boundaries. It includes the D-shaped
plasma source and a 1.0 and 1.3 m Li-90/TZM/He heat-pipe bank on the outboard. One 0.43 m port gap holds the
TZM condenser and He manifold, with FLiBe behind it or not. It also includes the inboard FLiBe tank with
ARC's 1 cm Be, and a divertor slot. Tallies: TBR, heating per cell (bank front 20 cm / rest / gap / tank),
and neutron current into the gap. About 2e6 particles across 20 threads, ~2 to 3 GB RAM, ~30 to 40 min.
Run a second, cheap job: a 2-D porous-medium MHD wick model (finite-volume Darcy-Brinkman with Lorentz
term, e.g. a 200 x 200 grid on the GPU or numpy) of one front pipe. Inputs are the exp(-x/0.2 m) heat
profile and the helical misalignment. Output is the real dry-out margin and the wick grading needed.
