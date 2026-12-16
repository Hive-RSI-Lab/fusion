# W3: polarized D-T fuel behind an opaque (absorbing lithium) edge

**Label: fails.** The nominal result is Q_eng 1.77, with a range of 1.27 to 2.06. The bar is 2.0 and ARC itself scores 1.84.

**Kind:** multiplier on the ARC V0 bar.

## Why this is a second look, and how it differs from r1

r1 (`research/novel/r1/nuclear-tricks.md`, concept C, and its critique) priced spin-polarized D-T at a gain of ×1.04 to ×1.08. Two things limited it:

1. The best demonstrated deuteron polarization is about P_D 0.4.
2. Unpolarized recycled fuel dilutes the spins. The gain is 1 + ½ P_D P_T (1 − f_r)², and r1 assumed f_r ≈ 0.3 with deep pellets.

This version targets limit 2 with a lithium wall that absorbs most of the fuel that hits it. If the edge absorbs instead of recycling, pellets become the only core fuel and f_r goes toward 0.

The model gives two answers:

- **r1's f_r ≈ 0.3 was optimistic for an ordinary wall.** The steady-state two-chamber balance gives f_r = η R / (1 − R(1 − η)). In this formula, R is the wall recycling coefficient and η is the share of recycled neutrals that ionize inside the separatrix. With R 0.99 and η 0.05, f_r is 0.83, so polarized pellets in an ordinary-wall ARC give ×1.002.
- **An absorbing edge does fix the dilution.** At R 0.5, f_r drops to 0.048 and the gain recovers to ×1.080. But the edge then has to absorb, reprocess and re-inject 5.7 times more fuel. The extra processing and the lithium loop cost more than the 42 MW of fusion that the gain adds.

So the dilution limit can be escaped numerically (f_r 0.83 → 0.05). The idea still dies, now on limit 1 (polarization) combined with the throughput cost. Even with zero processing cost the nominal is 1.89.

## Mechanism and physics chain (nominal numbers from model.py)

1. **Spin physics.** D-T fusion goes through the J = 3/2⁺ state of ⁵He. If the deuteron and triton spins are aligned along B, σ → σ₀(1 + ½ P_D P_T) (Kulsrud et al., PRL 49 (1982) 1248; Sandorfi et al., arXiv:1703.06165). Both species must be polarized; one polarized species on an unpolarized partner gives no gain, because the product P_D P_T is zero.
2. **Polarization at the source.**
   - P_D0 0.4 is the best HD frozen-spin value (Sandorfi). P_T0 0.6 is assumed for the spin-½ triton by analogy with H in HD.
   - Losses: 10% in ablation and the edge, then 5% from in-plasma depolarization. The in-plasma loss is small per Cook, arXiv:2509.25506, which finds depolarization "surprisingly weak".
3. **Recycling dilution.** A lost core ion returns as a neutral with probability R per wall hit. That neutral ionizes inside the separatrix with probability η; otherwise it is ionized in the SOL and goes back to the wall.
   - Summing the series: f_r = η R / (1 − R(1 − η)).
   - Ordinary wall (R 0.99, η 0.05): f_r 0.832.
   - Lithium divertor (R 0.5): f_r 0.048.
4. **Core polarization and gain.**
   - Ordinary wall: P_D 0.057, P_T 0.086, giving a gain of 1.002 (526 MW).
   - Lithium edge: P_D 0.326, P_T 0.489, giving a gain of 1.080 (567 MW at fixed beta).
5. **Throughput.** In steady state, pellets must replace every ion the edge removes. The pellet rate is Γ_core(1 − f_r), so the absorbing edge raises it by (1 − 0.048)/(1 − 0.832) = 5.67×.
   - The tritium burn-up fraction (TBE) falls from 0.02 to 0.0035.
   - Tritium feed is 285 mg/s.
   - With a 900 s polarizer dwell, 257 g of tritium sits in the polarizer. That is five times r1's 5 to 50 g hold-up estimate, and it is a site-inventory problem in its own right.
6. **Costs in the ledger (nominal, lithium edge).**
   - Extra fuel processing: 10.1 MW. This is 50% of the fuel-cycle load, scaled by the 5.67× throughput.
   - Lithium loop pumps and extraction: 3.0 MW.
   - Polarizer refrigeration: tritium decay heat (0.324 W/g) plus 3 W static, at 2000 W/W from 1 K. That is 86 W cold, or 0.17 MW of electricity.
   - DNP microwaves plus the polarizer magnet: 0.4 MW.

### Physical laws

- Nothing here violates a law.
- Polarization is low-entropy order. DNP pays for it with microwave power and with refrigeration that rejects heat at 1 K, both counted above.
- Detailed balance is unaffected, because the spin states only change which partial waves contribute to the reaction.

## Inputs

| input | pess / nom / opt | source | tag |
|---|---|---|---|
| σ(pol) = σ₀(1 + ½ P_D P_T) | — | Kulsrud 1982 PRL 49 1248; Sandorfi arXiv:1703.06165 | measured (D-³He analogue; D-T theory) |
| P_D0 | 0.2 / 0.4 / 0.6 | Sandorfi (HD ≈ 0.4); in irradiated DT this is unmeasured | extrapolated / invented above 0.4 |
| P_T0 | 0.4 / 0.6 / 0.8 | H in HD analogue | extrapolated |
| ablation/edge depolarization | 0.3 / 0.1 / 0 | — | invented |
| in-plasma depolarization | 0.07 / 0.05 / 0.02 | Cook arXiv:2509.25506 ("surprisingly weak") | extrapolated |
| η, recycled neutrals ionized inside the separatrix | 0.10 / 0.05 / 0.02 | order of reactor edge-modelling values (not checked here) | invented |
| ordinary wall R | 0.995 / 0.99 / 0.98 | — | invented |
| lithium edge R | 0.8 / 0.5 / 0.2 | low-recycling lithium-wall experiments (LTX-β class, not checked) | extrapolated |
| TBE, ordinary wall | 0.01 / 0.02 / 0.05 | ITER-class 0.3–1% to proposed 2–5% | extrapolated |
| polarizer dwell | 1800 / 900 / 600 s | — | invented |
| refrigerator W per W at 1 K | 3000 / 2000 / 1000 | Carnot plus typical efficiency | extrapolated |
| DNP microwave power | 200 / 100 / 50 kW at 0.3 wall-plug | — | invented |
| share of fuel-cycle load scaling with throughput | 1.0 / 0.5 / 0.3 | — | invented |
| lithium loop power | 5 / 3 / 1.5 MW | — | invented |
| tritium decay heat | 0.324 W/g | standard value | measured |
| ARC bar | 525 MW, 38.6 MW heating | common/ledger.py arc_reference | extrapolated (design) |

## Ledger result

| point | edge | f_r | gain | P_fus | Q_eng | dominant load |
|---|---|---|---|---|---|---|
| pessimistic | lithium | 0.286 | 1.009 | 530 | **1.27** | heating/CD 88.9, extra processing 56.1 MW |
| nominal | lithium | 0.048 | 1.080 | 567 | **1.77** | heating/CD 88.9, extra processing 10.1 MW |
| optimistic | lithium | 0.005 | 1.228 | 645 | **2.06** | heating/CD 88.9 MW |
| pessimistic | ordinary | 0.952 | 1.000 | 525 | 1.82 | heating/CD 88.9 |
| nominal | ordinary | 0.832 | 1.002 | 526 | 1.83 | heating/CD 88.9 |
| optimistic | ordinary | 0.495 | 1.059 | 556 | 1.90 | heating/CD 88.9 |

- To reach 2.0 with zero added cost, ARC needs a gain of 1.137, which means a core P_D P_T of at least 0.274.
- In the pessimistic case the polarizer would hold 2.5 kg of tritium. That alone rules it out.

## Sensitivity (nominal, lithium edge, one change at a time)

| change | f_r | gain | Q_eng |
|---|---|---|---|
| P_D0 0.6 | 0.048 | 1.119 | 1.81 |
| P_T0 0.8 | 0.048 | 1.106 | 1.79 |
| P_D0 0.6 and P_T0 0.8 | 0.048 | 1.159 | 1.85 |
| P_D0 0.8 and P_T0 0.9 | 0.048 | 1.239 | 1.92 |
| no ablation or plasma depolarization | 0.048 | 1.109 | 1.80 |
| R_li 0.2 | 0.012 | 1.086 | 1.77 |
| R_li 0.8 | 0.167 | 1.061 | 1.76 |
| processing share 0 (free throughput) | 0.048 | 1.080 | 1.89 |
| processing share 1 | 0.048 | 1.080 | 1.66 |
| η 0.02 | 0.020 | 1.084 | 1.84 |

- No single assumption lifts the nominal above the bar.
- Only the optimistic combination clears it: P_D0 0.6, P_T0 0.8, R_li 0.2 and a cheap throughput together give 2.06.

## Decisive uncertainty

**Can solid DT hold P_D ≳ 0.6 and P_T ≳ 0.8 through radiolysis?** The second uncertainty is what processing several times ARC's fuel throughput costs in electric power.

- The Souers T₁ problem: tritium β-decay creates paramagnetic centres that relax the spins. No polarized DT has been measured.
- Ablation depolarization in a reactor edge is unmeasured.

## Cheapest experiment

Do DNP on a small solid DT (or HT) sample at 1 K and 5 T in a tritium-licensed lab, with NMR readout of P_T and P_D over hours. Measure the polarization ceiling and T₁ against time since solidification.

- Candidates: a tritium-handling cryogenic target lab, such as the polarized HD/D-T groups that worked with Jefferson Lab targets, or a national tritium facility.
- Rough cost: US$1–3M over 1 to 2 years [invented estimate].
- Kill criterion: if P_D·P_T at the source stays below about 0.5, the lithium-edge version stays below 2.0 even with free processing. Free-processing Q_eng is 1.89 at a source product of 0.24, 1.95 at 0.40 and 1.98 at 0.48 (printed by model.py as the kill line).

## Files

- `model.py` runs in under 1 s and prints every number above.
