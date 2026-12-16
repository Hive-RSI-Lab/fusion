# Refute: r2-stack headline (sCO2 lifts PT R7.5 B11 q* 3.36 over the gate)

**Verdict: stands with corrections.** The model result for the direct sCO2 cycle reproduces exactly: 3.18/3.25 nominal and 2.04/3.08 adverse (IPB98 / 2026 fit). But the stated low end (2.86/2.91) mixes a pessimistic loop efficiency with the nominal seal load. Under consistent pessimistic inputs the low end is 2.77/2.82, and 2.63/2.68 at a 40 C compressor inlet. If tritium control forces the intermediate loop, the lever fails the IPB98 gate even with nominal losses (2.89). The pass rests on a direct salt-to-CO2 heater, and that heater is the unpriced tritium/CO2 risk in the source critique.

## How it was computed

I imported `stack.r75()` and `stack.arc()` unchanged and varied only the inputs `eta_th` and `f_add` (and `blanket`). The script is `$TMPDIR/ad454r_extra.py`, run with `heavy --quick .envs/sys/bin/python`, about 2 s total. Its core:

```python
import stack as S
WT_QIN = 424.5104269021264 / 653.4163539511086      # deep/results.json design Wt/Qin
ETA_845 = 0.4622137446969222                         # deep/results.json eta at TIT 845 K (loop)
loop_pess = (ETA_845 - 0.010*WT_QIN) * 0.980         # run_deep.py MECH['pess'] -> 0.4466
loop_nom  = (ETA_845 - 0.005*WT_QIN) * 0.985         # run_deep.py MECH['nom']  -> 0.4521
cit35 = 0.4646/0.4744; cit40 = 0.4503/0.4744         # deep/check.md 3d
SEAL_N, SEAL_P = 2.008110/653.4, 5.020276/653.4      # deep ledger nom / pess seal make-up
for name, ch in cases:
    s = dict(S.GATE, **ch); a = S.arc(s); r = S.r75(s)   # print Q_nom/Q_adv, mode, P_fus, t_flat
```

## Results (R7.5 Q_eng nominal/adverse; ARC nominal/adverse)

| case | eta_th | f_add (x P_th) | R7.5 IPB98 | R7.5 2026 fit | ARC |
|---|---|---|---|---|---|
| gate | 0.4000 | 0 | 2.800/1.794 | 2.861/2.705 | 2.00/0.89 |
| sCO2 direct, nominal (stack) | 0.4641 | 0.00307 | 3.178/2.044 | 3.246/3.084 | 2.29/1.03 |
| critique nominal (2 % mech/aux, seal inside) | 0.4583 | 0 | 3.208/2.056 | 3.278/3.099 | 2.29/1.02 |
| direct, CIT 35 C | 0.4545 | 0.00307 | 3.112/2.002 | 3.179/3.020 | 2.24/1.01 |
| direct, deep pess mech + pess seal | 0.4586 | 0.00768 | 3.040/1.967 | 3.103/2.970 | 2.21/1.01 |
| direct, nitrate-store dwell share | 0.4631 | 0.00307 | 3.171/2.040 | 3.239/3.077 | 2.28/1.03 |
| **loop, deep nominal mech** | 0.4521 | 0.01307 | **2.890**/1.881 | 2.948/2.844 | 2.12/0.98 |
| **loop, deep pess (consistent low end)** | 0.4466 | 0.01768 | **2.770**/1.812 | **2.824**/2.742 | 2.05/0.96 |
| loop pess + CIT 40 C | 0.4239 | 0.01768 | 2.629/1.720 | 2.680/2.602 | 1.95/0.91 |
| sCO2 + design blanket, CIT 35 C | 0.4545 | 0.00307 | 3.099/1.993 | 3.166/3.007 | 2.23/1.00 |
| sCO2 + design blanket, loop pess | 0.4466 | 0.01768 | 2.760/1.805 | 2.813/2.730 | 2.04/0.95 |
| eta 0.4500 + seal | 0.4500 | 0.00307 | 3.081/1.982 | 3.147/2.990 | |
| eta 0.4550 + seal | 0.4550 | 0.00307 | 3.115/2.004 | 3.182/3.024 | |

Every R7.5 design selected is the same machine as in the scan: pulsed, 7200 s flat-top, 7575 s cycle, P_fus 1553 MW (IPB98) and 1379 MW (2026 fit), 50 MW installed.

## Objections

1. **Harness: faithful, no change.** The gate row reproduces scan.md exactly (2.80/2.86 nominal, 1.79/2.71 adverse) on the same design. The patches go through `scan_asm()`, `held()` and the `adverse_asm` global, the same path the scan uses. At the gate, 0.8 x 0.5 = 0.40, which is the scan's adverse heating efficiency. The design does not move between levers, so the gain comes from the cycle and not from re-selection. Minor points: the harness's `max(d_margin, -per_kWe)` selection would mix pulsed and steady modes if they competed (they do not here), and the stack prints the mode only to stdout, not into stack.md.

2. **The stated low end is mislabelled. It changes 2.86/2.91 to 2.77/2.82 (2.63/2.68 at CIT 40 C).** The stack's LOOP = 0.4467 equals the deep run's *pessimistic* loop efficiency (0.4466 by the formula above: 1 % turbine backwork, gen 0.98). The stack pairs it with the *nominal* seal make-up (2.008 MW). The same pessimistic set uses a 5.02 MW seal, so f_add = 0.00768 + 0.01 loop pump. With consistent inputs the result falls below the nominal 3 on both scalings. check.md's own low end of ARC 1.90 is this pessimistic loop case, and the matching R7.5 number is 2.77/2.82, not 2.86/2.91.

3. **If tritium forces the intermediate loop, the lever fails IPB98 at nominal losses: 2.89/2.95.** The critique leaves tritium permeation into CO2 and CO2 ingress into FLiBe unpriced (0 to -0.14 on ARC). It names the intermediate loop as the fix. The coherent *nominal* loop case (eta 0.4521, nominal seal, 1 % loop pump) gives 2.89 on IPB98, below 3. So the headline pass depends on a direct FLiBe-to-CO2 heater that has not been shown tritium-acceptable. The break-even is narrow. With the seal load alone, the nominal-3 gate needs eta_th >= 0.438 (IPB98) or 0.429 (2026 fit), interpolated from the 0.45/0.455 rows. A loop adds 1 % of P_th of pumping, worth about 0.016 in eta_th.

4. **Compressor inlet temperature and mechanical losses cut the margin but do not kill the direct case.** CIT 35 C (check.md 3d, factor 0.979) gives 3.11/3.18. Deep-pessimistic mech plus seal gives 3.04/3.10. Both still pass. The critique's 0.4583 "nominal" already includes recirculation and seal, so applying it with f_add = 0 gives 3.21/3.28, slightly *above* the stack. There is no double count of the seal in the stack, and the stack is not optimistic on this point. eta_th in plant.py multiplies P_th plus 0.9 of the pump heat, and the FLiBe pump (1 % of P_th) is charged separately. The 0.4641 is net of compressor work and gross of FLiBe pumping, so there is no omission or double count against plant.py's definition. CO2 compressor cooling water is not separately priced. It sits inside f_site (4.35 % of P_th), which was sized for a steam plant whose heat rejection per MWe is larger, so this is not an objection.

5. **The pulsed transfer holds only with a hot store, which neither the stack nor the source prices.** Under plant.py's default `dwell_mode="storage"`, the turbine runs flat and only the dwell share (300/7575 = 4 %) passes through the store at eta_store 0.95. That fixes turbine and recuperator thermal cycling (about 4,200 cycles a year otherwise). It also covers the freeze problem: deep/results.json plasma_loss puts the salt crust at 753 s without isolation, and with a 300 s CO2 trip the margin falls from 34.5 K to about 16.6 K, and to about 5 K with check.md's 10-20 % maldistribution. Fixing both needs the store's hot side at blanket outlet temperature (about 900 K). A nitrate store tops out near 838 K. If the dwell share runs at a TIT of about 813 K (eta about 0.439), the effect is small (0.4631 effective, 3.17/3.24). So the store's temperature costs about 0.01 in Q. The store's size, about 650 MW x 300 s = 195 GJ (roughly 420 m^3 of FLiBe over a 100 K swing, a hand estimate), is a capital item outside Q_eng. In `grid` mode the turbine would cycle every pulse, and no sCO2 recuperator has been qualified for that. This is not a Q-number objection, but it should be stated in the stack.

6. **ARC is reported on gate conventions, not ARC's own, and that is fine for the comparison but not "fair to ARC".** arc() sets M_n to the assumed blanket's 1.2, not ARC's 1.344. It uses the gate's heating wall-plug 0.5 rather than ARC's own 38.6/88.6 = 0.436. Its adverse case (Astra: P_heat 105, eta_heat x 0.8, cryo x 2) lets the loads scale rather than holding them at design size as R7.5's adverse does. These conventions partly cancel (higher M_n helps, lower eta_heat hurts). ARC is context, not the headline, so the R7.5 claim is unaffected. Its adverse below 1 everywhere except direct sCO2 (1.03, 1.01 at CIT 35 C) should not be read as an ARC verdict.

7. **The design blanket and klystron rows check out.** Design blanket M 1.190 against the assumed 1.2 moves Q by about -0.01, and the klystron chain (0.4955 / 0.425) is at or below the gate's 0.5. Both agree with the sources.

## Corrected R7.5 numbers (IPB98 / 2026 fit)

- **sCO2 lever, direct heater:** nominal 3.18/3.25, adverse 2.04/3.08 (unchanged). Realistic band 3.04-3.21 nominal, which passes on both scalings.
- **sCO2 lever, low end (consistent pessimistic loop):** nominal 2.77/2.82, adverse 1.81/2.74, which fails the nominal-3 gate. With CIT 40 C: 2.63/2.68.
- **sCO2 lever, nominal intermediate loop:** 2.89/2.95, which fails IPB98.
- **Combined (sCO2 + design blanket, heating at gate 0.5):** high 3.16/3.23 (stack). With CIT 35 C 3.10/3.17, adverse 1.99/3.01. Low end (pessimistic loop) 2.76/2.81, adverse 1.81/2.73.

The headline "above the gate's nominal 3" should carry the condition: only with a direct FLiBe-to-CO2 heater, and only with a dwell bridged by a store at about 900 K.
