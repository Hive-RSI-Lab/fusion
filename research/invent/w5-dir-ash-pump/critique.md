# Critique: w5-dir-ash-pump (W5 ash and fuel cycle, round r1, refuter)

**Verdict: killed.** Corrected Q_eng is 1.84 nominal (range 1.84 to 1.95), against an ARC V0 ledger bar of 1.836. As a multiplier on the bar that is ×1.00 nominal and ×1.06 at best. The proposer's 2.16 rests on two errors. It removes ICRF power that ARC V0 uses for current drive, and it assumes 6 % helium ash that the ARC V0 source never states. With every assumption at its optimistic end the result is still under 2.0. No physical law is broken. The gain is simply not material.

Reproduce from the repo root:

```
.envs/sys/bin/python research/invent/w5-dir-ash-pump/refute.py
```

The script imports model.py unchanged. I reproduced the proposer's numbers exactly: nominal 2.161, k-scan 1.846 to 2.180, and an ash-free ceiling of 2.440.

## Flaws, in order of effect on Q_eng (stepwise at the proposer's nominal, k = 3)

| Step | Q_eng | Change |
|---|---|---|
| Proposer nominal | 2.161 | |
| C1: ICRF kept as current drive | 1.945 | −0.216 |
| C3: no DIR credit on the baseline throughput | 1.932 | −0.013 |
| C4: MFP 300 eV per atom | 1.890 | −0.042 |
| C5: duct neutron streaming | 1.882 | −0.008 |
| C2: ARC V0 baseline ash 3 % instead of 6 % | 1.791 | −0.091 (k = 3 is then past the optimum) |
| Best k at 3 % ash (k ≈ 1.5) | 1.840 | |

### C1. ICRF in ARC V0 drives current, so alpha heating cannot replace it (fatal on its own)

The model sets P_IC = max(P_loss − P_α + P_br − P_LH, 0). The extra alpha heating therefore removes ICRF, from 13.6 MW down to 1.9 MW. That cut accounts for about 18 MWe of the 25 MWe recirculating saving.

The source rules this out. Sorbom et al. 2015, FED 100, 378 (arXiv:1409.3540), Sec. 3.4, says:

- "a required coupled power, P_IC, of 13.6 MW to drive 1.1 MA of ICRF current"
- "The external power, which is assumed to be used entirely for current drive" (0-D scan, Sec. 3.5)

[measured: design text]

The current is set by the equilibrium: 7.75 MA total, f_BS 0.63. At fixed β and a fixed pressure profile, the bootstrap current stays the same, so LH and ICRF together must still drive 2.87 MA. Both powers scale as n_e(5 + Zeff) (Fisch 1987 RMP 59 175) [measured scaling]. That factor falls only about 2 %.

The surplus alpha heating, 11 MW at k = 3, lowers the H98 the plant needs. That is real margin against ARC's H98 = 1.8, but it does not improve Q_eng. Holding β fixed while the heating rises needs a lower τ_E, which is consistent with IPB98's P^−0.69.

Even with zero ash, no exhaust cost and ICRF kept, the ceiling is Q_eng 2.156, not the proposer's 2.440.

### C2. The 6 % ash baseline belongs to the wrong design (decisive premise)

The 6 % He with O 3.1e-3 and W 1.5e-5 comes from the SPARC V2 / ARC V3A H-mode inputs (reactor/fit_cases.py; reactor/cases/ARC/input.yaml looks copied from the SPARC template). Sorbom 2015 gives no He fraction or dilution for the 525 MW point. A grep of the full text for helium, ash, dilution and Zeff finds nothing for the plasma.

ARC V0 is an I-mode design. Sec. 3.2 says density is raised "through fueling (due to L-mode particle transport)", so its ρ* should be low and its ash light. ITER's design point carries 3.2 % He at ρ* ≈ 5. An ITER operating-window summary lists c_He ≤ 0.06 as a limit, not a nominal value. The repo's own reactor/benchmarks.md takes Zeff ≈ 1.2 for ARC V0. With MIX0's O and W, that leaves room for less than 1 % He.

Whatever ash is already folded into the 525 MW is the most ash the pump can remove relative to the bar. Corrected Q_eng (C1 and C3-C5 applied) by baseline ash and pumping factor k:

| ARC V0 ash | k = 1 | k = 2 | k = 3 | k = 4 | k = 6 |
|---|---|---|---|---|---|
| 0 % | 1.836 | 1.781 | 1.729 | 1.679 | 1.588 |
| 2 % | 1.836 | 1.806 | 1.761 | 1.715 | 1.624 |
| 3 % (nominal) [invented] | 1.836 | 1.829 | 1.791 | 1.747 | 1.658 |
| 6 % (proposer) | 1.836 | 1.897 | 1.882 | 1.848 | 1.765 |

At 2 % ash or less, pumping harder always loses. At 6 % the best case is 1.897 at k = 2, which is ×1.033.

### C3. DIR credited on throughput the bar already includes

The ledger's fuel-cycle load, p_fuel_cycle = 15.2/2000 (reactor/plant.py; MINUCCI, SICCINIO), comes from EU-DEMO. EU-DEMO's fuel cycle is the KALPUREX architecture, which already includes direct internal recycling (DIR) (Day and Giegerich 2013 FED 88 616; later KIT reviews) [extrapolated].

The proposer's formula therefore gives a −1.6 MW load at k = 1, which is free credit at zero pumping. I apply DIR, and the MFP power, only to the extra (k − 1) throughput. Effect: −0.013.

### C4. MFP energy of 100 eV per atom is [invented]

Superpermeable foil pumps need suprathermal atoms or ions. A plasma driver spends roughly 50-300 eV per ion created (Lieberman and Lichtenberg 2005, Fig. 3.17) [measured]. Permeation per incident particle is well below 1. I take 300 eV nominal and 100-1000 eV as the range [invented]. Effect: −0.042 at k = 3.

### C5. Omitted channel: neutron streaming down wider pump ducts

At k = 3 the pump ducts have three times the conductance, and so roughly three times the open cross-section through the FLiBe tank. I add coil nuclear heat of 0.3 × (k − 1) times the ledger's f_coil_nuc term [invented]. Effect: −0.008.

The larger worry is coil lifetime under streaming fluence and TBR margin. Neither is priced in Q_eng.

### Other issues (not priced)

- At fixed β with ICRF kept, the extra alpha power must cross the separatrix: +11 MW on top of 137 MW at k = 3. ARC's divertor is already at its heat-flux limit. Holding detachment while the pumped throughput triples is undemonstrated.
- The GAMMA0 basis checks out. ITER's reference D-T exhaust is 120 Pa m³/s (ITER PID Table 4.13-3, as quoted in CAS vacuum lectures) [measured design value]. Carrying it unchanged to ARC is [extrapolated].
- The ρ_core ≈ 1 floor (Synakowski 1995 PRL 75 3689, TFTR) and ρ* ≈ 8 in DIII-D ELMy H-mode (Wade 1995 PRL 74 2702) are correctly attributed as far as I can check. Reiter, Wolf and Kever 1990 NF 30 2141 for ρ* = ρ_core/ε is correct.

## Corrected numbers

| Case | Q_eng (best k) | Assumptions |
|---|---|---|
| Nominal | 1.840 (k 1.5), ×1.002 | ash 3 %, ρ_core 1.0, f_DIR 0.8, MFP 300 eV, x_stream 0.3 |
| Low | 1.836 (k 1, do not pump) | ash 0 %, MFP 1000 eV, ρ_core 1.5, f_DIR 0.6 |
| High | 1.946 (k 3), ×1.06 | ash 6 %, MFP 100 eV, ρ_core 0.7, f_DIR 0.9, f_duct0 0.003; still under 2.0 |

## Decisive uncertainty

What helium fraction ARC V0's 525 MW point actually carries, which depends on ρ* in I-mode. Even if it is the full 6 %, keeping ICRF as current drive caps the gain at ×1.06.

## Cheapest experiment

Re-run the ARC V0 point in the repo's cfspopcon case with He set by ρ* = 2-3 (I-mode-like), and with the CD power held at fixed driven current. That costs nothing and settles the premise. The cheapest measurement is ρ* in I-mode on an existing device, using He gas-puff modulation with He²⁺ CXRS on AUG I-mode discharges. If ρ* ≤ 3 there, the mechanism has nothing to remove.

## Deeper simulation

None (killed).
