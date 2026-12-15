# Independent review: killed-second-look (round 2)

The reviewer wrote this file and everything in `review/`. The track's own files were not edited.

## Verdicts at a glance

| Concept | Track verdict | Does it hold? |
|---|---|---|
| (a1) Thermal-barrier tandem mirror on 17-25 T HTS chokes | survives (large machine, conditional) | **Holds.** My independent recompute gives the same number: $Q_{eng}$ 1.057 at $L_c$ 40 m, $B_c$ 1.5 T, 25 T chokes, 59 MW. The margin is thin (Q 1.0-1.3 across my sensitivities) and every headline row sits on the lowest $B_c$ of the scan grid. It is "conditional" in the strong sense: it rests entirely on MINIMARS plug physics. |
| (a2) RF ponderomotive plug | killed | **Holds.** A hand check of the skin depth (Stix $L\approx-2300$, $\delta\approx7$ mm, $a/\delta\approx25$) agrees with the 12-44 range. |
| (b) POPS | killed | **Holds.** The kill margin is 30× or more in $Q_{pl}$ and the model choices favour POPS. One citation is mislabelled (see C1). |
| (c) Square-well QI | killed for the lab goal | **Holds, softer than stated.** The direction is robust. The absolute $R_{min}$ is inflated by the lab's $R^2$ site load, and $A_{min}$ rests on an assumed $\delta_{max}$ with no equilibrium behind it. |
| (d) LiHF | killed as a separate concept | **Holds as a classification.** At equal H the Li wall is roughly equal to the baseline. The real content is the H the wall must deliver, 1.11/1.39/1.70, which the numbers support. |

## 1. Rerun

Before rerunning, the reviewer backed up the existing `results/*.json` to scratch and then started `bash run.sh`. Only the first step finished (§1a). The shared heavy queue was saturated. README §7 says the author's own end-to-end pass hit the same queue and was finished step by step with `heavy --quick`.

Instead, the reviewer:
- checked that the existing result files carry the README numbers. `tandem_summary.json` has the benchmark ($C_{cal}$ 1.283, $\tau_{ax}$ 29.65 s, $P_{ax}$ 20.8 MW = 8.5% of alpha, $P_{trap,0}$ 215.4 MW, lab-ledger $Q_{eng}$ 2.98, 0.6-efficiency 4.63) and the headline rows (25 T: 40 m / 1.5 T / 59 MW / 1.06; 20 T: 60 m / 89 MW; 17 T: 82 m / 121 MW; f_phys 3 at 25 T: 120 m / 178 MW; f_phys 10: max 0.56). `lihf.json` has the sensitivity rows 0.674/1.300 (Li) and 0.793/1.241 (base) and H_to_match 1.11/1.39/1.70. All of these match the README.
- recomputed the decisive (a1) number independently (§3).

### 1a. Rerun outcome
**Partial rerun.** `run.sh` step 1 (`tandem.py`, which carries the (a1) and (a2) verdicts) waited 490 s for a heavy slot and then ran to completion. Its three outputs, `tandem_summary.json`, `tandem_scan.json` and `tandem_ponderomotive.json`, are **byte-identical** to the files the track had committed. The log prints the benchmark and headline rows that the README quotes: $C_{cal}$ 1.28, $P_{ax}$ 20.8 MW, lab $Q_{eng}$ 2.98, 0.6-efficiency 4.63, and the RF-plug what-if Q 1.01-1.15.

Step 2 (`pops.py`) then sat in the heavy queue for more than 20 minutes behind other agents' jobs. The reviewer stopped the rerun at that point, so as not to tie up the shared queue. `pops.json`, `sqwell_qi.json` and `lihf.json` were therefore **not regenerated in this review**. They are unchanged from the track's copies. Their key numbers were checked against the README by reading the JSON: they match for lihf, and for pops and sqwell_qi they match the headline values quoted in the verdict table. The (b) POPS frequency benchmark and the (a2) skin depth were checked by hand.

## 2. Physics and units review of the code

Checked in `src/tandem.py` and `src/common.py`:
- **Fusion power and density.** $n=\beta B^2/(2\mu_0\cdot2T)$ with $T_e=T_i$ (correct for the total-pressure β), $P_{fus}=C\,n^2/4\,\langle\sigma v\rangle E_{DT}V$. The Bosch-Hale coefficients are correct. keV and eV are handled correctly: $T$ is in keV in $\langle\sigma v\rangle$ and in eV in the NRL $\tau_{ii}$, and $\ln\Lambda=24-\ln(\sqrt{n_{cm^3}}/T_{eV})$ is the NRL electron form, used here for ions. This is a small and harmless inconsistency.
- **Pastukhov axial loss.** $G=\tfrac12\frac{2R+1}{2R}\ln(4R+2)$ with $X\,e^{X}/(1+1/2X)$ is the standard form. It is 8.5% of alpha power at the MINIMARS point, which is plausible.
- **Energy channels.** $P_{trap}$, the power that pumps the thermal-barrier ions, is a plasma loss balanced by alpha heating. Only the shortfall $P_{cc}=\max(0,P_{trap}+P_{ax}+P_{br}-P_\alpha)$ is bought as NBI at 0.25. $P_{ec}$ (NB+ECRH, 39.56 MW at MINIMARS = 7.76 + 31.8 from Table 1) is bought at the MINIMARS split. The direct converter takes $P_\alpha+P_{abs}-P_{br}$ at 0.68. **No channel is counted twice.** NB and ECRH are not double-counted: 39.56 MW is their sum.
- **Calibration.** $P_{trap,0}=P_{\alpha,0}-P_{ax,0}-P_{br,0}$ follows from reading MINIMARS as ignited in the central cell. It is a defensible way to close the MINIMARS balance and is not tuned to the scan's result. $C_{cal}$ 1.28 is fitted to $P_{fus}$ only.
- **Missing loss channel: finite alpha orbits at low $B_c$ (minor; does not change the verdict).** All the $Q_{eng}\ge1$ headline optima sit at $B_c$ = 1.5 T, the bottom of the scan grid. There the 3.5 MeV alpha gyroradius is 0.18 m in vacuum field and about 0.28 m in the β 0.6 diamagnetic well, against $a$ 0.5 m and a wall at 0.7 m. The model assumes 100% alpha heating. My first-orbit Monte Carlo (§3) gives a prompt loss of 7.1% at 1.5 T, 0.3% at 2.0 T and 0 at ≥ 2.67 T. Feeding that loss back in leaves $Q_{eng}\ge1$ at the same $L_c$ (40 m, the optimum moves to 2.0 T at 187 MW, Q 1.01). It is not a kill. Multi-bounce radial alpha transport from the non-axisymmetric (quadrupole/octopole) end cells is not modelled by anyone. With a slowing-down time of about 3 s it could be larger, and it belongs in the weakest-input list.
- **Lenient site load in `generic_ledger`.** It is 10 MW per 50 m of machine, so 15 MW at 75 m. The lab's toroidal ledger uses 70.6 MW scaled as $R^2$. With a fixed 70.6 MW site load, Q ≥ 1 still holds at $L_c$ 60 m ($B_c$ 2.0 T, 281 MW, Q 1.29 with a 24 T MINIMARS choke and 1.09 with 26 T). The headline length grows from 40 m to 60 m but the verdict stands.
- **Input error: MINIMARS choke field.** UCRL-92631 gives the choke as **26 T** (an 18 T superconducting coil plus an 8 T normal-conducting insert), not the 24 T in `MM`. So $R_{p,0}$ is 13.1, not 12.1. Rerunning with 26 T moves the 25 T headline from 40 m / 59 MW to 50 m / 74 MW (Q 1.21). The verdict is unchanged. It does matter for the framing: MINIMARS already had a 26 T choke, so "17-25 T HTS chokes" is not a field gain over MINIMARS. The gain is dropping the copper insert's recirculating power, which the ledger does not credit to MINIMARS.
- **Benchmark.** MINIMARS on the lab ledger gives 2.98 against the published 5.35. The README states this and attributes it to the 0.25/0.35 efficiencies, and the 0.6-efficiency run (4.63) supports that. The remaining gap is the site and copper-insert loads. This is disclosed, not hidden.
- **Point to note.** Published MINIMARS $Q$ 38.5 ≈ 1219/31.7, i.e. $P_{fus}$/ECRH, which suggests MINIMARS defines Q against ECRH power only. The code does not use Q, so this has no effect.

(a2) Ponderomotive plug: the cold-plasma skin-depth argument is applied in the right regime (ω ≪ ω_pe). A hand check at $n_c$ gives $a/\delta\approx25$, inside the 12-44 range. The kill is a factor-of-12-44 margin in an exponent and does not depend on details.

(b) POPS: Park et al. eq. 3, $\omega=(2e\phi_0/(r_{vc}^2m_i))^{1/2}$, with 148 V, $r_{vc}$ = 6.35 − 1.8 = 4.55 cm and H2+, gives 416 kHz by hand against the measured 350 kHz. The +19% is honest. The cusp models (wiffle-ball point holes) are the optimistic choice, so the kill margin is a lower bound. Read `pops.json` `summary.DT_QN-hot`: with a free electron confinement time, $Q_{pl}=1$ needs only $\tau_e\approx0.04$ s, and $\tau_e$ = 1 s gives $Q_{pl}$ 8.8 at $r_0$ 1 m. **So the whole kill sits on the cusp-loss model for hot electrons, not on fusion physics.** At 0.3 m and tens of keV, 0.04 s is about $10^7$ electron transit times. No published cusp or wiffle-ball confinement comes near that, so the kill holds. The README's weakest-input column already states this dependence. A reader should still know that it is the only thing between POPS and $Q_{pl}>1$. `A_min` (11-67) and the CIEMAT-pw1 point (0.41 / 0.73) in `sqwell_qi.json` match the README.

(c) Square-well QI: ISS04 as coded matches arXiv 2004.11426 eq. A1 exactly. The Helios check reproduces Table 1 to 10-50%. Two caveats. (i) "Published 9.1" for Helios does not appear in Table 1. The table gives 390 MWe net and about 440 gross, so the gross/recirculating ratio is about 8.8. This is minor. (ii) The lab's $R^2$ site load penalises large $R$ by itself, so the absolute "$R$ 22 m" is pessimistic. The comparison with a compact QI under the same ledger is fair, and the $A_{min}=1/(f_p\delta_{max})$ argument drives the conclusion. That number rests on an assumed $\delta_{max}$, and the README names it as the weakest input.

(d) LiHF: ARC Table 1 matches. Equal-H comparisons are close to tautological for a wall option, and the README says so: the result is the H-to-match. `li_nbi` gives no NBI current-drive credit, which is mildly pessimistic for the NBI-fuelled case. It does not affect the "fold into the baseline" classification.

## 3. Independent recompute of the decisive number

`review/tandem_check.py` is the reviewer's own implementation from the README equations and MINIMARS Table 1. It does not import `src/`. It needs numpy only and runs in about a minute. `review/site70.py` adds the fixed-site-load case.

| Case (25 T chokes, $f_{phys}$ 1, $\nu$ 1) | Shortest $L_c$ for $Q_{eng}\ge1$ | $B_c$ | $P_{fus}$ | $Q_{eng}$ |
|---|---|---|---|---|
| Track headline (README) | 40 m | 1.5 T | 59 MW | 1.06 |
| **Reviewer recompute, MM choke 24 T** | **40 m** | **1.5 T** | **59.2 MW** | **1.057** |
| Recompute, MM choke 26 T (as published) | 50 m | 1.5 T | 74 MW | 1.21 |
| + first-orbit alpha loss (24 T MM) | 40 m | 2.0 T | 187 MW | 1.01 |
| + first-orbit alpha loss (26 T MM) | 50 m | 1.5 T | 74 MW | 1.10 |
| $B_c\ge2.0$ T floor (24 T MM) | 40 m | 2.0 T | 187 MW | 1.02 |
| $B_c\ge2.67$ T (MINIMARS field) | 50 m | 2.67 T | 743 MW | 1.03 |
| Site load 30 MW per 50 m | 50 m | 2.0 T | 234 MW | 1.13 |
| Fixed 70.6 MW site load | 60 m | 2.0 T | 281 MW | 1.29 (24 T MM) / 1.09 (26 T MM) |
| $f_{phys}$ 3 + alpha loss | 120 m | 1.5 T | 178 MW | 1.19 |

The 20 T and 17 T headlines also reproduce: 60 m / 89 MW and 82 m / 121 MW. Prompt alpha loss fractions from the Monte Carlo (birth ∝ $(1-r^2/a^2)^2$, isotropic, local diamagnetic field) are 7.1%, 0.3% and 0 at 1.5, 2.0 and 2.67 T. In vacuum field they are 1.6%, 0.1% and 0. All numbers are [M], the reviewer's model.

The decisive number reproduces to three digits. No single sensitivity I tried pushes the shortest Q ≥ 1 machine past 60 m at 25 T. The (a1) "survives" depends only on MINIMARS-level plug physics, which the README already names: at $f_{phys}$ 10 nothing reaches 1.

## 4. Citations opened

| Source | What the README uses | Checked |
|---|---|---|
| Perkins et al., MINIMARS, UCRL-92631 | Table 1 inputs | All match (1219 MW, 600 MWe, 0.187, 82 m, 0.5 m, 2.67 T, β 0.6, $B_p$ 1.98 T, β_p 0.17, NB 7.76, ECRH 31.8, about 8 m plug, 0.68 DC, wall 2.70) **except the choke: 26 T in the report, 24 T in the code.** |
| Park et al., PRL 95, 015003 (2005) | 350 kHz, 148 V, $r_{vc}$ 4.55 cm, eq. 3 | The numbers match. **The README benchmark row calls it "POPS oscillation in a Penning trap". The paper is a gridded IEC device (INS-e).** The footnote fuses two titles. |
| Sorbom et al., ARC, arXiv 1409.3540, Table 1 | 525 MW, β_N 2.59, β_T 1.9%, 7.8 MA, H98 1.8, Q_e 3.0, τ_E 0.64 s | All match. |
| Thea Helios, arXiv 2512.08027v3, Table 1 | R 8 m, A 4.5, 6 T, β 2.7%, H_ISS04 1.4, τ_E 1.8 s, 958 MW | All match. "Published 9.1" is not in the table (390 MWe net; about 8.8 from gross/recirc). |
| ISS04, arXiv 2004.11426 eq. A1 | Scaling exponents | Exact match. |
| IPP press release 04/2018 (W7-X) | τ_E about 0.2 s | Matches ("200 milliseconds", 6e26 triple product). |

## Findings

1. **(Minor, input) The MINIMARS choke is 26 T in UCRL-92631, not 24 T.** The 25 T headline moves from 40 m to 50 m. The verdict is unchanged, but the "HTS chokes are an upgrade" framing is wrong: MINIMARS already assumed 26 T (hybrid SC plus copper).
2. **(Minor, missing channel) Finite-orbit alpha loss is absent, and every Q ≥ 1 optimum sits at the $B_c$ = 1.5 T grid edge.** First-orbit loss is 7% there. With it fed back in, Q ≥ 1 survives at the same or next length. Multi-bounce transport from non-axisymmetric end cells is unquantified and should join the weakest-input list.
3. **(Minor, ledger) The mirror/POPS `generic_ledger` site load is about 5× lighter than the lab toroidal ledger at the same machine size.** With 70.6 MW fixed, the shortest (a1) machine moves from 40 m to 60 m. The verdict holds.
4. **(Citation) Park et al. PRL 95, 015003 is mislabelled as a Penning trap.** It is a gridded IEC experiment. The benchmark numbers are correct.
5. **(Citation, minor) The Helios "published 9.1"** is not in Table 1 and looks like a derived value. It should be labelled as one.
6. **(Process) The full end-to-end `run.sh` has not been shown to run in one pass.** It did not for the author either (README §7). In this review the decisive tandem step was rerun and its output is byte-identical; the other three steps were not rerun (§1a).

None of these changes a verdict.
