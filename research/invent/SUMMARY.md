# Invention swarm r1: summary

**Question.** Can a mechanism invented from first principles against one physics wall beat the ARC-class
HTS tokamak on whole-plant Q_eng? The bar is ARC V0 on the shared ledger (`common/ledger.py`,
matched to `reactor/plant.py`), which gives **Q_eng 1.836**. The target is about 2.

**How each number was made.**
- An Opus proposer wrote each mechanism and its cited model.
- A fresh Opus refuter wrote `critique.md` and `refute.py`. The refuter's number stands over the proposer's.
- Mechanisms that were not killed got a deep simulation (`deep/deep.md`). A fresh checker then re-ran it
  (`deep/check.md`).
- The ranking below uses the checker's final number. Where no check exists, the deep or refuter number is
  used, and this is marked.

**Result in one line.** Nothing survives as a win. Five mechanisms are **speculative** with a central
Q_eng above the ARC bar. All of them rest on at least one unbuilt component or unconverged model, so none
is **credible** yet. Thirteen were killed: twelve at the refuter and one at the deep-simulation check.

**Read rank 1 with care.** Its checker rated the simulation **not sound**: the operating point disappears
when the grid is refined from N=100 to N=200. Its 2.4 is a ledger value at an assumed operating point, not a
simulated one.

The list of proposals is in each folder's README. `rejected/` holds the further ideas each proposer
ruled out by calculation.

## Survivors, ranked (all speculative)

| # | mechanism | wall | Q_eng final (range) | stands on | decisive uncertainty | cheapest experiment |
|---|---|---|---|---|---|---|
| 1 | [`w4-inductive-ignited-arc`](w4-inductive-ignited-arc/) | W4 recirculating power | **~2.4** (1.55-2.95) | check (sim **not sound**) | Does a converged transport model with an EPED-type pedestal give ~500 MW at ~5 MW heating in the ARC envelope, and how much ECCD does q=2 NTM control need? Q_eng falls under 2 above ~15 MW of continuous ECCD or below ~400 MW fusion. | Desk: converge the 1.5-D solver (N 100/200/400), add EPED, cross-check with TORAX through `heavy`, re-run the Rutherford model. Then: a sustained ECCD NTM-suppression shot in a high-li inductive H-mode on an existing tokamak, measuring ECCD MW per MA. |
| 2 | [`w4-hiefficiency-klystron-lhcd`](w4-hiefficiency-klystron-lhcd/) | W4 recirculating power | **~2.11** (1.90-2.28) | check | Total CW efficiency of a 0.5 MW, 8 GHz tube with a depressed collector that meets the 0.5 % back-streaming limit. The bar needs ≥ 0.61. The 1-D code gives 0.78, but no compliant collector was found and no CW tube has been shown above 0.62. | Desk: 2.5-D PIC of the 6-cavity circuit and a collector search with the back-streaming limit and secondaries on. Then retrofit an existing CW LH tube (WEST/EAST class) with the bunching circuit and a multi-stage collector on an existing test stand. |
| 3 | [`w7-sco2-flibe`](w7-sco2-flibe/) | W7 heat-to-electric | **2.10** (1.90-2.13) | check | Can a direct FLiBe-to-sCO2 PCHE run with a 732 K salt freeze point and a 715 K CO2 inlet without plugging channels, under maldistribution and pump trip? Can tritium and CO2 ingress be controlled without an intermediate loop? If a loop is forced, Q_eng is ~1.96. | A ~50-channel, 1 mm, 0.5 m PCHE section: FLiNaK (then FLiBe) on one side, 20 MPa sCO2 at ~715 K on the other. Instrument the cold-end walls, measure per-channel flow, and run maldistribution and pump trips with and without CO2 isolation. Add D2 permeation coupons. |
| 4 | [`w6-field-aligned-heatpipe`](w6-field-aligned-heatpipe/) | W6 first wall / neutrons | **1.97** (1.86-2.06) | check | The effective liquid drag of a Li-filled metal wick at ~1400 K in 5-6 T, with the field nearly along the wick. The design assumes 1.35x Darcy. Above ~2x (~1.7x with poloidal peaking of 1.2), the graded front plate dries out. | Unheated forced liquid-metal flow through a Mo-alloy screen wick and an open-groove wick in an existing 5-6 T solenoid, at 0, 0.05 and 0.1 rad to the field, matching the pore Hartmann number. Measure pressure drop against flow. Under 1.5x keeps it alive; over 2x kills the screen wick. A heated Li heat pipe run to dry-out in field comes after. |
| 5 | [`w1-thz-mirror-wall`](w1-thz-mirror-wall/) | W1 synchrotron | **1.86** (1.84-1.90) | check | The in-service THz reflectivity and opening inventory of the whole vessel, against what ARC's power balance already assumes. Only the gap between the two is worth anything. Even granting every point, it reaches 1.90. | Cavity ring-down at 0.3-1 THz in a metal vessel mock-up with 2-5 % open area, ports plugged and unplugged, plus THz-TDS/FTIR reflectance of W coupons before and after plasma exposure. Tens of kUSD. |

**Fairness note.** Ranks 2, 3 and 4 are subsystem swaps that the ARC-class bar holder could
adopt too. They make a better tokamak plant, not a better fusion concept. Rank 1 changes the operating
scenario.

## Stacking (rough, not refuted)

The subsystem levers act on separate ledger channels, so they combine. On `common/ledger.py` alone (not on
each mechanism's corrected ledger):
- LHCD chain 0.49 (klystron check central) plus sCO2 eta_th 0.463 gives **Q_eng ≈ 2.45**.
- LHCD chain 0.425 (refuter's chain) plus the same cycle gives ≈ 2.30.
- With the bare ledger, sCO2 alone gives 2.12, against 2.10 on its own corrected ledger. So subtract a few
  hundredths for the extra loads each refuter added.

This is the obvious r2 candidate: a combined ARC with each lever's refuted penalties, run by a fresh
refuter.

## Killed

Refuter-corrected Q_eng (the check's number for `w6-hot-beryllide-multiplier`). Each line gives the flaw that settles it.

| mechanism | Q_eng (range) | why it died |
|---|---|---|
| `w1-photon-topping` | 1.83 (1.82-1.84) | The wall gap sits across the field: a crossed-field diode far above the Hull cut-off, so the converter cannot conduct. |
| `w1-syncd-arc` | 1.86 (1.84-1.93) | A passive grating cannot beat a polished facet. Each unit of asymmetry costs mean reflectivity. |
| `w2-tuned-tail-icrf` | 1.80 (1.77-1.87) | ARC's 13.6 MW ICRF drives 1.1 MA of current; it is not removable bulk heating. |
| `w2-alpha-torque-shear` | 1.69 (1.56-1.86) | The energy-to-momentum ratio of a resonant wave is fixed (Fisch-Rax). The torque share carries the same energy share. |
| `w3-gamow-channel` | 1.80 (1.56-1.99) | The seed wave was priced as gain 20. Confinement degradation and ITG stiffness of the hot ions were not enforced. |
| `w3-polarized-opaque-edge` | 1.71 (1.52-1.94) | Source polarisation caps the gain at 1.088 (1.137 needed). The Li edge cannot cover a detached divertor. |
| `w4-alpha-channel-lhcd` | 1.84 (1.69-2.12) | The wave gain G=5 was invented. The one published ARC-like calculation needs a 0.8 cm alpha gradient; ARC's is 25-60 cm. |
| `w5-dir-ash-pump` | 1.84 (1.84-1.95) | Most of the gain was cutting ICRF, which in ARC V0 is current drive. |
| `w5-he-burial-pump` | 1.79 (1.76-1.96) | The same ICRF error. The burial stage must also ionise and accelerate every hydrogen atom it pumps. |
| `w7-hot-zone-topping` | 1.88 (1.85-1.89) | It double counts ARC's FLiBe coolant channel. The corrected gain is too small to matter. |
| `hx-beam-cd-amplifier` | 1.12 (0.78-1.52) | Beta double standard: ARC given the same beta room scores 2.23. The beam wall-plug efficiency is invented (projected systems, ITER to EU-DEMO, are 0.26-0.34). |
| `hx-dhe3-thin-shield` | 0.21 (0.20-0.39) | With fusion set to zero the plant scores 0.207. Almost none of the claimed number is fusion. |
| [`w6-hot-beryllide-multiplier`](w6-hot-beryllide-multiplier/) | 1.965 (1.93-2.02), after the deep check | It survived the refuter (2.05 in 1-D at 55 % coverage), but a 3-D torus with slots, ports, inboard and divertor gives the bed only 0.39 equivalent coverage. A plain cold Be20 multiplier in the same space scores 1.995, so the hot bed is no gain. |

## Lessons for round 2

1. **ARC's ICRF is current drive.** Three mechanisms (`w2-tuned-tail-icrf`, `w5-dir-ash-pump`,
   `w5-he-burial-pump`) gained by removing the 13.6 MW ICRF as if it were heating. Sorbom 2015 sec. 3.3-3.4 drives 1.1 MA with it. The ledger's bar should say so in its docstring.
2. **The bar's LHCD chain is itself unbuilt.** ARC V0 assumes a 0.36 wall-plug LHCD chain. Measured
   chains today are about 0.30, which gives ARC 1.68 (W4 klystron critique). The bar flatters the tokamak
   slightly.
3. **Every survivor above 2 rests on an engineering component** (a klystron, a heat exchanger) or a
   scenario question (inductive NTM control), not on a new physics effect. Both W6 blankets fell under 2
   once their geometry went from 1-D to 3-D. Coverage and condenser layout cost more than the mechanism
   gained, so blanket ideas should be scored in 3-D from the start. The W2, W3, W5
   and HX proposals all died at the refuter. The one physics-wall survivor, `w1-thz-mirror-wall`, gains
   0.02.

## Process notes

- **Restart.** Prompts were reworded per the restart brief. They ask only for files and a structured
  result, and the rejected-ideas list is a file (`rejected/`). One W4 proposer ran first as a test, then
  the full fan-out. No agent was flagged by the safeguards in the whole run.
- **Runs.** `swarm.js` is reusable (args `walls`, `round`, `given`, `stop_after`). The run used the
  workflows `wf_4d600078-151` (W1-W3, W5-W7, HX) and `wf_d5dfb83b-087` (W4 from the tested proposer
  result). Deep simulations and checks ran in `wf_c8f3cfb0-aef`. The heat-pipe check ran in `wf_8292ce66-b4e`
  and the beryllide check in `wf_fd5001f5-157`.
- **W6 deep runs.** Both W6 deep-simulation agents stopped on the weekly usage limit before they reported.
  Their transport runs had finished. The coordinating agent finished the heat-pipe numbers and the
  beryllide ledger and write-up from those saved results. Fresh agents that had built neither then
  checked both.
- **Compute.** One deep simulation (`w4-hiefficiency-klystron-lhcd`, `scan_kly.py`) ran 15 workers
  outside `heavy` and stalled the hive's queue. The prompt now routes such jobs through `heavy`
  (fusion 974c2a9).
