# Fresh check of the deep simulation: high-efficiency klystron for LHCD (W4)

Checker verdict: **speculative**. The sim is **sound within its stated scope**, but the headline efficiency leans on unvalidated parts.
Q_eng after this check is **about 2.11**, range 1.90-2.28. The deep pass claimed 2.208.

All re-runs used `.envs/sys/bin/python` from the repo root. Scratch work stayed outside the repo. I re-ran `deep/ledger_deep.py`, which rewrote `deep/ledger_deep.json` byte-identically, and I restored the original copy anyway. No other repo file was edited apart from this one.

## What was re-run

| Run | Result | Agrees with deep.md? |
|---|---|---|
| `deep/validate_kly.py` | V1 1.1646 at X 1.871; V2 +0.2% / -0.3%; V3 energy balance -0.000% / +0.158%; PASS, 3.5 s | yes |
| `deep/validate_collector.py` | C1-C6 PASS as stated, 7.5 s | yes |
| `deep/ledger_deep.py` | Q_eng 2.208, identical output | yes |
| Collector spot check, K0.5 n6 S4, 6 rays per disk | sat: eta_k 0.8598, back-streaming 8.85%; 1 dB back-off: eta_k 0.7770, back-streaming 4.17%, lost 0.78% | yes |
| Same, 12 rays per disk | sat: 0.8601, 8.33%; 1 dB back-off: 0.7765, 5.21%, lost 0.52% | eta_k converged; back-streaming not |

## Soundness checks

**Conservation.**
- The 1-D disk code closes its energy balance to below 0.2% (V3).
- Collector recovery is summed as I x landed potential x V0.
- Back-streaming rays and rays that never land earn **zero** recovery, so the accounting is conservative.
- The spent-beam ray energies are rescaled to conserve the mean disk energy.

**Validation.**
- V2 compares the disk-kernel plasma reduction against the closed-form Branch-Mihran result. That is a real test, not a tautology, but it covers the small-signal regime only.
- V3 is run on a low-efficiency default design, not on the K0.5 n6 high-efficiency circuit.

**Resolution.**
- eta_k is insensitive to the ray count (well under 0.1 point) and, as deep.md reports, to the collector grid (under 0.5 point).
- Back-streaming is **not** converged:
  - 4.2% to 7.0% on the finer grid (deep.md);
  - 4.2% to 5.2% with doubled rays (this check).

**Quantity read.** eta_k = P_out / (P_beam - P_rec) is the right quantity for the ledger. It feeds `refute.q_with_aux` as eta = eta_ps x eta_k x eta_tr / (1 + f_aux).

## Problems found

### 1. No collector design meets the back-streaming limit

**Problem.** None of the 15 designs meets the 0.5% back-streaming limit: they reach 2.1-10.4% at the run point, and up to 24% at saturation.

**What the code does.** When no geometry passes, `collector_run.py` keeps the least back-streaming try. So 0.777 is quoted for a collector that would not be acceptable in a CW tube.

**Resolution of the limit.** The 0.5% limit sits at about 2 rays of resolution. Back-streaming also grows with grid refinement.

**Cost of a cure.** A compliant collector will cost recovery, typically a lower first-stage depression or an extra stage. The size of that cost is not computed. [extrapolated]

### 2. Physics left out of the collector

**What is left out.**
- secondary electron emission
- the beam's own magnetic field
- the RF component of the spent beam (DC spent beam assumed)

Secondaries in MSDCs typically cost several points of recovery [extrapolated, unverified].

### 3. The 1-D disk code has not been checked against PIC

**Problem.** The 1-D disk model keeps only the nearest image in its space-charge series. It also omits the beam's DC potential depression, which I estimate at about 1.6% of V0. That is comparable to the 2% minimum-kinetic-energy margin the design keeps.

**Reflection risk.** The output gap runs at 1.17 V0, and the slowest disks reach 0.019 V0. In 2-D, a reflection is a real risk.

**Missing check.** deep.md's own caveat says 1-D vs PIC is typically 2-5 points, but no PIC run was made.

### 4. The optimiser is unconverged and the best design is cherry-picked

**Problem.** Powell stopped at 1000 evaluations without converging. The headline is the maximum over 15 pairs, which adds a mild upward selection bias.

**Spread across pairs.** All 15 lie at 0.688-0.777.

### 5. CW engineering is not modelled

**What is missing.**
- A 165 MW/cm^2 beam in a 1.24 mm radius at 8 GHz.
- Body interception at CW.
- Kilpatrick margin at CW.

None of these is modelled. Measured CW LH tubes reach about 0.40 [measured, per critique]. The best CW tubes at about 400 MHz reach 0.60-0.62 [measured, per critique].

### 6. Ledger nit

**Problem.** `refute.q_with_aux` describes f_aux as a fraction of the HV beam power but applies it to the net DC input.

**Size.** 2% of P_beam is about 2.6% of the net input. The effect on Q_eng is about -0.005, which is negligible. No channel is dropped.

## Q_eng grid (aux 0.026, PS 0.95, this check)

| eta_k | line 0.70 | line 0.76 | line 0.83 |
|---|---|---|---|
| 0.55 | 1.827 | 1.901 | 1.979 |
| 0.60 | 1.905 | 1.978 | 2.056 |
| 0.61 | | 1.993 | |
| 0.65 | | 2.049 | |
| 0.70 | 2.042 | 2.113 | 2.189 |
| 0.75 | | 2.173 | |
| 0.777 | 2.133 | 2.203 | 2.277 |

## Final numbers

**Q_eng_final.** About 2.11. This takes eta_k of about 0.70 after these penalties [extrapolated]:
- about 2-5 points for 1-D to PIC;
- a few points for secondaries;
- a few points for a back-streaming-compliant collector.

It uses line efficiency 0.76.

**Range.**
- Low end, 1.90: eta_k 0.55-0.60 with a lossier line.
- High end, 2.28: eta_k 0.777 holds and line 0.83.

**Verdict.** The bar (eta_k of about 0.61 at line 0.76) is crossed at the central value. But no CW tube has been shown above 0.62, and the collector as simulated is non-compliant, so the verdict is **speculative**.

## Decisive uncertainty

The total CW efficiency of a 0.5 MW, 8 GHz tube, including a collector that meets the back-streaming limit and secondaries. The question is whether it is above about 0.61.

## Cheapest next experiment

**Desk work first.**
1. Run a 2.5-D PIC check of the K0.5 n6 circuit.
2. Search the collector with the 0.5% back-streaming limit enforced, secondaries on, and enough rays to resolve 0.5%.

**Then hardware.** Retrofit an existing CW LH tube with the high-efficiency bunching circuit and an MSDC, and measure it on an existing test stand. The proposer estimates USD 2-4 M [unverified].
