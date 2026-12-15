# Independent review: focus-jets-ct (round 2)

I am the verifier, not the builder. In this review, [M] means a measured or published number, [X] an extrapolation from a published model, and [N] a number from my own calculation. Everything below can be rerun from this folder:

- `bash run.sh` reruns the track.
- `review/fjct_recheck.py` is my own code. It does not import the track's `src/`.
- `review/fjct_fluxloss_scan.py` imports the track's `compress()` unchanged and runs it outside the track's grid.

## 0. Bottom line

| Concept | Track verdict | Holds? | Comment |
|---|---|---|---|
| DPF power source | killed | **yes** | My own ledger gives Q_eng 0.3548, against 0.3536 with zero fusion [N]. That is the same as the track to 4 digits. The margin is about 3 orders of magnitude. |
| PJMIF | survives (weak) | **yes, as worded** | 3.95 / 2.11 reproduced [N]. It rests entirely on a 1-D, classical-transport gain [X]. The paper does not agree with itself on that gain (23.5 vs 22.0, see section 3). Using 22.0 gives 3.75 / 1.99, so the verdict does not change. |
| CT / MTF | killed at measured transport | **yes, with a qualifier the README lacks** | The PCS corner is more optimistic than stated, because flux loss costs nothing in the model. Separately, the LM26 χ=4 kill only holds up to the 1 GJ grid edge (see issue 2). |
| RCL (new) | killed | **yes** | Recovery adds at most about 0.15–0.17. An alpha-energy double count makes it look slightly better, not worse. |
| Garage D-D testbed | promoted as a testbed | **yes, with caveats** | Eq. 16 matches the paper. The shot counts give about 50 % chance of success, not 95 %, if the true mean is exactly the stated value. |

## 1. Reproduction

I ran `bash run.sh` from scratch. It finished with exit 0.

- **All 8 results files are byte-identical** to the committed ones: `ct_compress.json`, `ct_scan.csv`, `dpf_fit.json`, `dpf_table.csv`, `garage.json`, `lee_model.json`, `new_concept.json` and `pjmif.json`.
- **Every README number I checked matches the printed output:**
  - DPF: k_low 2.32, k_high 0.187, E_break 60.8 kJ, BIC −23.9 / −1.26, Q_eng 0.35478 / 0.35363, and 0.6827 / 0.6815 at r = 0.8.
  - PJMIF: 3.947 / 2.111 / 5.122. The Bohm and end-loss rows also match.
  - CT: PCS corner Q_sci 6.27 at C 66.6. LM26 0.37, or 1.07 with ohmic heating. With β_flux = 0, Q_sci ≤ 0.11. The benchmark gives 1.34 at χ=4, 2.36 at χ=2 and 1.03 for PCS, and 443 eV at CR 3.
  - RCL: 0.879 and 1.98.
  - Garage: 46 / 152 / 12 shots, P 0.778, CV 0.68.
- **Wall time was about 13 min**, against the README's "about 3 minutes". CPU time was 46 s user. The rest was waiting in the shared `heavy` queue, so this is not a defect.

## 2. Independent recompute (most decisive numbers)

The CT verdict is the one the track argues most carefully. Its decisive number is the PCS-corner ceiling: Q_sci 6.27, which gives Q_eng 1.35–1.84. I rewrote these from the README equations:

- the 0-D compression integrator, in u = ln C;
- Bosch-Hale D-T reactivity;
- the round-1 ledger.

My code gets **Q_sci 6.267 at C 66.5, T 41.5 keV, B 310 T** [N], against the track's 6.273 / 66.6 / 41.7 / 310. The DPF and PJMIF ledger numbers also match to all printed digits (table in section 0).

From `review/fjct_recheck.py`, at the PCS corner: E_L 1 GJ, a0 1 m, n0 3e20, T0 300 eV, β0 0.4, v0 300 m/s.

| Variant | C_stag | Q_sci | Q_eng (η 0.7) |
|---|---|---|---|
| Track: χ = 0.52 constant, β_flux 0.53 | 66.5 | 6.27 | 1.84 |
| β_flux 0 (no flux loss) | 14.1 | 0.035 | 0.26 |
| β_flux 0.3 / 0.4 / 0.7 / 0.9, χ constant | 30 / 42 / 112 / 158 | 0.76 / 2.23 / 15.7 / 27.4 | 0.46 / 0.84 / 3.80 / 5.71 |
| χ ∝ 1/B relative to the flux-conserving field (flux loss costs confinement) | 106 | 0.007 | 0.25 |
| χ ∝ 1/B² (gyro-Bohm-like) | 111 | 0.0001 | 0.25 |
| χ = 5 (LM26's PCS value **during** compression) | 112 | ~0 | 0.25 |
| χ = 0.8 constant | 90 | 0.71 | 0.44 |
| Constant χ needed for Q_eng = 1 at η 0.7 | — | — | χ ≤ 0.70 |

Formation energy at the corner is W_th0 + W_B0 = **0.58 % of E_L** [N]. Leaving it out of the ledger is negligible.

## 3. Citations opened

I downloaded and text-searched these sources:

- **Langendorf & Hsu 2017 (arXiv), the PJMIF gain: PASS, with one inconsistency.** The text confirms:
  - "at the energy of 31.3 MJ, the gain of 23.5";
  - Bohm-like transport "drops the gain to near unity" (Table II gives 0.84);
  - end losses give "gain to 2.4";
  - "450 Mbar";
  - gain defined over liner plus target input;
  - gun "efficiencies of > 50%".

  The inconsistency is inside the paper. Table I case 2 has E0 = 27.6 MJ, and Table II case 2a has 27.7 MJ with gain 22.0. The README uses the text's 23.5 at 31.3 MJ. Using 22.0 changes Q_eng to 3.75 / 1.99 [N], so the verdict holds. The paper's case 2 needs a liner at about 55 km/s. The track's own PLX-derived η at that speed is about 0.25–0.34, which gives Q_eng 2.19–2.86 at G 23.5 [N]. That is still above 1.
- **PLX 2024 (arXiv 2401.11066): PASS.** "4.5-6 kJ" per gun, 36 guns, "30 and 70 km/s", ram pressure "about 123 bar".
- **LM26 (arXiv 2606.23974): PASS, with context worth stressing.**
  - Confirmed: χ̂ ≃ 4 is enough to prevent ion heating and χ̂ ≃ 2 gives a rise; τE,i 5.3 ms and τC 3.6 ms for LMC-11; Bpol ×10.8 at CR 3.05; liner 255 m/s.
  - The PCS χ̂ ≈ 0.52 (τE,i ≈ 1.6 ms) is "in a time interval following plasma formation". LM26 says it does not occur in the later compression shots, and puts χ during PCS compression at about 5. README line 74 does tag it as post-formation, so it is disclosed. Even so, it is the only basis for the corner.
  - The Te fits are (210 eV)CR^1.53 for LMC-11 and (238 eV)CR^0.971 for LMC-9. README line 82 gets this right. The section 1 phrase "210 and CR^0.97" mixes the two shots. This is trivial.
- **Lerner 2025 slides (FF-2B): PASS.** 60 kJ, 1.6 MA, 0.26 J, n 3e19 cm⁻³, Ti 70 keV, 60 ns, "13% of capacitor energy to plasmoid", and the p-B11 goal parameters. 0.26 J at 7.3 MeV per neutron is 2.2e11, which matches.
- **PCS-16 (General Fusion pdf): PASS.** Flux retained "77% up to CR = 1.7, and ≈30% up to CR = 8.65", which gives β_flux ≈ 0.53.
- **Saw & Lee, Energies 3 (2010) 711: PASS.** Yn = 3.2e11 Ipinch^4.5 and 1.8e10 Ipeak^3.8.
- **Tarifeño-Saldivia et al. (arXiv 1110.2500): PASS.**
  - Eq. 16 matches `src/garage.py`.
  - Detector constants match: jc 14.2 ± 0.1, f4π 20.45, f0 1.065.
  - Their error bounds are <10 % above 1e5 counts, about 20 % at 1e4, and <40 % for 2e3–1e4. The code gives 5.6 / 17.6 / 39.3 %, inside those bounds.

I did not open these: the FF-1 2.5e11 row (Di Vita / Lerner), the UNU-ICTP document and the FN-II (Soto) source. None of them can move the DPF verdict, which has a margin of about 1000×. The UNU "30 % err" is labelled as assumed in the data file.

## 4. Physics and units audit

I found no wrong formula, no factor-of-2 or 4π error, and no eV/keV mix-up in any of these:

- the ledger;
- `P_fus = n²⟨σv⟩E/4`;
- `W_th = 3nTV`, `p = 2nT`;
- the liner work per d(ln C), `(2/3)pW_th + (2q−p)W_B`;
- `dt = R du/(Cv)`;
- `τE = a²/(5.76χ)`, with k = 2.4/a;
- Bohm `χ = T/16B`;
- the BIC formula and the D-T ×250 conversion;
- garage eq. 16, dose and tritium.

The findings, most important first:

1. **Flux loss costs nothing in the CT model, and that alone creates the PCS corner.**
   - In `compress()`, β_flux only lowers the field back-pressure. With constant χ, more flux loss always helps: Q_sci goes from 0.035 at β_flux 0 to 6.27 at 0.53 to 27 at 0.9, at the same corner (section 2).
   - Physically, losing flux should worsen confinement. LM26 itself argues for B-improving transport. If χ rises as B falls below the flux-conserving value (χ ∝ 1/B or 1/B²), the corner collapses to Q_sci ≤ 0.007.
   - The corner is also a cliff in χ. Q_eng = 1 at η 0.7 needs χ ≤ 0.70, and χ = 0.8 already gives Q_sci 0.71. README section 5 says "χ ... at or below about 0.5–1 m²/s", which overstates the tolerance.
   - The model also stacks the measured PCS-16 flux loss on top of Q_B = 2.1. Q_B was fitted to LMC-11 Bpol, which already includes that shot's flux loss, so the loss may be counted twice.
   - The PCS-16 retention was measured only up to CR 8.65 and is extrapolated here to C 66.6.
   - All of this makes the quoted 1.35–1.84 "what would change" ceiling optimistic. It **strengthens** the CT kill, but the ceiling should not be read as a real upper reach.
2. **The LM26 χ=4 kill only holds up to the 1 GJ grid edge.** `review/fjct_fluxloss_scan.py` runs the track's own `compress()`, unchanged, at LM26 χ = 4 and the measured β_flux 0.53.
   - With f_ohm = 0 the maximum Q_eng at η 0.7 rises with liner energy: 0.35 at 1 GJ, 0.47 at 3 GJ, 0.79 at 10 GJ.
   - With f_ohm = 1 (all dissipated field energy goes to plasma heat, a channel the README includes) the maximum Q_sci is 1.07 at 1 GJ, 3.06 at 3 GJ (a0 2 m) and 6.89 at 10 GJ (a0 3 m). The matching Q_eng is 1.06 at 3 GJ for η 0.7, and 1.45 / 1.98 at 10 GJ for η 0.5 / 0.7.
   - At the measured driver class η 0.3, the 10 GJ point still gives 0.90. So the verdict holds at measured transport **and** measured driver efficiency, but not at η ≥ 0.5 with multi-GJ liners.
   - The README notes the grid edge but does not list "liner energy above 1 GJ with full ohmic heating" as a way to reopen the concept. Section 1 and section 5 should both say "killed for liners ≤ 1 GJ, or at measured driver η".
   - Extending β_flux to 0.9 at χ = 4 and 1 GJ gives at most 0.70, so the kill is robust to the flux-loss cap.
3. **RCL counts the alpha energy twice (it favours RCL).** `Wth_stag` already contains the 20 % alpha heating. That energy is counted once in E_fus heat and again in the recovered fraction r. Removing it bounds Q_eng at the maximum point between 1.84 and 1.98, and at ε 0.7 / η 0.3 between 0.83 and 0.88 [N]. The kill is unchanged.
4. **Garage shot counts give about 50 % chance of success, not 95 %, if the true mean is exactly the target.** The one-sided 95 % shot number is computed so the CI clears the milestone when the true mean equals the stated value. That gives only about 50 % chance in practice. P(reach) = 0.78 is computed separately and is fine. The promotion is a testbed claim, so it stands.
5. **Nits.**
   - `src/dpf_fit.py` line 153 reuses `n = 3e25` for the FF-2B check, so `results/dpf_fit.json` records `n_points_fit` as 3e25 instead of 10. The BIC uses the correct n, so this is cosmetic.
   - Bremsstrahlung uses n_i², with Zeff 1.5, instead of n_e n_i Zeff. The effect is small.
   - The benchmark pass threshold for χ = 4 was moved from 1.3 to 1.5 after a 1.34 result. This is disclosed in code and output (`pass_strict_1p3`).
   - Two concerns I raised early turned out wrong. A 10 km/s liner does not apply, because the PCS corner uses v0 = 300 m/s. Formation energy is 0.6 % of E_L, so it is negligible.

## 5. Verdicts

- **DPF killed: holds.**
- **PJMIF survives (weak): holds as worded.** The gain is a 1-D classical-transport [X] number, and the paper gives both 23.5 and 22.0 for it.
- **CT killed: holds** at measured χ and measured driver η. Two changes are needed:
  - the PCS ceiling should be called optimistic, because flux loss costs nothing in the model;
  - the "above 1 GJ, η ≥ 0.5, full ohmic" route should be listed in section 5.
- **RCL killed: holds.**
- **Garage testbed promotion: holds,** with the shot-count power caveat.

None of the issues reverses a verdict.
