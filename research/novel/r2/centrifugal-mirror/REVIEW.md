# REVIEW: centrifugal-mirror (R2)

Independent verifier's report. I did not edit any of the track's own files. My files are this one and `review/` (`recheck_qp.py`, `run_review.sh`, `results/`).

## Bottom line

- **The kill verdict holds.** Under the track's baseline physics (Bosch-Hale reactivity, oxygen at $Z_{eff}$ 3 with fuel fraction 0.714, drive floored at $\Gamma m u^2$), $Q_p$ stays below 4 everywhere at ≤ 3 MV. That includes densities the track did not scan. The highest I found is **3.44**, at a 48 kW, 20 m machine.
- **The headline 2.90 reproduces exactly but is not the ceiling.** It sits on the low-density edge of the track's grid ($n_e$ scale s = 0.5). Going lower in density raises $Q_p$ to 3.14 at s = 0.2 and 3.44 at s = 0.05. This is about 19% higher than 2.90 and still 14% short of 4.
- **The kill depends on the impurity assumption, and README §4.4 understates that.** With argon at $Z_{eff}$ 3 (no pickup heating), $Q_p$ passes 4 at 3 MV for s ≤ 0.2: 4.37 at s = 0.2 and 4.96 at s = 0.1. With $Z_{eff}$ 1.5 it passes at every density I ran. README says only the no-dilution variants and $Z_{eff}$ 1.5 without pickup heating pass; the argon case is a counterexample. Once pickup heating is switched on, which I judge to be real physics, every variant falls below 4 except at s = 0.1. Those passing points make 0.34-0.37 MW of fusion per 20 m (argon 4.21, clean 4.66). Pickup heating plus purity remains the decisive open question, as the README says.
- **The rerun reproduced everything bit for bit.** All 21 files in `results/` are byte-identical to the committed outputs after a full `run.sh` from scratch (33 min 44 s).
- **The benchmark is real.** It matches arXiv 2304.01496 Table 5 to the paper's printed precision. Two presentation issues are listed below; neither changes a number.

## 1. Rerun

`sh research/novel/r2/centrifugal-mirror/run.sh` (full, including the scan), run from the repo root with the committed outputs moved aside first. It finished with exit 0 in 33 min 44 s wall time.

- Every file in `results/` is byte-identical to the committed version: `verdict.json`, all five `ledger_*.csv`, `variants.json`, `reference.json`, `insulator*.{json,csv}`, `civ.json`, `benchmark_patch_identity.json`, and all 9 scan CSVs. The gzip files were compared after decompression; the baseline scan was also checked cell by cell (14,710 rows, 0 differing cells).
- `verdict.json`: `kill_on_Q_p` is true. Q_p max is 2.899 (nominal and optimistic). Q_eng max is 1.456 nominal and 1.766 optimistic, at 3 MV, $B_{max}$ 20 T, $R_m$ 8, s 0.5, width 0.233 m. Minimum plant lengths are 59.8 / 99.7 / 199.3 m (nominal, $\eta_{dc}$ 0.6, 3/5/10 MW house load). All of these match README §1 and §4.
- Benchmark output matches README §3 line for line: $P_{fus}$ 136.3 MW, barrier check 6e-4, Bosch-Hale check 1.5e-4, C++ vs Python alpha power −0.27%, $P_{fus}/L$ 2.874/2.870/2.870 MW/m, patched binary identical to pristine with the switches off.

## 2. Benchmark against the paper (arXiv 2304.01496v3, opened)

I downloaded the HTML of v3 and read Tables 4 and 5 myself.

- **Table 4 (Reactor):** DT fuel, $B_{max}$ 18 T, $B_{min}$ 3 T, $n_e$ 6e19 m⁻³, 5000 kV, 2a = 25 cm, L = 20 m, $Z_{eff}$ 3. These agree with the track's inputs.
- **Table 5 (Reactor), printed values:** $T_i$ 45, $T_e$ 56 keV, $P_{in}$ 20 MW, $P_{thermal}$ 170 MW, $nT\tau$ 5.9e21, neutron rate 2.4e19 s⁻¹, KE 290 MJ, thermal energy 74 MJ, C 23 µF, $P_{\parallel i}$ 8.6, $P_{CX}$ 2.1, $P_{visc}$ 9.0, brems 2.2, cyclotron 2.6, $\dot Q_{\perp i}$ 2.3, $\dot Q_{\parallel i}$ 7.5, $\dot Q_{\parallel e}$ 19 MW, $\dot Q_{CX}$ 81 kW, $\dot Q_\alpha$ 25 MW, $\tau_E$ 2.2 s, M 4.5, $M_A$ 1.25, β 0.27, ρ* 0.091, $Q_{sci}$ 7.0.
- The track's outputs (56.3, 44.7, 4.54, 285 MJ, 22.8 µF, 7.46, 8.95, 24.9, ...) round to every printed value. The benchmark is genuine. The paper also states the optimistic choice of exhaust radius equal to the throat radius, which the track identifies and reconciles correctly.
- The neutron-rate "factor 2 slip" is consistent. $Q_{sci} \times P_{in}$ ≈ 140 MW of fusion means about 5e19 n/s, and the paper prints 2.4e19.

Presentation issues (none changes the verdict):

1. **README §3 "Paper" column carries digits the paper does not print.** For example 56.3, 44.7, 4.54, 285 MJ, 22.8 µF, 7.46, 8.95, 24.9; the paper prints 56, 45, 4.5, 290, 23, 7.5, 9.0, 25. The "0.0%" errors are really "agrees within the paper's rounding". For instance the KE is 285 vs a printed 290 (−1.7%). The agreement is still excellent, but the column should show the printed values.
2. **"Inner gap 1.5 m" is credited to Table 4, but Table 4 gives no inner gap.** The track's 1.5 m reproduces Table 5 (the plasma volume and power match), so it is presumably the value the authors used. It is an inference, not a Table 4 input. Upstream `examples/Reactor.conf` is a different design (5 T / 25 T, gap 0.25 m), so it is not the source either.

## 3. Code and physics read (`code/*.py`, patch)

I found no unit or factor errors. What I checked:

- **Fusion power.** I recomputed $P_{fus} = \tfrac14 (f n_e)^2 \langle\sigma v\rangle_{BH}(T_i)\, 17.59\,\text{MeV}\, V$ from first principles with the annulus volume $2\pi R_{mid} w L$ (47.33 m³ vs the code's 47.3). At the best point this gives 5.34 MW vs the code's 5.32 MW (0.4%). The 1/4 factor for 50:50 D-T and the eV↔J and keV conventions are all correct.
- **Fuel fractions.** Oxygen at $Z_{eff}$ 3 gives 0.714, carbon 0.60, argon 0.882, and oxygen at $Z_{eff}$ 1.5 gives 0.929, all from $f = 1-(Z_{eff}-1)/(Z-1)$; I checked each by hand. The patch uses `Charge = 1` for D-T, so there is no double dilution (checked in `MirrorPlasma.cpp`).
- **Ledger (`ledger.py`).** It conserves energy: drive in = viscous + parallel·x + CX, and DEC gets $Q_{\parallel i}+Q_{\parallel e}+P_{\alpha,prompt}-\tfrac12 P_{par}(1-x)$. The $\Gamma m u^2$ floor (m = 2.5 amu) is applied as a floor (max), which is conservative. It slightly double counts the CX-driven part of Γ, again in the conservative direction. The task wording "drive capped at Γmu²" is ambiguous, and a floor is the physically sensible reading. $Q_p$ uses the qlim exhaust (x ≥ 1/R_m), so the throat value is an upper bound, and the track takes the max.
- **Validity window.** ρ* ≤ 0.2, β ≤ 60%, $M_A$ ≤ 2 in `ledger.py`, plus $T_e$ ≥ 5 keV applied at scan time. That is consistent with the README.
- **Pickup heating patch.** A replacement ion born at rest in a frame rotating at u gains ½mu² of thermal energy. This is standard physics and is missing from upstream MCTrans++. The circuit supplies it, and it is already inside the $\Gamma m u^2$ drive floor (½ kinetic + ½ heat), so the drive is not double counted.
- **`insulator.py`.** The line-source flux $(P/L)/(4\pi)(1/d-1/(d+L))$ and the kerma conversion are right. The source is treated as an on-axis line, whereas the plasma is an annulus at R ≈ 1.6 m, so the dose is approximate. Insulator losses are ≤ 1 kW at the optimum, so this cannot matter.
- **`civ.py`.** $v_{CIV}=\sqrt{2e\cdot13.6/m_D}$ = 3.6e4 m/s, and $u_e=u\sqrt{x}$ is right. The CIV term is ≤ 1 kW at the optimum.
- **Tuned parameters.** None found. Grid ranges are tagged [A] and the variants are listed. The baseline impurity choice (oxygen) is an assumption, and it is the one that decides the margin (§4).

Minor points:

- The README headline says "at most 2.90 at ≤ 3 MV over 6,837 valid points", but 6,837 is the count over all voltages. At ≤ 3 MV there are 4,462 valid points; README's own Mach-bin table sums to 4,462.
- The "Q_eng ≈ 1.1 without drive/alpha heat recovery" figure (README §2.4, §6) is a hand estimate. Dropping alpha-heat recovery is not physically meaningful, because alpha heat must leave as wall/end heat somewhere. It does not touch the kill rule.

## 4. Independent recompute of the decisive number (max $Q_p$ at ≤ 3 MV)

`review/recheck_qp.py` is my own config writer, output parser, Bosch-Hale reactivity, validity cut and throat-exhaust $Q_p$ bound. It does not import track code; it uses only the track-built MCTrans++ r2 binary. To run it: `sh research/novel/r2/centrifugal-mirror/review/run_review.sh` (three `heavy --quick` jobs at 4 cores, a few minutes in total). Outputs are in `review/results/`.

**Part A: the track's scan, recomputed.** 14,710 rows, 4,462 valid at ≤ 3 MV. Max $Q_p$ = **2.902** at 3 MV, $B_{max}$ 20, $R_m$ 8, s 0.5, w 0.233 m ($T_e$ 26.1, $T_i$ 33.5 keV), which reproduces 2.90 (the track's 2.899 uses $u_e$ at the exhaust radius). By voltage: 0.611 / 1.264 / 1.813 / 2.35 / 2.902 / 4.13 / 5.33, the same as README.

**Part B: extended 3 MV grid** ($B_{max}$ 17/20/25, $R_m$ 8, s 0.2-0.7, inner gap 0.5-2.5 m, 14 widths; 840 runs, all converged, 376 valid). Max **3.139** at s = 0.2, $B_{max}$ 25, w 0.174 m, $P_{fus}$ 1.72 MW. The inner gap hardly matters (3.131-3.139). $Q_p$ rises steadily as density falls (s 0.7 → 0.2: 2.89 → 3.14).

**Part C: lower density and variants, 3 MV** ($B_{max}$ 20/25, $R_m$ 8, gap 1.5 m, 16 widths; 864 runs, all converged). Best valid $Q_p$:

| Variant | s = 0.02 | 0.05 | 0.1 | 0.2 | 0.5 | 1.0 |
|---|---|---|---|---|---|---|
| `bh_O` (baseline) | 2.30 | **3.44** | 3.41 | 3.14 | 2.93 | 2.88 |
| `bh_O_pickup` | | | 3.08 | 2.27 | 1.87 | 1.85 |
| `bh_Ar` (argon $Z_{eff}$ 3, f 0.882) | | | **4.96** | **4.37** | 3.96 | 3.88 |
| `bh_Ar_pickup` | | | **4.21** | 3.00 | 2.49 | 2.46 |
| `clean` ($Z_{eff}$ 1.5) | | | **5.52** | **4.78** | **4.23** | **4.11** |
| `clean_pickup` | | | **4.66** | 2.93 | 2.66 | 2.58 |

$P_{fus}$ per 20 m at the best point: baseline 5.5 kW / 48 kW / 0.42 MW / 1.7 MW / 10.7 MW / 42.6 MW at s = 0.02-1.0; argon 0.65 MW at s = 0.1 and 2.6 MW at s = 0.2; pickup cases at s = 0.1 0.23-0.37 MW. Values at s = 1 agree with the track's lite-grid variant numbers to within a few percent (3.88 vs 3.82 argon, 4.11 vs 4.04 clean, 1.85 vs 1.87 and 2.58 vs 2.60 pickup).

What this shows:

- The baseline ceiling is about 3.44 < 4 at any density and $B_{max}$ in range. **The baseline kill holds with margin**, even though 2.90 is a grid-edge value.
- Argon at $Z_{eff}$ 3 crosses 4 below about half the track's lowest density. This contradicts README §4.4 ("Only 'no dilution' variants, or $Z_{eff}$ 1.5 without pickup heating, pass"). The README does say lite-grid maxima are lower bounds, but the conclusion drawn from them is wrong for argon. Argon is also flattered here: MCTrans++ counts $Z_{eff}$ only in bremsstrahlung, so argon recombination/line radiation is missing (roughly +15% on radiation at 30 keV by a $Z^2\,\chi/T_e$ estimate).
- With pickup heating on, $T_i$ rises to 80-120 keV, past the D-T optimum, and $Q_p$ falls. Every pickup case is below 4 except at s = 0.1, where the passing points are sub-MW per 20 m. At s = 0.1 there is a sharp jump from the s = 0.2 values (e.g. 4.21 vs 3.00), which looks like a branch change. I did not chase it.
- Low-density passing points imply a very long machine to reach useful power. They matter for the Q_eng branch, not for the $Q_p$ rule as written.

## 5. Citations (opened)

| Cite | Claim in README | What the source says | OK? |
|---|---|---|---|
| [^2] arXiv 2304.01496v3 | Tables 4/5 values | As in §2 above | Yes. Inner gap is not in Table 4; Paper column over-precise |
| [^3] arXiv 2505.23047 (Ball et al.) | CMFX 8.4e6 ± 7e5 n/s, triple product 1.9e17 m⁻³ keV s, D | Abstract: "peak neutron emission rate of 8.4×10^6 ± 7.0×10^5" and "inferred triple product of 1.9×10^17 m^-3 keV s from 0D modeling" | Yes. The triple product is model-inferred; README tags the row [M], which slightly overstates it |
| [^4] arXiv 2603.10134 (Mackie et al., 10 Mar 2026) | 70 kV, 1.5e7 n/s, $T_i$ ≈ 950 eV inferred with MCTrans++ | "voltages up 70 kV", "Deuterium neutron yields up to 1.5×10^7 n/s", "ion temperature was inferred to reach 950 eV" via MCTrans++ | Yes |
| [^7] ANS Nuclear News 11 Dec 2026 | WHAM > 2 keV average ion energy, DOE-certified | "average ion energies of more than 2 keV", "certified by the Department of Energy" | Yes |
| [^7] APS DPP 2024 ZI03.1 | 17 T, 55 mm bore HTS | "17 T, 55 mm diameter bore HTS mirror coils" | Yes |
| [^8] ANS Nuclear News 6 Jul 2026 | DEC installed 19 Jun 2026, "hundreds of watts", no efficiency, > 90% expected for plant | All four statements present | Yes. The README status table (§4) says electricity "in July 2026"; the article (6 Jul) says it was drawn within two weeks of the 19 Jun install, so late June/early July. Trivial |
| [^5] Kolmes et al., Nat. Commun. 15, 4302 (2024) | MV-scale potentials possible in principle | Abstract: steady-state voltage drops "far larger than what might be tolerated in material media"; no MV figure in the abstract | Mostly. "MV-scale" is a paraphrase; the abstract is qualitative |
| [^10] Hodgson & Moroño, J. Nucl. Mater. 2000 | RIC 1e-7-1e-6 S/m at 700 Gy/s; RIED > 700 V/cm | Publisher page returned 403. Metadata confirms the title "An initial model for the RIED effect" (Hodgson, Moroño, 2000) | Unverified numbers (README already tags it snippet level). Note that RIED itself is contested (Kesternich, J. Mater. Res. 15, 2280 (2000): "RIED is an artifact"). Not verdict-relevant |

[^6], [^9] and [^11] are tagged snippet-level by the track itself. None of the three bears on the $Q_p$ kill.

## 6. Verdict

- **Killed (Q_p < 4 at ≤ 3 MV): HOLDS** for the stated baseline. The reproduction is exact, the physics and units check out, and my independent ceiling (3.44 over an extended density range) is still below 4.
- **Caveats the README should carry:**
  - The baseline maximum of 2.90 is a grid-edge value; the true baseline ceiling is about 3.4, reached at sub-MW power.
  - Argon at $Z_{eff}$ 3 passes $Q_p$ ≥ 4 at low density without pickup heating. So the kill rests on oxygen-like dilution or on pickup heating, not on either alone.
  - With pickup heating on, no variant passes except at s = 0.1, where the plant would be tiny or extremely long.
- **Q_eng numbers (1.46 / 1.77 / 0.995 at 3 MV, η_dc 0.6): HOLD as reported** on the track's grid. Low density could raise $Q_p$, but the fixed house load then makes the plant longer, so this does not rescue the concept as a power plant.
