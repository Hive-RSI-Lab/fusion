# W6 field-aligned heat pipe: check of the deep run

Fresh check, not by the builder. Verdict: **speculative**. Corrected Q_eng **1.97 (1.86 to 2.06)**, ARC on the
same ledger 1.84. The solvers are sound and the saved numbers reproduce. The headline row (Q 2.02 with TBR_eq 1.214)
does not describe one buildable layout, and the wick margin of 1.5 rests on a drag factor nobody has measured.

## What was re-run

| check | result |
|---|---|
| `ledger_rerun.py` | output identical to `results/ledger_rerun.json`; every Q in deep.md matches it |
| `wick2d.py check` | passes: Brinkman channel second order (-1.2e-4 at Nx 160), manufactured solution order 2.00, uniform 1-D limit 3.260 against 3.266 |
| production wick cases at other grids | converged to about 1 %, table below (deep.md shows no refinement for these cases) |
| front heat smeared over 2 mm to 5 cm (1 cm is invented) | margin 1.496 to 1.505, no effect |
| sector table against the JSON files | TBR, group heats and coil heat match |
| OpenMC transport | not re-run; saved results read only |

| wick margin | n=25 | n=50 | n=100 | saved, n=200 |
|---|---|---|---|---|
| graded front plate | 1.508 | 1.506 | 1.500 | 1.495 |
| ungraded front plate | 0.643 | 0.643 | 0.640 | 0.638 |
| connected 1 m bank | 0.255 | 0.253 | 0.249 | 0.250 |

Vapour flow is not the limit: Mach about 0.05, dynamic pressure about 75 Pa against 8626 Pa of capillary head (hand
calculation). Vapour pressure drop and boiling in the wick are not in the margin.

## Problems, by weight

1. **The headline layout has no condensers where it sells hot heat.** `sector.py` fills the whole port gap with FLiBe
   behind 40 cm in `hp100_gapFLiBe`, with no adiabatic or condenser cell there. `ledger_rerun.py` still books all heat
   from pipes at 40 to 100 cm (2.47 MeV/n, 77.5 MW) at the hot-leg efficiency of 0.53. Booked cold, that layout gives
   Q 1.956, not 2.019. The layout with condensers over the full depth, `hp100_gapHe`, gives Q 2.016 and TBR_eq 1.182.
   So "about 2.0 with enough tritium" holds only by changing to that layout.
2. **Shield heat is sold.** README step 8 counts it as lost. The deep ledger sells it at 0.40. This shield takes
   0.80 MeV/n (1.14 in `hp100_gapHe`) against 0.27 in ARC, so the credit favours the idea. A titanium hydride shield is
   unlikely to run hot enough for a 0.40 cycle without losing hydrogen [from general knowledge, not sourced here].
   With shield heat lost in both plants, `hp100_gapHe` gives **1.965**.
3. **The pore-scale drag factor is the weak point.** The Darcy x1.35 comes from critique C6, a pore Hartmann number of
   1.3 and an insulating-wall channel formula [extrapolated]. The graded plate has this margin as the factor changes:

   | Darcy factor | 1.0 | 1.35 | 2 | 3 |
   |---|---|---|---|---|
   | margin | 1.95 | 1.50 | 1.05 | 0.72 |

   The bulk term in `wick2d.py` uses sigma B² K / mu, which is 27 at 6.13 T, because a metal wick closes the current
   loops. The same law applied to pore paths tilted 10, 20 or 30 degrees to B gives a drag factor of 1.8, 4.6 or 10
   [my estimate]. A wick without open grooves along B could therefore dry out even when graded. The 1.5 is much less
   sensitive to the bulk terms that deep.md varies: conductivity x3 gives 1.40, field misalignment 0.08 rad gives 1.35.
4. **No poloidal peaking in the wick load.** An uncollided ray trace (Miller source, 400k rays) puts the outboard
   midplane about 1.2 times above the bank average. The plate quoted at 1.5 has margin 1.32 at 1.15 times the load, 1.22
   at 1.25 and 1.03 at 1.5. Holding 1.5 needs a front wick share of 0.31 at 1.25 times, against 0.246 in deep.md. With
   0.08 rad misalignment as well it needs 0.345.
5. **The Q range is too narrow.** All three points hold vapour temperature, condenser approach and helium pressure
   drop fixed. Letting them move (1300 to 1500 K, 60 to 40 K, 0.05 to 0.03) widens it:

   | layout | nominal | low to high |
   |---|---|---|
   | `hp100_gapFLiBe` as published | 2.019 | 1.97 to 2.06 |
   | same, wider corners | 2.019 | 1.92 to 2.11 |
   | same, pipes behind 40 cm booked cold | 1.956 | 1.88 to 2.03 |
   | `hp100_gapHe`, wider corners | 2.016 | 1.91 to 2.11 |
   | **`hp100_gapHe`, shield heat lost** | **1.965** | **1.86 to 2.06** |

6. **The pipe share quoted at the 0.5 threshold includes the back plate.** The ledger itself books `hp_back` cold.
   Without it the share is 0.494 (`gapFLiBe`), 0.496 (graded) and 0.513 (`gapHe`), not 0.502.
7. **Validation against the published ARC-class TBR is not a clean pass.** The sector model is 2.6 sigma from the
   Bae value. The full-torus figure 1.0505 ± 0.0047 has no file in `results/`, and the repo's own benchmark is
   2.5 % lower, which deep.md leaves unresolved. A 2.5 % bias would not take `hp100_gapHe` (1.182) below 1.08.
8. **Two wick numbers have no file behind them.** The "lambda 0.20 run" column and "needed 0.308" in deep.md section 4
   are not in `wick2d.json`.
9. **Coil heat is 6 to 9 times ARC's** for the 1 m bank, and is charged only as cryogenic power. Magnet fluence and
   lifetime are not assessed. The tally error is 7 to 10 % (ARC about 17 %). Halving or doubling the coil heat moves
   the published Q to 2.06 or 1.95.
10. **Small points.** The sector has no leakage tally, so energy balance is not shown directly. The "E (no coil)"
    column includes the coil; the ledger uses the right value. The two `hp130` files predate the final script.

## What holds

No conservation law is broken. The gain comes from selling part of the blanket heat through a 1350 K helium cycle, and
it stays positive in every case above, though the lowest corner (1.86) is barely above ARC. The uniform front wick
does dry out (margin 0.64), and grading is the right fix if the drag law is close to the one assumed.

## Decisive uncertainty

The effective liquid drag of a lithium-filled metal wick at about 1400 K in 5 to 6 T, with the field nearly along the
wick. Above about 2 times plain Darcy drag the graded front plate has no margin. With midplane peaking of 1.2 to 1.25
the limit is near 1.7.

## Cheapest experiment

Force a liquid metal through a molybdenum-alloy screen wick and an open-groove wick in an existing 5 to 6 T solenoid, at
0, 0.05 and 0.1 rad to the field, and measure pressure drop against flow. Match the pore Hartmann number, pore size and
wall-to-liquid conductance ratio; no heating is needed. A factor under 1.5 keeps the idea alive, and one over 2 kills
the screen wick and leaves only grooves. The heated lithium heat pipe run to dry-out in field comes after that.
