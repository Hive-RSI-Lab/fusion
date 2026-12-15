# Review of round-2 track `recent-results`

Independent verifier review. I did not edit the track's files. My own scripts and their output are in `review/`.

**Bottom line.** All eight verdicts hold. The decisive Astra B number reproduces exactly from my own code: self-consistent ISS04 τ_E is 0.045 s at f_ren = 1, and Q_eng is 0.30. Three findings change numbers but no verdict:
- **Biggest finding.** The dipole peaking factor is inferred from an overestimated stored energy. That understates the peaked 30 m³ numbers by about 30%.
- The Stellaris-scale ledger runs about 14% low on τ, not the 6-7% the README states.
- The best Stellaris-scale points sit above the Sudo density limit.

## 1. Reproduction

- I saved a copy of `results/` and ran `bash research/novel/r2/recent-results/run.sh` from scratch. It takes a few seconds.
- All 9 result files came out byte-identical to the committed ones (`cmp`).
- The printed values match the README:
  - Astra B, self-consistent (SC): τ 0.019-0.099 s, Q_eng 0.27-0.35.
  - Astra B, fixed P (FP): τ 0.21-0.41 s, Q_eng 0.47-0.74.
  - f_ren needed for Q_eng = 1: 2.17-3.06.
  - V needed for Q_eng = 1: 658 m³ at 6 T, 126 m³ at 9 T.
  - Stellaris-scale Q_eng: 1.06-1.23, 2.09-2.88 and 4.01-8.63.
  - The dipole port check is exact. The 30 m³ scan gives 0.13-0.19 flat and 0.50-0.80 peaked.
  - IFE gain needed: G 9.7-31.1.

**Reproduction: pass.**

## 2. Physics and units

These are correct:
- **`fus.py`:** the Bosch-Hale port, keV = 1.602e-16 J and E_DT = 17.59 MeV. Its σv matches my own independent Bosch-Hale code.
- **`iss04.py`:** the ISS04 exponents, the 0.134 coefficient with n in 1e19, P in MW, and the self-consistent algebra τ = (C W^-0.61)^(1/0.39). This reproduces Stellaris Eq. A.8 (the f_ren^2.56 exponent and the others).
- **Geometry:** V = 2π²Ra², a = (V/(2π²A))^(1/3).
- **Pressure:** p = β B²/2μ0.
- **Densities:** n_e = p/((2-f)T) with ash fraction f.
- **Fusion power:** P_f = ¼ n_DT² σv E V.
- **Alpha fraction:** 0.2.
- **Bremsstrahlung:** 5.35e-37 n² √T.

No factor-of-2, 4π or eV/keV errors were found.

Minor points that do not change any verdict:
- **Possible double count of bremsstrahlung.** The ISS04 P is total absorbed power, and the ledger adds P_br on top of W/τ. That counts radiation twice, but the effect is negligible: about 4 MW against 1920 MW at the Astra point.
- **Grid-edge optima.** The Astra "rescue" search tops out at the grid edges (T = 6 keV, β = 5%). I extended the search to T 4-30 keV and ⟨β⟩ 1-10% in `review/recompute.py`:
  - Best SC Q_eng is 0.43 at f_ren = 1 and 0.71 at f_ren = 1.4.
  - The kill is robust to the grid.

## 3. Benchmarks (opened and compared)

- **Stellaris, Lion et al. 2025 (KIT repository PDF), Table 5.** I confirmed a 1.3 m, R 12.74 m, B 9 T, V 425 m³, f_ren 1.0, ⟨β⟩ 2.76/2.81%, ⟨n_e⟩ 3.17/4.21e20, P_fus 2700 MW, W 504.65/533.14 MJ and τ_E 1.46/1.99 s. Eq. A.7 (0.134) and the Eq. A.8 exponents (2.56, 2.72, 2.15, 1.05, -0.18, 0.08, -1.56) are as the README states. The README benchmark row is honest about its 0.94 ratio.
- **Simpson et al., arXiv 2602.20564, Table 6.** I confirmed P_fus 667/237 MW, ⟨β⟩ 4.37/4.84%, V 1.36e4/7.41e3 m³, τ_e 3.5/5.9 s, P_aux 44.5/15.8 MW, gross 296/106 MWe and net 208/74.5 MWe. The README's gross-electric benchmark (1.01/1.00) is correct. See finding A for the stored energy.
- **PROCESS ISS04 cross-check.** 0.31073 s, the same as ours.
- **Round 1.** The round-1 ISS04 numbers (0.37/0.33/0.31/0.29 s) match `r1/astra.critique.md`.

## 4. Citations opened

| Ref | Claim leaned on | Status |
|---|---|---|
| [5] Dinklage, PSI 2026 abstract | W7-X f_ren roughly 0.8-1.1; pulses up to 43 s | Confirmed. The abstract gives no density or field for the f_ren values |
| [2] IPP W7-X news | Record triple product "in long plasma discharges", sustained 43 s | Confirmed. The README correctly keeps the 43 s duration (w7x-1) separate from the 1.12e20 2 s phase (w7x-2) |
| [4] Grulke synopsis, IAEA FEC 2025 | 1.8 MJ stored energy, triple-product record in stellarators | Confirmed. I did not find the 15.5 MW in the synopsis; it is cited from the overview [3], which I did not open |
| [1] NIF, LLNL page | 8.6 MJ / 2.08 MJ, G 4.13; 3.5 MJ, G 1.74; 7.9 MJ, G ≈ 3.8; 2.2 MJ, G > 1 | Confirmed. Minor issues below |
| [11] Stellaris | See section 3 | Confirmed |
| [15] Simpson | See section 3 | Confirmed, except the stored energy the track infers (finding A) |
| [17] RT-1, IAEA 2010 | τ_hot 0.6 s, local β 0.7, hot electrons ~50 keV | Confirmed (abstract): "maximum local beta value has reached 70%"; "Confinement time of the hot component plasma is 0.6s" |

**Minor NIF citation issues:**
- `families.py` computes the 2025-10-01 gain as 3.5/2.065 = 1.69, while the page says 1.74.
- The table omits several smaller shots on the page: 2023-10-08 (2.4 MJ), 2023-10-30 (3.4 MJ), 2024-11-18 (4.1 MJ) and 2025-06-22 (2.4 MJ). This does not affect the "best G 4.13" claim.

## 5. Independent recompute of the decisive number

`review/recompute.py`, with output in `review/recompute.out`, writes its own Bosch-Hale, ISS04 and ledger and imports nothing from the track.

Astra B at A 10, ι 0.9, 6 T, ⟨β⟩ 5%, 15 keV, 80 m³:

| f_ren | τ_E SC (s) | W/τ (MW) | Q_eng SC | τ_E FP (s) | Q_eng FP |
|---|---|---|---|---|---|
| 0.8 | 0.0253 | 3402 | 0.277 | 0.238 | 0.513 |
| 1.0 | 0.0448 | 1920 | 0.296 | 0.298 | 0.589 |
| 1.1 | 0.0572 | 1504 | 0.309 | 0.327 | 0.629 |
| 1.4 | 0.1061 | 810 | 0.360 | 0.417 | 0.758 |

- The table is identical to the README's Astra B table.
- f_ren for Q_eng = 1 is 2.68 at this A and ι, inside the README's 2.2-3.1.
- Even if the track's ISS04 τ is biased about 14% low (finding B), that is equivalent to f_ren about 5% low, because τ_SC ∝ f_ren^2.56. The needed f_ren would still be about 2.1-2.9, against a measured 0.8-1.1.

## Findings

### A. Dipole: stored energy inferred instead of taken from the paper, so the peaked 30 m³ numbers are understated (does not change the verdict)

- **What the track does.** `dipole.py` sets W = τ(P_aux + P_fus/5). That gives 623 / 373 MJ, so ⟨p⟩ is 30.5 / 33.5 kPa.
- **What the paper says.** Simpson Table 6 states U_p = 543 / 263 MJ ("The total stored energy in Reactor A is U_p = 543 MJ"). The difference for A is roughly the 21.5 MW bremsstrahlung, which the paper removes from the transport loss and the track leaves in. In effect, the inference misses a loss channel.
- **Corrected values** (`review/recompute.py`):
  - ⟨p⟩ is 26.6 / 23.7 kPa.
  - Implied peaking ⟨p²⟩/⟨p⟩² is 8.3-9.3 (A) and 6.8-7.7 (B), against the track's 6.3-7.1 and 3.4-3.8.
- **Effect at 30 m³, 3 T, 15 keV** with the track's own ledger and A's corrected peaking of 8.28:

  | | Track (6.3×) | Corrected (8.28×) |
  |---|---|---|
  | P_fus | 39-47 MW | 51-62 MW |
  | Q_eng | 0.50-0.80 | 0.66-1.05 |
  | ⟨β⟩ needed for Q_eng = 1 | 0.054-0.063 | 0.047-0.053 |

- **What still holds.**
  - The verdict on the round-1 point itself (β 0.40, τ 0.65 s, Q_eng 4.29 claimed). Those τ and β are hot-electron values (RT-1, confirmed), and that is unaffected.
  - A 30 m³ dipole at design β is at best at break-even (Q_eng ≈ 1 only at τ → ∞). That is not a plant, so "killed" still holds.
- **What the README should change.**
  - The "0.50-0.80 peaked" and "needs ⟨β⟩ 0.054-0.063" figures, and the "what would revive it" line (peaking ≥ 6 with ⟨β⟩ ≥ 0.06), should use the paper's U_p.
  - The Simpson B peaking (3.4-3.8) is off by about 2×.
- **Not checked by the track.** It also does not check alpha confinement at 30 m³ and 3 T. Simpson's pressure peak sits at the prompt-alpha-loss limit at reactor scale. That would likely strengthen the kill.

### B. Stellaris-scale τ bias is about 14%, not 6-7% (conservative; does not change the verdict)

- The README's 6-7% (1.37 s against 1.46 s) uses the mid-point of an n_line/n_vol 1.0-1.1 and ι 0.86-0.98 grid in `iss04.py`.
- The ledger that produces the Stellaris-scale Q_eng uses n_line = n_vol and ι 0.9. Its own check (`results/astra_b.json`, `stellaris_scale.tau_check`) gives 1.26 s against 1.46 s, which is 14% low.
- The README should quote the 1.26 s. The bias makes the "survives" Q_eng pessimistic, so the verdict is safe.

### C. Stellaris-scale best points sit above the density limit (minor; does not change the verdict)

- **The problem.** The best T is 7-8 keV, the low edge of the track's T grid. At fixed ⟨β⟩ 2.76% and 9 T, that gives ⟨n_e⟩ ≈ 3.5-4e20. Stellaris point A has 3.17e20 at n/n_Sudo = 1.00.
- **The check.** `review/stellaris_sudo.py` caps the density at 3.17e20 and re-optimises, which gives T = 9 keV:

  | f_ren | Q_eng, density capped | Q_eng, README |
  |---|---|---|
  | 0.8 | 0.99-1.13 | 1.06-1.23 |
  | 1.0 | 1.99-2.68 | 2.09-2.88 |
  | 1.15 | 3.87-7.82 | 4.01-8.63 |

- **Effect.** This is partly offset by finding B. "Survives" at f_ren ≥ 1 is unaffected. At f_ren 0.8 the machine is at Q_eng ≈ 1, as the README's "what would change" section already says.

### D. Minor

- **NIF.** The gain is 1.69 against 1.74, and some smaller shots are omitted (section 4).
- **W7-X power.** The 15.5 MW heating power for the W7-X τ ≤ 0.116 s bound comes from the Grulke overview, which I did not open. The 1.8 MJ is confirmed.

## Verdict by verdict

| Verdict | Holds? | Note |
|---|---|---|
| Astra B (80 m³, 6 T) **killed** | **Yes, robustly** | Reproduced independently. Q_eng 0.28-0.31 at measured f_ren and at most 0.43 for any T and ⟨β⟩ ≤ 10% at f_ren = 1. It needs f_ren ≈ 2.7 |
| QI at reactor scale **survives** | **Yes** | Q_eng ≈ 2-2.7 at f_ren = 1 even with the density cap. The ledger is conservative on τ |
| Dipole, round-1 point **killed** | **Yes** | τ and β are hot-electron numbers (RT-1 confirmed). The peaked 30 m³ figures should be revised upward per finding A, to Q_eng 0.66-1.05, but that is still no plant |
| Dipole at Simpson scale **survives** | **Yes** | Gross electric reproduced. It survives on design assumptions only, as the README says |
| Laser IFE **survives** | **Yes** (lightly checked) | NIF numbers confirmed. G needed 9.7-31.1 against a best of 4.13 is stated as a gap, not a kill |
| SFS Z-pinch, centrifugal mirror **survive** | **Yes** (lightly checked) | Neither was killed on evidence. The reproduction matches |
| Li-wall / LiHF / DCRM **stay killed** | **Yes** | No new evidence was offered against the round-1 kills |
