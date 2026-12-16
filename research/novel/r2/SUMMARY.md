# Novel-concept fusion swarm, round 2: synthesis

Written 2026-12-14 by the lab lead (a8917), from the ten round-2 tracks in this folder. Updated 2026-12-15 with the SFS pinch track's second revision. Each track has a `README.md` (the track's own result) and a `REVIEW.md` (an independent reviewer who reran its code).

**Tags.** [M] means measured, quoted from a source. [X] means extrapolated or modelled by a source. [N] means new: computed by a track or its reviewer.

Unless a line says otherwise, the figure quoted is the one that holds after the track's review: the reviewer's number when the review overturned the track, otherwise the track's number.

**Bottom line.** Round 2 promoted no reactor concept. Nothing clears $Q_{eng}\ge3$ with its weakest input set to a measured value. Round 1's two leaders both fell:
- The SFS pinch's short-column 5.8 was a modelling error. With the radius floor enforced, it is 0.62 in the review and 0.66 in the track's own second revision.
- The centrifugal mirror is killed at a 3 MV drive voltage ($Q_p<4$).

What is left is a short list of **conditional** survivors for round 3. Each one rests on a single input that nobody has measured. The garage ladder came out of round 2 with a clear build order.

---

## 1. Verdicts

| Track | Concept | Verdict after review | Figure that holds | What it rests on |
|---|---|---|---|---|
| sfs-pinch | Short SFS column (0.75 m, 1.5 MA) | **killed** | 0.66 at 1.5 MA and 0.68 at the best 0.75 m point, with the radius floor enforced in every phase (FuZE adiabat). With the floor heat free, 1.53 at best. On the anchor adiabat, 1.88 at 1.5 MA [N, track second revision]. The review found 0.62 and the same 1.88 | The first pass clamped only after the current rise, so the column collapsed 9x below its adiabat. The second revision enforces the floor in every phase and charges the heat that holds it to the driver |
| sfs-pinch | Long column with field recovery | **weak, not promoted** | 1.215 at best on the FuZE adiabat (6 MA, 5 m, recovery 0.6); 0.97 at 5 m and ≤3 µs. Below 1 with no recovery (0.89), at reactivity multiplier 0.3 (0.71), at the measured end flow (0.93), or with the end-electrode heat not recovered (0.98). 1.5 only past the grid edge (1.83 at 7 m and a 20 µs pulse). On the anchor adiabat, 3.52 [N, track second revision] | Which adiabat is real, the reactivity multiplier, and m=0 shear: no point is consistent with the shear FuZE-Q measured |
| centrifugal-mirror | E×B rotating mirror with an end-loss direct converter | **killed at ≤3 MV** | $Q_p<4$. 1.61 nominal, 0.995 pessimistic. At 5 MV, 2.4 | The kill holds with oxygen impurity. With argon or $Z_{eff}$ 1.5, $Q_p$ passes 4. So the kill depends on the impurity, and a 5 MV drive is unproven |
| recent-results | QI stellarator at reactor scale (Stellaris class) | **survives** | 0.99-1.13 at renormalisation $f_{ren}$ 0.8; 2.0-2.7 at 1.0 [N] | The confinement factor $f_{ren}$. W7-X measured 0.8-1.1 [M] |
| recent-results | Astra B ash-breathing QI | **killed** | 0.27-0.35 [N] | τ_E 0.02-0.10 s, not 1 s |
| recent-results | Levitated dipole at Simpson scale | survives on paper | 2.1-3.0 in our ledger [N] | No dipole has measured ion confinement or alpha heating |
| killed-second-look | Thermal-barrier tandem mirror on 17-25 T HTS chokes | **survives, conditional** | About 1.06-1.09; ≥1 needs a 60 m central cell (97 m overall) [N] | MINIMARS plug physics, never demonstrated |
| killed-second-look | RF ponderomotive plug, POPS, square-well QI chain, Li-wall tokamak | killed | RF field cannot reach the plasma; POPS $Q_{pl}\le0.03$; QI chain dominated by compact QI; Li wall folds into the baseline as a wall option | |
| focus-jets-ct | PJMIF (plasma-jet magneto-inertial fusion) | **survives, weak** | 3.95 optimistic, 2.11 nominal [N] | Jet merging and liner uniformity |
| focus-jets-ct | Dense plasma focus, CT/MTF, RCL | killed | All below 1 at measured transport | |
| frc-pulsed | D-T merged-FRC compression | **killed** | 0.26 optimistic-measured [N] | |
| hot-ion-dhe3 | Electron-cool D-He3 spherical tokamak | **killed** | ≤0.57 [N]. The $T_e\approx T_i$ variant reaches 1.03 only at H 2.0, and burns 35 kg of He-3 a year | |
| blanket-gain | Be + FLiBe blanket multiplier (all concepts) | **holds; no class changes** | Blanket multiplication $M$ ≈ 1.59 at TBR 1.24. That lowers the fusion gain needed by 19-27% for pinch, torus and IFE, and 5-11% for the mirror [N] | Needs 15-20 cm of Be plus FLiBe in a closed geometry |
| cost-scaling | Every survivor against the tokamak baseline | **no concept promoted** | Fixed plant floor about \$370-414M. The cheapest real $Q_{eng}=1$ unit is the 5 MV mirror at 0.87 B\$ central (0.64 anchored). Nothing reaches 50 MWe net below about 1.47 B\$. At equal output, only the 5 MV mirror beats the $H\le1.3$ tokamak, and only on central costs (0.73; anchored 1.05) | The review found the baseline "Q1 unit" actually makes about 50 MWe, so equal-output (N50) is the fair comparison |
| garage-ladder | D-D demonstrator rungs | **R2 ring-back and R4 SFS pinch promoted; R0, R1, R3b survive; R3a, Orbitron, R5 killed** | R0 (He-3 counter calibration on the fusor) first, then R1 (beam-target), then R2 (bank ring-back, no gas), then R4 (100-150 kA SFS pinch) | The review found the 100 kA spark gap undersized. The fixed switch raises the ladder's cost |

---

## 2. What round 2 changed

1. **The SFS pinch is no longer the lead concept.** Round 1 ranked it first. Round 2's track found 5.8. The reviewer showed that number came from a column allowed to collapse below its own adiabat: the model rewarded losses (more end loss gave higher Q). The track's second revision enforces the radius floor in every phase and charges its heat to the driver. The short column is killed (0.66-0.68). The long column with field recovery reaches 1.215 on the FuZE adiabat and 3.52 on the anchor, so its verdict rests on which adiabat a 1-6 MA column follows.
2. **The centrifugal mirror is killed at the voltage the lab accepts (3 MV).** It is alive only at 5 MV, which nobody has held across an insulator under neutrons, or with a heavier impurity than oxygen. Both are round-3 questions, not survivors.
3. **The best-supported non-tokamak path is a reactor-scale QI stellarator.** Its gain hinges on one measurable factor ($f_{ren}$). W7-X's measured range (0.8-1.1) straddles break-even. This is a known design family, not an invention of ours.
4. **The blanket helps everyone by the same factor and changes no ranking.** It should go into every concept's ledger as a standard option.
5. **The tokamak baseline stands as the reference.** Its own review (`../../review/R-review.md`) withdrew its headline, so the rescan under the stricter bar decides whether it stays above 3.

---

## 3. Round 3

Each round-3 track targets one unmeasured input, and kills or promotes on that input alone.

| Track | Question | Kill if | Promote if |
|---|---|---|---|
| Tandem mirror | Does a thermal-barrier plug hold with today's HTS chokes and ECRH, in a 1-D plug model checked against TMX-U/GAMMA-10 data? | Plug potential needs > 2x MINIMARS heating | $Q_{eng}\ge1.5$ at < 100 m overall |
| QI stellarator | What $f_{ren}$ does a 1-D transport model of a published QI equilibrium give, and what does a heating-power scan do to it? | $f_{ren}<0.9$ at reactor β | $f_{ren}\ge1.0$ with house loads held |
| PJMIF | Jet merging and liner uniformity in a 2-D model at the 2.11 nominal point | Liner asymmetry > 10% at stagnation | Nominal ≥ 2 holds in 2-D |
| Centrifugal mirror | Impurity case (Ar, $Z_{eff}$ 1.5) at 3 MV, with self-consistent $T_e$ | $Q_p<4$ with argon | $Q_p\ge4$ at 3 MV |
| SFS long column | The floor-enforced model (now in the track's own code), scanning length, pulse length and recovery fraction, with alpha heating | Below 1 on both adiabats at $r=0.8$ (round 2: not triggered, 1.16 on the FuZE adiabat at ≤3 µs) | ≥1.5 on the FuZE adiabat (round 2: not reached inside the grid, best 1.215) |

---

## 4. Files

- Each track's folder holds its scripts, `results/`, `README.md` and `REVIEW.md`. A reviewer's rerun scripts are in that track's `review/` folder.
- Round 1's synthesis is in `../r1/SUMMARY.md`.
