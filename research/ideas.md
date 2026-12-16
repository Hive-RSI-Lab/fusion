# Ideas that could shrink the net-energy machine, tested in the benchmarked codes

Written 2026-12-16 for ladder rung N1. Four ideas went through the lab's benchmarked codes, scored on the same reactor and the same gate. One is the lead and is not yet proven, one is held until a test backs its efficiency, and two are killed.

**How to read the numbers.**
- Q_eng is gross electric ÷ recirculated electric, from `reactor/plant.py`.
- Each cell is nominal / adverse on IPB98(y,2), then the same on the 2026 fit, with net MWe in brackets.
- The adverse case is the scan's re-tuned adverse plasma with heating wall-plug 0.40, the cryoplant ×2 and every load held at the larger of its design size and the adverse point's own size (held loads never fall below design).
- The gate: nominal ≥ 3 and adverse > 1 on both scalings, with line-average Greenwald ≤ 0.90. Heating wall-plug and η_th are fixed at 0.5 and 0.40 unless a test backs another value.
- Tags: [N] computed by this lab, [X] a source's model, [M] measured.

**The machine.** The scan's closest design is a pulsed tokamak, R0 7.5 m, B0 11 T, q* 3.36, 18.8 MA, with 50 MW of installed heating. With every assumption at the gate, it misses by 7 % on nominal Q_eng. Every idea below is scored on that machine, re-picked at its best operating point under each idea.

## The codes and their checks

| Code | Role here | Benchmark | Result | Where |
|---|---|---|---|---|
| `reactor/plant.py` | plant power ledger, cost | ARC 2015 published power flow [X], paper's load scope | within 1 % on every quantity | `reactor/plant.md` |
| cfspopcon 9.0.2 | 0-D operating point | ARC V3A and ITER Q = 10 [X], published heating held fixed | P_fus +9.0 % and +9.1 %; Q +9.2 % and +9.1 % | `reactor/benchmark.md` §6 |
| OpenMC | breeding, multiplication, coil fluence | Bae et al. 2022 ARC model [X] | TBR 1.049 vs 1.054; each region's heating within 10 % | `reactor/neutronics.md` |
| OpenMC | thick Be multiplication | Be spheres 3.2 to 19.8 cm [M] | C/E 0.97 to 1.04 (12 of 14 points inside the experiment's error) | `research/novel/r2/blanket-gain/README.md` |
| TORAX 2.0 | 1-D time-dependent transport | runs its example case; no published machine matched yet | cross-check only | `reactor/tools.md` |

SPARC is the one benchmark the 0-D model misses (+47 % P_fus, +53 % Q with its heating fixed), so a design that leans on SPARC-like assumptions is not trusted (`reactor/benchmark.md` §6).

## Results

| Idea | How it would shrink the machine | Codes | R7.5 Q_eng, IPB98 | R7.5 Q_eng, 2026 fit | Verdict |
|---|---|---|---|---|---|
| Baseline at the gate (M 1.2) | — | plant.py, cfspopcon | 2.80 (455) / 1.79 (245) | 2.86 (408) / 2.49 (459) | fails nominal |
| Own blanket, 3 cm Be (M 1.190) | — | OpenMC, plant.py, cfspopcon | 2.79 (451) / 1.79 (242) | 2.85 (404) / 2.48 (455) | fails nominal |
| **1. Thick beryllium multiplier**, 20 cm all round, 4 % ports (M 1.437 at blanket temperature) | more heat per fusion neutron, so less fusion power, and a smaller machine, per net MWe | OpenMC, plant.py, cfspopcon | **3.06 (553) / 1.98 (317)** | **3.12 (494) / 2.73 (564)** | **lead, not yet proven** |
| 1a. same, 20 cm outboard / 3 cm inboard, 4 % ports (M 1.348) | as above, less Be and no inboard build | OpenMC, plant.py, cfspopcon | 2.96 (516) / 1.91 (290) | 3.03 (462) / 2.64 (525) | fails IPB98 nominal |
| **2. sCO2 direct cycle** (η_th 0.464, seal make-up 2.0 MW) | higher cycle efficiency per MW of heat | plant.py, cfspopcon | 3.18 (563) / 2.04 (329) | 3.25 (503) / 2.83 (576) | **held**: passes only at its own η_th |
| 2a. sCO2 behind an intermediate loop (η_th 0.447) | as above, avoids freezing salt in the heat exchanger | plant.py, cfspopcon | 2.86 (514) / 1.86 (286) | 2.91 (459) / 2.56 (522) | fails nominal |
| **3. High-efficiency klystron current drive**, klystron 0.70 (chain 0.495) | cheaper current drive, less recirculated power | plant.py, cfspopcon | 2.79 (455) / 1.79 (244) | 2.86 (407) / 2.48 (458) | **killed**: no gain over the gate's 0.5 |
| 3a. same, klystron 0.60 (chain 0.425) | — | plant.py, cfspopcon | 2.66 (442) / 1.68 (225) | 2.74 (398) / 2.35 (441) | worse than the gate |
| **4. Inductive ignited ARC** (no current drive, ignited H-mode) | drop the current-drive plant | cfspopcon, TORAX, own 1-D | P_fus 4.9 MW converged; Q_eng 1.05 (H-mode locked, no ECCD), 0.83 with 7.5 MW ECCD, against a bar of about 2.4 | — | **killed** at grid convergence |

Regenerate: idea 1 with `reactor/scan/what_if.py blankets` (writes `reactor/results/what_if_blankets.md`); ideas 2 and 3 with `research/invent/r2-stack/stack.py` (writes `stack.md`; the net MWe above come from the same `r75()` call, reading `d["nom"]["P_net"]` and the adverse `P_net`); idea 4 with `research/invent/w4-inductive-ignited-arc/conv/` (see `conv.md`).

### 1. Thick beryllium multiplier: the lead, not yet proven

- **Result [N].** With 20 cm of Be all round and ports charged as a 7 % cut in multiplication, the R7.5 machine passes on both scalings with net output of 494 to 553 MWe nominal. Across the scan, 33 designs on 6 machines pass. The cheapest pass is PT R9.5 B9 q* 3.36 at 75 MW heating: 3.12 / 3.04 nominal, 1.58 / 1.74 adverse, at 17,407 / 16,226 $/kWe lean. Without any extra multiplication no design passes. Passes start at M 1.39.
- **Cost.** At R7.5: 270 t of Be, about $432M. The inboard Be adds 17 cm to the radial build, which raises the inboard coil field to 18.1 T (limit 23). Breeding TBR 1.362 with ports; coil life is 63 full-power years unported.
- **Why not proven.**
  - The margin at R7.5 is 2 % on nominal IPB98, inside the −3 % to +4 % spread of the Be benchmark (C/E 0.97 to 1.04).
  - The port factor is an estimate from 1-D void studies, not a 3-D port model.
  - The outboard-only option (1a) fails once ports are counted.
  - The OpenMC rows and the plant rows have not had an independent check.
- **Next.** A 3-D port model of both builds, then an independent rerun of the neutronics and the plant rows.

### 2. sCO2 direct cycle: held, not counted

- **Result [N].** At its own efficiency (0.464 net, from the deep study of the round-1 survivor, `research/invent/w7-sco2-flibe/deep/`) the R7.5 machine passes with the gate's own blanket: 3.18 / 3.25 nominal, 2.04 / 2.83 adverse, about 500 to 560 MWe net.
- **Why held.** The gate fixes η_th at 0.40 until a test backs a higher value. The direct heat exchanger has a freezing risk: FLiBe freezes at 732 K and the CO2 enters at about 715 K. In the deep check a channel freezes at steady state below about 52 % of mean salt flow, and a pump trip plugs the exchanger in 37 s unless the CO2 is isolated fast. Tritium permeation into the CO2 is not priced. The intermediate loop that removes these risks drops the cycle to 0.447, and the machine fails at 2.86 / 2.91.
- **What would count.** A loop test or a vendor-qualified design of a salt-to-CO2 printed-circuit exchanger that holds the salt above freezing at the CO2 inlet temperature.

### 3. High-efficiency klystron current drive: killed as a shrink lever

- **Result [N].** At a 0.70 klystron, the whole chain (supply 0.95 × klystron × transmission 0.76, 2 % auxiliaries) comes to 0.495, the same as the gate's 0.5, so the score does not move (2.79 vs 2.80). At 0.60 the machine gets worse.
- **Why killed.** Transmission losses eat the klystron's gain. It stays useful only as a heating source, not as a way to shrink the machine.

### 4. Inductive ignited ARC: killed at convergence

- **Result [N].** The idea was to run ARC V0 inductively and ignited, dropping the current-drive plant. At converged grids (N = 100, 200, 400; 0.9 % change from 200 to 400) the flat-top falls back to L-mode within about 1.5 s on 5 MW of control power, and P_fus settles at 4.9 MW. Even with H-mode held artificially, the burn reaches 148 MW and Q_eng 1.05 (0.83 with 7.5 MW of ECCD), far under the bar of about 2.4. TORAX with the same pedestal never reaches H-mode (about 4.6 MW).
- **Why killed.** The earlier coarse-grid result that made it look ignited was a resolution artefact.

## Other ideas, not yet in the benchmarked codes

- **Invention round 1** (`research/invent/SUMMARY.md`): two survivors on the ARC V0 bar of 1.836, the field-aligned heat pipe at 1.97 (1.86 to 2.06) and the THz mirror wall at 1.86 (1.84 to 1.90). Both rest on an engineering part nobody has built. They have not been run through the scan yet.
- **Compact track** (`research/invent/SUMMARY_compact.md`): 13 of 13 small-machine concepts killed.
- **Novel-concept rounds 1 to 3** (`research/novel/r1/`, `r2/`, `r3/SUMMARY.md`): round 3 left a quasi-isodynamic stellarator with peaked density as the lead outside the tokamak, with a tandem mirror and a long sheared-flow Z-pinch as fallbacks. Round 4 tests whether each one's key assumption holds.

## Verdict for N1

Four ideas were tested in benchmarked codes on one machine and one gate. Thick Be is the only one that lets a design pass on the gate's fixed efficiencies, and its margin is inside its own data uncertainty, so it stays the lead, not the answer, until the 3-D port model and an independent check land. The sCO2 cycle would pass with room to spare if its efficiency were demonstrated; that is the clearest experiment for a lab outside the plasma.
