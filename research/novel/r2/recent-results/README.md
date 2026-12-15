# Round 2, recent-results track: evidence update and recompute

Written 2026-12-14; revised the same day to answer `REVIEW.md` (see "Response to review" at the end). Rerun everything with `bash research/novel/r2/recent-results/run.sh` from the repo root (under 5 s).

## Verdicts

| Concept | Verdict | Q_eng (conditions) | Decisive numbers | Weakest input |
|---|---|---|---|---|
| Astra B ash-breathing QI stellarator, 80 m³, 6 T | **killed** | 0.27-0.35 with self-consistent ISS04 at measured $f_{ren}$ 0.8-1.1; 0.47-0.74 if $P$ is held at 86 MW [N] | $\tau_E$ = 0.02-0.10 s (self-consistent) or 0.21-0.41 s (fixed 86 MW), not 1 s. $Q_{eng}=1$ needs $f_{ren}$ 2.2-3.1; W7-X gives 0.8-1.1 [M]^[5]. At $f_{ren}=1$ the same ledger needs $V\approx$ 660 m³ at 6 T or 130 m³ at 9 T | $f_{ren}$ at reactor scale; the measured band comes from W7-X at 2.5 T and 0.5 m minor radius. Freeing T (4-30 keV) and ⟨β⟩ up to 10% gives at most 0.42 at $f_{ren}$ 1 [N] |
| QI stellarator at reactor scale (Stellaris, Infinity Two, Helios class) | **survives** (evidence strengthens it) | 0.99-1.13 at $f_{ren}$=0.8; 1.99-2.68 at 1.0; 3.87-7.82 at 1.15 (0-D, V 425 m³, 9 T, ⟨β⟩ 2.76%, ⟨n_e⟩ ≤ 3.17e20 = Stellaris point A at n_Sudo, best T 9 keV, house load 5-15% of gross plus 20-50 MW) [N]. With τ corrected for our 14% low bias: 1.16-1.35, 2.52-3.74, 4.98-14.2 [N] | W7-X held a record triple product for 43 s [M]^[2] and reached $f_{ren}$ 0.8-1.1 [M]^[5]. Designs assume 1.0-1.15 [X]^[11][12]; Helios assumes 1.4 [X]^[14]. Our fusion power at the Stellaris point is 2.71-2.81 GW, against 2.7 GW in the paper. Our ISS04 τ is 1.26 s against the paper's 1.46 s at point A (0.86×), so these Q_eng are pessimistic | $\tau_E$ has to reach 1.0-1.4 s, at most about 9-12× the W7-X record-phase τ_E (≥ 0.116 s, a lower bound). $Q_{eng}$ moves about 7× between $f_{ren}$ 0.8 and 1.15, and is about 1 at 0.8 |
| Levitated dipole, round-1 point (30 m³, τ 0.65 s, β 0.40) | **killed** | 0.13-0.19 with a flat profile; 0.54-0.87 with Simpson B's implied peaking (6.84×) and 0.66-1.05 with Simpson A's (8.28×), at design ⟨β⟩ 4.4-4.8%, 3 T, 15 keV, τ 0.65 s to ∞ [N]. Q_eng ≈ 1 only at A's peaking, the top design β and τ → ∞ | Round 1's τ and β are hot-electron numbers: RT-1 τ_hot 0.6 s and local β 0.7-1; LDX β 0.2 [M]^[16][17][18]. The point needs 54× Simpson A's ⟨p⟩ (from the paper's U_p 543 MJ) and 354× its power density. $Q_{eng}=1$ at 30 m³ needs ⟨β⟩ 0.14-0.22 flat or 0.047-0.060 peaked | Profile peaking. The 6.8-8.3× factor is inferred from Simpson's own stated U_p and P_fus, not measured. Alpha confinement at 30 m³ and 3 T is not checked; it would most likely make the kill stronger |
| Levitated dipole at Simpson scale (7.4e3-1.4e4 m³) | **survives** | 3.4 from the paper [X]; our ledger gives 3.0 (A) and 2.1 (B) at a 25 MW house load [N] | Gross electric reproduced at 1.01× and 1.00× [N]. τ 3.5-5.9 s and ⟨β⟩ 4.4-4.8% [X]^[15] | No dipole has measured thermal-ion confinement or alpha heating. OpenStar first plasma reports no τ or β [M]^[19] |
| IFE families (UV-FI, SteadyMag) | **survive, weakened** | 0.13-0.43 at today's best G = 4.13 [N] | $Q_{eng}=1$ needs G 10-31 and $Q_{eng}=3$ needs G 29-93 (η_d 0.07-0.20). The 10 LLNL-page shots with a stated or computable gain give G 1.26-4.13 (12 shots listed); 2026 shots reached 7.9 MJ (G ≈ 3.8) and 2.2 MJ [M]^[1] | Driver efficiency η_d |
| SFS pinch, centrifugal mirror, D-He3 ST, LiquidLine, MagFuse, add-ons, FRC | **survive, unchanged** | round-1 ranges stand | FuZE-Q >1e10 n/pulse [M, snippet]^[21]. WHAM: 17 T held, DEC 34% net [M]^[20]. Helion D-T pulses reported with no yield [M]^[22]. TAE Norm reports no τ_E [M]^[23] | Field-recovery fraction r (SFS); DEC efficiency above 0.34-0.48 (mirror) |
| Greenwald-free Li-wall, LiHF, DCRM | **stay killed** | <1, or the ARC baseline | Negative triangularity reached $f_G\approx2$ on DIII-D [M]^[9] and H98 1.4 on TCV [M]^[10], but the Li-wall kill was the β limit. SPARC is about 80% built with no plasma [M]^[13]. WHAM DEC 34% confirms the DCRM kill | none new |

## Method

1. **Evidence table.** `evidence.py` holds 54 dated rows: value, unit, date, source URL, tag and the families each row affects. It writes `results/evidence.csv` and `results/evidence.json` for the other tracks.
   - [M] means measured. [X] means modelled or extrapolated by the source. [N] means ours.
   - "snippet" in a row's note means the number came from a search-result snippet; the opened page did not show it.
2. **ISS04.** `iss04.py` implements
$$\tau_E^{ISS04}=0.134\,f_{ren}\,a^{2.28}R^{0.64}n_{19}^{0.54}B^{0.84}P^{-0.61}\iota_{2/3}^{0.41}.$$
   It also implements the self-consistent form used by Stellaris (Eq. A.8). Setting $P=W/\tau$ gives
$$\tau_E=\left(0.134\,f_{ren}\,a^{2.28}R^{0.64}n_{19}^{0.54}B^{0.84}\iota^{0.41}W^{-0.61}\right)^{1/0.39}\propto f_{ren}^{2.56}.$$
3. **Astra B.** `astra_b.py` ports the round-1 ledger (`r1/scripts/astra/c2_stell.py`) unchanged, except that the assumed τ_tr = 1 s is replaced by ISS04.
   - The ledger:
$$P_h=\frac{W}{\tau}+P_{br}+P_{syn}+P_{imp}-0.2f_\alpha P_f,\qquad Q_{eng}=\frac{0.42\,(P_f+P_h)}{P_h/\eta_h+P_{other}}.$$
   - The scan covers A 6-12, ι 0.8-1.0, $f_{ren}$ 0.8-3.4 and ash ρ 0/3/5, in both the self-consistent (SC) and fixed-P (FP, 86 MW) modes. `results/astra_b_scan.csv` holds all 504 rows.
   - Root finds give the $f_{ren}$ and the volume needed for $Q_{eng}$ = 1 and 3. A grid search over β and T gives the best operating point.
   - The rescue search covers T 4-30 keV and ⟨β⟩ 0.5-10%. The headline keeps ⟨β⟩ ≤ 5%, which is the design range.
   - The script also evaluates a Stellaris-scale point. There the house load is $P_{other}=P_{fixed}+x\,P_{gross}$ with $x$ = 0.05-0.15, because a GW plant cannot run on a flat 20 MW.
   - At fixed ⟨β⟩, a lower T means a higher density. The best T is searched over 6-20 keV in 0.5 keV steps with ⟨n_e⟩ ≤ 3.17e20 m⁻³. That cap is Stellaris point A's own density, which its Table 5 puts at the Sudo limit (ratio 1.00).
   - Three sensitivities run beside the headline:
     - no density cap (the first-pass method);
     - a Sudo cap $0.25\sqrt{PB/(a^2R)}$ with our own $P=W/\tau$;
     - the density cap with τ scaled by 1.46/1.263, which removes our measured bias at point A.
4. **Dipole.** `dipole.py` ports `r1/scripts/astra/c3_dipole.py`.
   - **Simpson pressure.** It takes each design's stated plasma stored energy, $U_p$ = 543 / 263 MJ (Simpson Table 6), and sets $\langle p\rangle=2U_p/(3V)$.
     - The first pass inferred $W=\tau_E(P_{aux}+P_{fus}/5)$, which gave 623 / 373 MJ. That leaves bremsstrahlung inside the transport loss.
     - Subtracting the paper's $P_{brem}$ (21.5 / 9.5 MW) gives 547 / 317 MJ. This confirms the cause for A and leaves B 20% off. Both inferred values stay in `results/dipole.json` as a cross-check.
   - **Profile peaking.** A flat profile at that pressure falls short of Simpson's $P_{fus}$. The shortfall gives the implied peaking $\langle p^2\rangle/\langle p\rangle^2$.
   - **Round-1 geometry.** It recomputes the round-1 geometry at the designs' ⟨β⟩ three ways: with a flat profile, with B's 15 keV peaking (low) and with A's (high).
5. **Families.** `families.py`:
   - builds the NIF gain series;
   - computes $Q_{eng}=\eta_{th}M\,G\,\eta_d$ for IFE;
   - runs a W7-X consistency check;
   - writes the strengthen/kill table to `results/families.csv`.

Codes used:
- our own 0-D models (numpy and scipy);
- the PROCESS ISS04 function, as an independent cross-check through the existing `.envs/process`.

Nothing new was installed. `run.sh` uses `.envs/sys/bin/python` (Python 3.12, scipy 1.18).

## Benchmarks

| Check | Published | Ours | Ratio |
|---|---|---|---|
| Bosch-Hale ⟨σv⟩ D-T at 10 / 20 keV (m³/s) | 1.136e-22 / 4.330e-22 | 1.1362e-22 / 4.3302e-22 | 1.000 |
| ISS04 vs PROCESS `_iss04_stellarator_confinement_time` at the critic point | 0.31073 s | 0.31073 s | 1.000 |
| ISS04 coefficient, n in 1e20 (Infinity Two form) | 0.465 | 0.134·10^0.54 = 0.4646 | 1.00 |
| Stellaris Point A τ_E, self-consistent ISS04 at the ledger's settings ($n_{line}=n_{vol}$, ι 0.9): these are the settings behind the Stellaris-scale Q_eng [X]^[11] | 1.46 s | 1.257 s | 0.86 |
| same, mid-point of an $n_{line}/n_{vol}$ 1.0-1.1 and ι 0.86-0.98 grid (`iss04.py`) | 1.46 s | 1.37 s (1.20-1.57) | 0.94 |
| Stellaris Point A Sudo density, $0.25\sqrt{PB/(a^2R)}$ with P = 1.18 MW/m² × 327 m² [X]^[11] | 3.17e20 (ratio 1.00) | 3.18e20 | 1.00 |
| Stellaris Point B τ_E [X]^[11] | 1.99 s | 1.86 s (1.63-2.13) | 0.93 |
| Stellaris Eq. A.8 exponents (f, a, B, ι, n, R, T) | 2.56, 2.72, 2.15, 1.05, -0.18, 0.08, -1.56 | same | exact |
| Stellaris A fusion power, our ledger at V 425 m³, 9 T, ⟨β⟩ 2.76%, T 12-17 keV | 2700 MW | 2714-2810 MW | 1.01-1.04 |
| Round-1 Astra B Q_eng vs τ (0.33/0.5/0.66/1.0 s), clean | 0.63/0.89/1.19/2.13 | 0.63/0.89/1.19/2.13 | exact |
| same, ρ = 5 | 0.61/0.83/1.06/1.65 | 0.61/0.83/1.06/1.65 | exact |
| Round-1 critic ISS04 by A = 6/8/10/12 | 0.37/0.33/0.31/0.29 s | 0.368/0.335/0.311/0.292 s | exact |
| Round-1 dipole Q_eng, no ash; ρ = 5/10/20/40 | 4.29; 2.59/1.93/1.34/0.91 | 4.29; 2.59/1.93/1.34/0.91 | exact |
| Simpson dipole A / B gross electric, $0.42(P_{fus}+P_{aux})$ [X]^[15] | 296 / 106 MWe | 299 / 106 MWe | 1.01 / 1.00 |
| Simpson A stored energy, $\tau(P_{aux}+P_{fus}/5-P_{brem})$ [X]^[15] | 543 MJ | 547 MJ | 1.01 |

At the settings the Stellaris-scale ledger uses, the Stellaris τ comes out 14% low (1.257 s against 1.46 s). The 6-7% in the first pass was the grid mid-point, not those settings. The paper does not fully give its stored-energy definition or its line-to-volume density ratio. The bias makes our stellarator Q_eng pessimistic: removing it raises the capped Q_eng by 17-82% (see the Stellaris section). Because $\tau_{SC}\propto f_{ren}^{2.56}$, it is the same as reading $f_{ren}$ about 6% low.

## Results

### Dated evidence (selected; the full 54 rows are in `results/evidence.csv`)

| id | Item | Value | Date | Tag |
|---|---|---|---|---|
| nif-5 | NIF record yield, laser 2.08 MJ, gain 4.13 | 8.6 ± 0.45 MJ | 2025-04-07 | M^[1] |
| nif-6 | NIF yield, laser 2.065 MJ, gain 1.74 (page value; 3.5/2.065 = 1.69) | 3.5 MJ | 2025-10-01 | M^[1] |
| nif-7 | NIF yield, gain ≈ 3.8 | 7.9 ± 0.4 MJ | 2026-06-20 | M^[1] |
| nif-10/11/12/13 | smaller NIF shots | 2.4 / 3.4 / 4.1 / 2.4 MJ | 2023-10-08 to 2025-06-22 | M^[1] |
| w7x-1 | W7-X long-pulse triple-product record, duration | 43 s | 2025-05-22 | M^[2] |
| w7x-2 | W7-X $nT_i\tau_E$ (2 s phase) | 1.12e20 keV s m⁻³ | 2025-10 | M^[3] |
| w7x-3/5 | W7-X stored energy / installed heating (ECRH 8.5 + NBI 7 MW; the absorbed power in the record phase is not stated) | 1.8 MJ / ≤ 15.5 MW | 2025-10 | M^[3][4] |
| w7x-8/9 | W7-X $f_{ren}$ vs ISS04 | 0.8-1.1 | 2026-05 | M^[5] |
| west-1 | WEST pulse | 1337 s | 2025-02-12 | M^[6] |
| east-1/3 | EAST H-mode pulse; H98 | 1066 s; >1.3 | 2025-01 | M^[7] |
| hh70-1 | HH70 HTS tokamak pulse, T_e 0.9 keV (company claim) | 11,339 s | 2026-12-08 | M^[8] |
| nt-1 | DIII-D NT Greenwald fraction | about 2 | 2025-03 | M^[9] |
| nt-3 | TCV NT H98, detached, β_N 1.6 | 1.4 | 2026-05-22 | M^[10] |
| stel-1/2 | Stellaris τ_E A/B | 1.46 / 1.99 s | 2025 | X^[11] |
| stel-4 | Stellaris A ⟨n_e⟩/n_Sudo (⟨n_e⟩ 3.17e20) | 1.00 | 2025 | X^[11] |
| inf2-1/2 | Infinity Two P_fus; H_ISS04 | 800 MW; 1.15 (snippet) | 2025 | X^[12] |
| thea-1 | Thea Canis planar HTS coil field error | within 1% | 2025-03-19 | M^[13a] |
| thea-2 | Thea Helios $H_{ISS04}$ assumed | 1.4 | 2025-12 | X^[14] |
| dip-6/7 | Simpson D-T dipole τ_E A/B | 3.5 / 5.9 s | 2026-02-24 | X^[15] |
| dip-8 | Simpson D-T dipole stored energy U_p A/B | 543 / 263 MJ | 2026-02-24 | X^[15] |
| dip-1 | OpenStar Junior field, no β or τ reported | 5.6 T | 2025-08 | M^[19] |
| dip-3/4 | RT-1 hot-electron local β; τ_hot | 0.7; 0.6 s | 2010 | M^[17] |
| sparc-1 | SPARC assembly | about 80% | 2026-08-05 | M^[13] |
| wham-2 | WHAM DEC net efficiency (preliminary) | 0.34 | 2026-08-03 | M^[20] |
| zap-1 | FuZE-Q neutrons per pulse | >1e10 (snippet) | 2025-11 | M^[21] |
| hel-1 | Helion Polaris D-T pulses, no yield or Q given | 6 pulses | 2026-02-13 | M^[22] |
| tae-1 | TAE Norm beam power, no τ_E given | 13 MW | 2025-04-12 | M^[23] |

**Bigger results from 2026.**
- NIF reached 7.9 MJ.
- Helion fired its first private D-T pulses.
- HH70 reported 11,339 s at 0.9 keV. This is a press claim, not peer-reviewed.
- Neither of the two other searched-for gates was reported: no new NIF gain above 4.13, and no SPARC plasma.

### Astra B with measured confinement

The table is A = 10, ι = 0.9, no ash (rows with ρ = 3 are within 0.06).

| $f_{ren}$ | τ_E SC (s) | W/τ (MW) | Q_eng SC | τ_E FP (s) | Q_eng FP |
|---|---|---|---|---|---|
| 0.8 | 0.025 | 3402 | 0.28 | 0.24 | 0.51 |
| 1.0 | 0.045 | 1920 | 0.30 | 0.30 | 0.59 |
| 1.1 | 0.057 | 1504 | 0.31 | 0.33 | 0.63 |
| 1.4 (Helios assumption) | 0.106 | 810 | 0.36 | 0.42 | 0.76 |
| 2.7 | 0.57 | 150 | 1.02 | 0.80 | 1.53 |
| 3.4 | 1.03 | 83 | 2.25 | 1.01 | 2.17 |

**Reading the table.**
- At τ ≈ 1 s the two modes agree, because 86 MW is about W/τ. That is why the critic's "f_ren ≈ 3" stands in both modes.
- The fixed-P mode is not self-consistent: at f_ren = 1 the plasma would lose 289 MW, not 86.
- Over A 6-12 and ι 0.8-1.0, $Q_{eng}$ = 1 needs $f_{ren}$ 2.2-3.1, and $Q_{eng}$ = 3 needs 3.6-3.8 at A = 10.

**Rescue attempts.**
- Freeing T (4-30 keV) and ⟨β⟩ (up to the 5% design value) at V = 80 m³ and 6 T gives at best 0.34 at $f_{ren}$ = 1 and 0.46 at 1.4. The best is at T 6-7 keV, inside the grid.
- Letting ⟨β⟩ go to 10%, twice the design value, gives at most 0.42 at $f_{ren}$ = 1 and 0.70 at 1.4.
- At $f_{ren}$ = 1, ⟨β⟩ 5% and ρ = 3, the same ledger reaches $Q_{eng}$ = 1 at V ≈ 660 m³ (6 T) or 130 m³ (9 T), and $Q_{eng}$ = 3 at 1390 m³ (6 T) or 270 m³ (9 T).
- So an "Astra B" survives only as a full-size 9 T QI machine. That is the Stellaris class, and the breathing add-on was already shown to lose to static ρ = 2-3.

### Stellaris-scale QI with the same ledger (self-consistent ISS04, ρ = 3)

Headline: ⟨n_e⟩ ≤ 3.17e20 m⁻³ (Stellaris A, at the Sudo limit), T searched 6-20 keV.

| $f_{ren}$ | best T (keV) | ⟨n_e⟩ (1e20) | τ_E (s) | P_fus (MW) | Heating (MW) | Q_eng (house 5% + 20 MW / 10% + 50 / 15% + 50) |
|---|---|---|---|---|---|---|
| 0.8 | 9 | 3.10 | 0.57 | 2385 | 618 | 1.13 / 1.05 / 0.99 |
| 1.0 | 9 | 3.11 | 1.01 | 2338 | 194 | 2.68 / 2.21 / 1.99 |
| 1.15 | 9 | 3.12 | 1.44 | 2297 | 34 | 7.82 / 4.80 / 3.87 |

Sensitivities. Every row is in `results/astra_b.json` under `stellaris_scale.cases`.

| Case | $f_{ren}$ 0.8 | 1.0 | 1.15 |
|---|---|---|---|
| Density capped (headline) | 0.99-1.13 | 1.99-2.68 | 3.87-7.82 |
| No cap (first pass; best T 7-8 keV, ⟨n_e⟩ 3.5-4.0e20) | 1.06-1.23 | 2.09-2.89 | 4.01-8.63 |
| Sudo cap with our own $P=W/\tau$ (allows 3.2-4.3e20) | 1.06-1.23 | 2.09-2.88 | 3.87-7.82 |
| Density capped, τ × 1.46/1.263 (bias removed) | 1.16-1.35 | 2.52-3.74 | 4.98-14.2 (ignited at 9.5 keV) |

- The density cap costs 3-9%. Removing the τ bias gains back more than that.
- At $f_{ren}$ = 0.8 the plant sits at $Q_{eng}\approx1$ in every case.

**W7-X check** (`results/families.json`).
- The 15.5 MW is W7-X's installed heating (ECRH 8.5 + NBI 7 MW, from the operation-parameters table in the Grulke overview [3]), not the absorbed power in the record phase. That phase began with a "steep rise of stored energy", so $dW/dt\ge0$.
- So $\tau_E=W/(P_{abs}-dW/dt)\ge$ 1.8 MJ / 15.5 MW = 0.116 s is a **lower** bound. The first pass called it an upper bound, which was wrong.
- With ISS04 that bound corresponds to $f_{ren}\ge1$ at a line density of 7.9e19 m⁻³, or $f_{ren}\ge$ 0.8-1.16 over 6-12e19. That is consistent with the measured 0.8-1.1 [5].
- This is a consistency check only, because the line density for that phase was not in the opened source.
- The 1.0-1.4 s the Stellaris-scale points need is therefore at most about 9-12× the W7-X record phase.

### Dipole

| Quantity | Round-1 point | Simpson A [X] | Simpson B [X] |
|---|---|---|---|
| V (m³) | 30 | 1.36e4 | 7.41e3 |
| U_p (MJ) | 65 | 543 (paper) | 263 (paper) |
| ⟨p⟩ = 2U_p/3V (kPa) | 1440 | 26.6 | 23.7 |
| τ_E (s) | 0.65 (assumed) | 3.5 | 5.9 |
| P_fus / V (MW/m³) | 17.4 | 0.049 | 0.032 |
| Implied peaking $\langle p^2\rangle/\langle p\rangle^2$ at 10 / 15 / 20 keV | 1 | 8.88 / 8.28 / 9.32 | 7.33 / 6.84 / 7.69 |
| (first pass, W inferred: 623 / 373 MJ) | | 6.3-7.1 | 3.4-3.8 |
| Q_eng | 4.29 claimed | 3.36 (paper), 3.01 (ours, 25 MW house) | 3.37 (paper), 2.07 (ours) |

**Round-1 geometry recomputed** (30 m³, 3 T, ⟨β⟩ 4.4-4.8% as in the designs).
- $P_{fus}$ is 6.1-7.5 MW with a flat profile. Peaked at 15 keV it is 42-52 MW with B's peaking (6.84) and 51-62 MW with A's (8.28).
- $Q_{eng}$ is 0.13-0.19 flat, 0.54-0.87 with B's peaking and 0.66-1.05 with A's, for any τ from 0.65 s to infinity. At these powers the fixed 25 MW house load dominates.
- Only one corner reaches 1.05: A's peaking, the top design β (4.84%) and τ → ∞. Break-even with infinite confinement is not a plant, so the 30 m³ point stays killed.

**β needed for $Q_{eng}$ = 1:**

| τ_E (s) | flat profile | peaked 6.84× (Simpson B) | peaked 8.28× (Simpson A) |
|---|---|---|---|
| 0.65 | 0.222 | 0.060 | 0.053 |
| 3.5 | 0.139 | 0.052 | 0.047 |
| ∞ | 0.136 | 0.052 | 0.047 |

$Q_{eng}$ = 3 needs ⟨β⟩ 0.082-0.090 peaked and 0.24-0.37 flat.

**Gap to measured plasma.** The thermal $nT$ gap between the round-1 point and LDX (1e18 m⁻³ at 0.2 keV) is 2.25e4.

## Sources

[1]: NIF shot history, https://lmf.llnl.gov/science/pursuit-of-ignition
[2]: IPP W7-X news, https://www.ipp.mpg.de/5532945/w7x
[3]: Grulke, W7-X overview, IAEA FEC 2025, https://conferences.iaea.org/event/392/contributions/35595/attachments/19693/36421/1%20OV_Grulke_V2.pdf
[4]: Grulke synopsis, https://conferences.iaea.org/event/392/contributions/35595/attachments/19693/33741/Grulke_synopsis.pdf
[5]: W7-X confinement contribution, 2026, https://plan.events.mpg.de/event/187/contributions/2546/
[6]: CEA WEST record, https://cea.fr/english/Pages/News/nuclear-fusion-west-beats-the-world-record-for-plasma-duration.aspx
[7]: EAST overview, IAEA FEC 2025, https://conferences.iaea.org/event/392/papers/35587/files/13985-EAST%20Oveview_2025IAEAManus_XG_v3.pdf
[8]: HH70 press report, https://gizmodo.com/it-took-10534-tries-but-a-chinese-fusion-reactor-just-kept-plasma-stable-for-3-hours-2000851001
[9]: DIII-D negative triangularity, https://arxiv.org/abs/2503.10854
[10]: TCV negative triangularity, PSI 2026, https://plan.events.mpg.de/event/187/contributions/2560/
[11]: Stellaris, Fusion Eng. Des. 2025, https://doi.org/10.1016/j.fusengdes.2025.114868 ; Table 5 read from the KIT repository copy, https://publikationen.bibliothek.kit.edu/1000179851/172386752
[12]: Infinity Two baseline physics, J. Plasma Phys., https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/infinity-two-fusion-pilot-plant-baseline-plasma-physics-design/EFAA8FF6D37C95272E9F53AEFFE087A7
[13]: CFS SPARC progress, https://blog.cfs.energy/sparc-progress-doe-milestone-approvals-reflect-cfs-power-plant-maturity/
[13a]: Thea Canis planar coil array, https://arxiv.org/abs/2503.18960
[14]: Thea Helios, https://arxiv.org/html/2512.08027v3
[15]: Simpson D-T dipole designs, https://arxiv.org/abs/2602.20564 ; Tables 5, 6 and 9 read from https://arxiv.org/html/2602.20564
[16]: LDX, IAEA 2010, https://www-pub.iaea.org/MTCD/meetings/PDFplus/2010/cn180/cn180_papers/icc_1-1ra.pdf
[17]: RT-1, IAEA 2010, https://www-pub.iaea.org/MTCD/meetings/PDFplus/2010/cn180/cn180_papers/exc_9-4rb.pdf
[18]: RT-1, Nucl. Fusion 55 (2015) 053019, https://nifs-repository.repo.nii.ac.jp/record/10797/files/Nucl.Fusion55_pp053019.pdf
[19]: OpenStar first plasma, https://arxiv.org/abs/2508.17691
[20]: WHAM status (Forest), 2026, https://www-thphys.physics.ox.ac.uk/research/plasma/wpi/workshop2026_pdfs/forest.pdf ; 17 T first plasma, https://ans.org/news/article-6242/wham-realta-gets-first-plasma-with-17-tesla-magnets-in-mirror-fusion-test
[21]: FuZE-Q, APS DPP 2025, https://archive.aps.org/dpp/2025/gp13/140
[22]: Helion D-T, https://www.helionenergy.com/blog/how-we-conducted-and-measured-d-t-fusion
[23]: TAE Norm, https://pmc.ncbi.nlm.nih.gov/articles/PMC11993635
[24]: ISS04, Nucl. Fusion 45 (2005) 1684, https://doi.org/10.1088/0029-5515/45/12/024

## What would change these verdicts

- **Astra B.** It would come back only if a QI stellarator measured $f_{ren}\ge2.2$ at reactor-relevant collisionality. Nothing since ISS04 has shown more than about 1.15-1.4, and those are design assumptions. A confinement scaling with a weaker power degradation than $P^{-0.61}$ would also help; the self-consistent τ is very sensitive to that exponent.
- **QI at reactor scale.** At $f_{ren}$ = 0.8 the plant already sits at $Q_{eng}\approx$ 1 (0.99-1.13 with the density cap). A W7-X or successor result with $f_{ren}<0.8$ at high density would therefore kill it, as would a density limit well below Sudo at reactor scale. $f_{ren}\ge1.15$ in a larger device would promote it.
- **Dipole, small.** A measured thermal-ion ⟨β⟩ ≥ 0.15 with τ_E ≥ 0.65 s in a dipole would revive a 30 m³ machine. A measured pressure peaking of at least 7-8, together with thermal ⟨β⟩ ≥ 0.06 and τ_E of seconds, would revive it at the peaked line. This is Simpson-like peaking at 25% more β than the designs use, and it needs alphas confined at 3 T.
- **Dipole, Simpson scale.** The first thermal-plasma τ_E from OpenStar or a successor, compared with the 3.5-5.9 s the design assumes, would decide it.
- **IFE.** Any NIF shot with G ≥ 10, or a driver with η_d ≥ 0.2, would cut the gap from 5× to 2×.
- **SFS pinch and mirror.** A published field-recovery fraction (SFS), or a multi-stage DEC above 0.5 at more than kW scale (mirror), would move them. No 2025-26 source gives either.

## Limits

- All models are 0-D with flat profiles, except that the dipole uses a peaking factor taken from Simpson.
- The stellarator density limit is applied as a fixed cap at Stellaris A's density. A P-dependent Sudo cap is a sensitivity only.
- The ledger adds $P_{br}$ on top of $W/\tau$, while ISS04's P already includes radiation. At the Astra point this is 3.7 MW against 1920 MW and changes Q_eng by 1e-4 (`brem_double_count` in `results/astra_b.json`).
- The ledger is round 1's: 0.42 thermal-to-electric on $P_f+P_h$, η_h 0.6, and a fixed or fractional house load.
- ISS04 is used outside its database: at 6-9 T and at reactor density.
- Snippet-only numbers (zap-1, inf2-2, nt-2) are flagged in the evidence note column. No verdict here rests on them alone.

## Response to review

`REVIEW.md` is kept as written. Every number below comes from `run.sh`, and the verifier's own scripts in `review/` are untouched.

**A. Dipole stored energy (accepted, fixed).**
- `dipole.py` now takes U_p = 543 / 263 MJ from Simpson Table 6, which I opened in the arXiv HTML. The new evidence row is dip-8.
- Results:
  - ⟨p⟩ is 26.6 / 23.7 kPa.
  - Implied peaking at 10/15/20 keV is 8.88/8.28/9.32 (A) and 7.33/6.84/7.69 (B). This is the verifier's number exactly.
  - The 30 m³ scan now runs with both A and B peaking.
  - $Q_{eng}$ is 0.66-1.05 with A's peaking, matching the verifier, and 0.54-0.87 with B's.
  - ⟨β⟩ for $Q_{eng}$ = 1 is 0.047-0.053 with A and 0.052-0.060 with B.
- The verifier's explanation checks out. Subtracting P_brem 21.5 MW from the first-pass loss gives 547 MJ against the paper's 543 MJ. For B, the same subtraction gives 317 MJ against 263 MJ, so B also has another loss channel that this simple balance does not capture.
- I added the alpha-confinement gap the verifier raised to the verdict row and the Limits section.
- **Verdict unchanged:** killed. $Q_{eng}$ reaches 1.05 only at τ → ∞ and the top design β.

**B. Stellaris τ bias is 14%, not 6-7% (accepted, fixed).**
- `stellaris_scale.tau_check` now reports 1.257 s against 1.46 s, a ratio of 0.861.
- The benchmark table shows both rows: the ledger settings (0.86) and the grid mid-point (0.94).
- The bias is now run as a sensitivity: τ × 1.46/1.263 with the density cap. That gives 1.16-1.35 / 2.52-3.74 / 4.98-14.2 at $f_{ren}$ 0.8 / 1.0 / 1.15. As the verifier said, the bias is conservative.
- **Verdict unchanged:** survives.

**C. Stellaris best points above the density limit (accepted, fixed).**
- `stellaris_scale()` now searches T 6-20 keV in 0.5 keV steps under ⟨n_e⟩ ≤ 3.17e20. I confirmed that cap in the KIT copy of Stellaris Table 5: ⟨n_e⟩/n_Sudo = 1.00, P/S 1.18 MW/m², S 327 m². The new evidence row is stel-4.
- The best T is now 9 keV, inside the grid, and the result matches the verifier exactly: 0.99-1.13 / 1.99-2.68 / 3.87-7.82.
- Our Sudo formula reproduces the paper's 3.17e20, giving 3.18e20 from the paper's P.
- One check runs the other way. With our own loss power $P=W/\tau$, the Sudo limit at the low-T points is 3.5-4.3e20, so the uncapped points would mostly pass. The fixed 3.17e20 cap is the stricter choice, and it is the one I use for the headline.
- **Verdict unchanged:** survives. $Q_{eng}\approx$ 1 at $f_{ren}$ 0.8 is now stated as the kill line.

**D1. NIF gain and missing shots (accepted, fixed).**
- `families.py` now uses the page's stated gain where the page gives one: 1.74 for 2025-10-01. The computed 1.69 is kept beside it.
- It reads every shot on the LLNL page: 2023-10-08 (2.4 MJ, laser 1.9 MJ), 2023-10-30 (3.4 MJ, 2.2), 2024-11-18 (4.1 MJ, 2.2) and 2025-06-22 (2.4 MJ, laser not stated).
- The best G is still 4.13, and G needed is still 9.7-31.1.

**D2. W7-X 15.5 MW (checked; the first pass had the bound the wrong way round).**
- I opened the Grulke FEC 2025 overview [3]. ECRH 8.5 MW and NBI 7 MW appear in the operation-parameters table as installed values, with more than 10 MW each planned. The record phase is described as a "steep rise of stored energy to W_dia = 1.8 MJ … for ≈ 2 s", and the absorbed power is not stated.
- Since $P_{abs}\le$ 15.5 MW and $dW/dt\ge0$, $\tau_E\ge$ 0.116 s is a lower bound, not an upper one. Row w7x-5 is relabelled, and `w7x_check()` and the text now say lower bound.
- That makes the needed τ growth to Stellaris scale at most about 9-12×, so the change only helps the "survives" verdict.

**Minor: grid-edge optimum in the Astra B rescue (accepted, fixed).**
- The rescue grid is now T 4-30 keV and ⟨β⟩ 0.5-10%.
- Within the design range (⟨β⟩ ≤ 5%) the best is unchanged: 0.34 at $f_{ren}$ 1 and 0.46 at 1.4, at T 6-7 keV, inside the grid.
- With ⟨β⟩ ≤ 10% it is 0.42 and 0.70. That is the verifier's 0.43 and 0.71 to within grid spacing.
- **Kill unchanged.**

**Minor: bremsstrahlung double count (checked, negligible, left in).**
- P_br is 3.7 MW against W/τ = 1920 MW at the Astra point.
- Taking it out of the loss changes $Q_{eng}$ from 0.2964 to 0.2965 (`brem_double_count`).
- Keeping it is conservative.
