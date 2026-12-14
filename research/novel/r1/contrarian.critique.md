# Critique of r1/contrarian.md (physics critic, contrarian lens)

## Summary

| Concept | Verdict | What decides it |
|---|---|---|
| C1 PBAT | **killed** as stated | At $R_0=1.38$ m and $B_0=8$ T the TF inner leg, its shield and any central solenoid do not fit inside the 0.92 m bore. After corrections the plasma side reaches only $Q_{eng}\approx0.8$–1.3. |
| C2 fusion homopolar | **killed** as a new concept | The channeling gain is an energy-accounting error: alpha power is counted twice. The energy recovery is worth under 0.1 MW. The parent centrifugal-mirror reactor is untouched and stays alive as known prior art. |
| C3 Li-wall compact pulsed tokamak | **killed** as stated | The Greenwald break buys nothing, because every case is beta-limited at $f_{GW}\approx0.36$. Radial build and inductive flux push $R_0$ to about 2.9–3.3 m, which is ARC size. |

Number tags:
- **[M]** measured, from an opened source.
- **[E]** extrapolated, from a design study in an opened source.
- **[N]** new, my own estimate.

Scripts are numpy only, in `$TMPDIR/a8917-nov-contrarian-critic/`: `crit.py` → `crit.out`, `crit2.py` → `crit2.out`, `crit3.py` → `crit3.out`. I reused the proposer's own 0-D model (`pb2.py`) and reproduced case F exactly ($P_f=97$ MW, $Q_p=3.14$, $Q_{eng}=1.03$) before changing anything. Every correction below is applied to that same model, so the differences come from the physics I changed and not from a different code.

---

## 0. Errors that affect all three concepts

1. **The duty-cycle breakeven table is wrong.**
   - The proposer's table ($Q_p=2.4$ at $\eta=0.64$) is the duty = 1 result.
   - With the 0.85 duty that the pulsed concepts actually use, $Q_{eng}=1$ needs $Q_{tot}=3.03$ at $\eta=0.64$, 4.23 at $\eta=0.49$, and 8.8 at $\eta=0.26$ [N].
2. **The thermal fusion power ignores the fuel mix.**
   - `pb2.py` computes $P_f=1.3\,(n/2)^2\langle\sigma v\rangle E_{fus}V$. That is a 50/50 mix with no dilution and no radiation.
   - For the 15/85 D/T core of C1, $n_Dn_T$ is $0.15\times0.85/0.25=0.51$ of that value [N].
3. **The Greenwald break never binds.**
   - In every 8 T case, the density is set by $\beta_N\le3$ and not by $f_{GW}$.
   - At case F, $n_{GW}=I_p/\pi a^2=6.8\times10^{20}$ while $n=2.42\times10^{20}$, so the operating $f_{GW}=0.36$ [N].
   - Case E with $f_{GW}=0.85$ therefore gives exactly the same answer as with $f_{GW}=1.3$.
   - All of the size reduction attributed to A4/A5 comes from H and pulsing.
4. **There is no radial build and no flux check.** The 0-D scan puts an 8 T plasma at $R_0=1.38$ m with nothing between the plasma and the magnet. Sections 1.3 and 3.2 add both.

---

## 1. C1 PBAT, a Pulsed Beam-Augmented Tritium-lean amplifier tokamak

### 1.1 Power balance, redone [N]

**Beam-target gain.** I recomputed $Q_{bt}$ independently: a Stix slowing-down integral with $E_c=14.8A_bT_e[\sum n_jZ_j^2/(n_eA_j)]^{2/3}$ and Bosch–Hale $\sigma_{DT}$ on a cold target, at 15/85.
- It matches the proposer's table: 1.84 at $T_e=10$, 2.05 at 12, and 2.57 at 20 keV, all at $E_b=200$ keV.
- So the beam-target table itself is correct [N].

**Beam penetration.**
- Assume $\sigma_s=1.5$–$2\times10^{-20}$ m² (an assumed range, not opened) and $\bar n=2.4\times10^{20}$.
- A tangential beam aimed at the axis has only 0–1.2% left when it reaches the axis. A perpendicular beam has 7–19% left.
- The deposition-weighted $T_e$ is 10–13 keV, not the 20 keV the proposer quotes.
- The deposition-weighted $Q_{bt}$ is therefore **1.5–2.0**, not 2.6.

**Corrections applied to case F** ($R_0=1.38$, $a=0.46$, 8 T, H 2, $\beta_N$ 3), cumulatively. All entries are [N].

| Step | $n_{20}$ | $P_{f,th}$ | $P_{bt}$ | $P_{aux}$ | $Q_{th}$ | $Q_{tot}$ | $Q_{eng}$ (η .64) | $Q_{eng}$ (η .49) |
|---|---|---|---|---|---|---|---|---|
| Proposer model reproduced | 2.42 | 97 | 0 | 31 | 3.14 | 3.14 | 1.03 | – |
| 15/85 fuel in thermal power, $M_i=2.85$ | 2.42 | 50 | 0 | 37 | 1.36 | 1.36 | 0.59 | – |
| + bremsstrahlung ($Z_{eff}$ 1.5) | 2.42 | 50 | 0 | 39 | 1.28 | 1.28 | 0.57 | – |
| + fast-ion pressure inside $\beta_N$ | 2.13 | 39 | 0 | 30 | 1.27 | 1.27 | 0.57 | – |
| + beam-target, flat $T_e$ 12 keV | 2.13 | 39 | 63 | 30 | 1.27 | **3.32** | **1.07** | **0.83** |
| + beam-target, edge-weighted ($T_e\approx8$) | 2.19 | 41 | 50 | 32 | 1.27 | 2.84 | 0.96 | 0.74 |

Notes on the table:
- $Q_{th}$ falls by more than the 0.51 fuel factor because the alpha heating halves too. The required $P_{aux}$ goes up.
- The fast-ion stored energy is 1.5–2.2 MJ against a thermal 13–14.5 MJ. That fast pressure removes about 12% of the beta budget.

**The tritium-rich core is self-defeating.** Scanning the T fraction with every correction applied and $\eta=0.64$ [N]:

| T fraction | $Q_{th}$ | $Q_{tot}$ | $Q_{eng}$ |
|---|---|---|---|
| 0.50 | 2.90 | 4.00 | 1.23 |
| 0.60 | 2.82 | **4.17** | **1.26** |
| 0.85 | 1.27 | 3.32 | 1.07 |

- The optimum is about 60% T. That is an ordinary near-50/50 NBI-heated tokamak, where beam-target fusion is the usual side contribution.
- The "deliberately beam-target, T-rich amplifier" adds nothing over a standard NBI-heated D-T plasma.
- JET pushed beam-target because its thermal Q was far below 1 (Q = 0.33 overall [M, Maslov]), not because T-rich is optimal at reactor Q.

**$Q_{eng}$ ceiling for the plasma side** [N]: about **1.1–1.3** at $R_0=1.38$ with the $\eta=0.64$ photoneutralizer, and about **0.8–1.0** with a 200 keV photoneutralizer (next paragraph).

### 1.2 Driver efficiency: 0.64 is misapplied

Siphore [arXiv 1911.12210, opened] gives the wall-plug formula and its 0.64 operating point [E].
- The formula is $\eta=P N T/(P N/\epsilon_{ps}+P_{recov}+P_s+P_{sub})$.
- The 0.64 point is for a **1 MeV, 30 A D⁻** beam: $N=0.875$, $T=0.8$, $P_{recov}=0.37$ MW, $P_s=1$ MW, $P_{sub}=2$ MW, $\epsilon_{ps}=0.9$.
- I reproduce it: 0.645 [N].

At 200 keV with the same 30 A, the beam power is 6 MW. The fixed source and substation loads then dominate, and $\eta\approx$ **0.49** even with $N=0.99$ [N]. Scaling every auxiliary load with current keeps it at 0.49 [N].

### 1.3 Engineering limits (decisive)

The plasma inner edge is at $R_0-a=0.92$ m. The peak field on the TF leg is $B_{pk}=B_0R_0/(R_0-a-\Delta)$ [N]:

| Inboard build Δ | TF leg face | $B_{pk}$ | HTS life scaled from ARC |
|---|---|---|---|
| 0.85 m, ARC's inboard blanket + shield [M, ARC] | 0.07 m | 158 T | – |
| 0.6 m | 0.32 m | 34 T | 0.53 FPY |
| 0.5 m | 0.42 m | 26 T | 0.18 FPY |

How the HTS life is scaled:
- ARC gets at least 9 FPY of TF life from 0.85 m with attenuation $9\times10^{-5}$ [M, ARC]. That implies an e-folding length of about 9 cm [N].
- ARC's neutron wall load is 1.93 MW/m² [N], against 2.1 MW/m² here.

**The TF leg does not fit.**
- The leg must carry $NI=2\pi R_0B_0/\mu_0=55$ MA-turns.
- At 150 MA/m² in the winding pack plus 50% steel (my assumptions), the leg needs 0.74 m² [N].
- That leg does not fit inside a 0.42 m radius even with a zero bore. **There is no room left for a central solenoid.**

**The inductive flux is short.**
- The current ramp needs $L_pI_p+0.4\mu_0R_0I_p\approx13$ Wb [N].
- The flat-top loop voltage (neoclassical Spitzer at 12 keV, $Z_{eff}$ 1.5) is 20–40 mV, which is 70–140 Wb per hour of flat-top [N].
- A CS of radius 0.25 m swinging ±20 T holds only about 5 Wb [N], and C1 has no CS bore at all.
- **"Purely inductive at 0.85 duty" is impossible at this size.** NBCD from 30 MW at 200 keV could supply perhaps 0.5–1 MA [N, rough efficiency, uncited], which does not close the gap.

### 1.4 Tritium

The proposer cites Parisi et al. [arXiv 2406.05970, opened] for "<0.1 kg". That paper is about tritium-**lean** fuel: more D than T, which raises the tritium burn efficiency (TBE) [E]. PBAT's core is T-**rich** (85% T), the opposite case.

My throughput numbers at $\tau_p=0.4$–2 s [N]:
- T throughput is 0.4–2.0 kg/day, against a burn of $3.6\times10^{19}$/s.
- TBE is **0.8–3.8%**, below the 7% unpolarized 50/50 baseline in Parisi.
- The beams inject D at $9.5\times10^{20}$/s into a plasma holding only $3.3\times10^{20}$ D, so the D must be pumped out continuously. Pumping D also pumps T, which keeps TBE low.

Scaling Parisi's ARC-class 0.69 kg startup inventory by power and by 1/TBE gives about 0.25–1.2 kg [N]. That is not below 0.1 kg.

### 1.5 Prior art and novelty

- JET's beam-target-maximized scenario [M, Maslov].
- The two-component torus (cited by the proposer; I did not open a source).
- Beam-driven sub-ignited tokamaks are a known variant. The one new element, "plant at low thermal Q by design", is exactly the part that fails: the optimum fuel mix reverts to a normal NBI tokamak.

### 1.6 Bench test

- The 30 kV retarding-grid recovery bench is D-D only and cheap.
- But it measures positive-ion residual-beam recovery at 30 kV. Siphore's efficiency depends on a laser photodetachment cavity and 1 MeV negative-ion recovery, so the bench result does not transfer.
- Low value.

**Verdict: killed** at the stated size. A beam-augmented ARC-size pulsed tokamak survives, but beam-target then adds only about +1 to $Q$ and is not the concept.

---

## 2. C2: the fusion homopolar (centrifugal mirror with alpha-to-rotation channeling and DC extraction)

### 2.1 Energy books of the base case

All inputs are from MCTrans++ Table 5 [E, arXiv 2304.01496v3, opened]: $P_{in}=20$ MW, $P_\alpha=25$ MW, $Q_{sci}=7.0$, $T_e=56$, $T_i=45$ keV, $M_A=1.25$, $\rho^*=0.091$. The paper solves the radial current from the angular-momentum balance, so $P_{in}$ is an output of that balance.

| Ledger | Terms | Total |
|---|---|---|
| Momentum losses | $P_{\parallel i}$ 8.6 + $P_{CX}$ 2.1 + viscous 9.0 | 19.7 MW ≈ $P_{in}$ |
| Heat sources | $P_\alpha$ 25 + viscous 9.0 | 34.0 MW |
| Heat losses | brems 2.2, cyc 2.6, $\perp i$ 2.3, $\parallel i$ 7.5, $\parallel e$ 19, CX 0.08 | 33.7 MW |

So the energy leaving the plasma is 44.4 MW, which equals $P_{in}+P_\alpha$ [N].

**The decisive point is energy conservation.**
- In steady state, $P_{supply}=P_{out}(\text{state})-P_\alpha$, whatever fraction $f$ of the alpha power goes to rotation instead of heat.
- The proposer writes $P_{drv}=P_{in}-fP_\alpha$. But $P_{in}=20$ MW already has the full 25 MW of alpha heating subtracted, so this counts $P_\alpha$ twice.
- At a fixed plasma state, the heat equation $9+25(1-f)=33.7$ forces $f=0$. Any $f>0$ cools the electrons to a new state.
- The supply saving is then only the change in $P_{out}$.

**The honest gain.** Cool the electrons from 56 to 45 keV [N]:
- Cyclotron and bremsstrahlung losses drop by about 1.3 MW.
- The electron end loss $\parallel e$ (19 MW) dominates. Under Pastukhov-type scaling at fixed density it behaves roughly as $T_e^{-1/2}$, so cooling the electrons raises it (my scaling assumption).
- The effective $f$ is therefore **−0.03 to +0.05**. Even the optimistic case $\parallel e\propto T_e$ gives only $f=0.20$, not the 0.3–0.6 the proposer assumes.
- Fetterman & Fisch [PRL 101, 205003, opened] do say alpha energy can "directly enhance the rotation energy" and remove ash quickly [M theory]. That is consistent with the above. The benefit is ash removal and a possible hot-ion state, which can only be found with a transport run. It is not a subtraction from the supply power.

**Energy recovery is worthless to the power balance** [N]:
- $W_{rot}=\tfrac12CV^2=288$ MJ (with $C=23\,\mu$F and $V=5$ MV [E]).
- The plasma's own $RC=1.3\,\text{M}\Omega\times23\,\mu\text{F}=30$ s, and spin-up takes $W/P_{in}=14.5$ s.
- Writing off all 290 MJ each pulse costs 0.08 MW averaged over a 1 h pulse, or 0.8 MW over a 6 min pulse, against about 64 MWe gross.
- "Regenerative DC machine" changes $Q_{eng}$ by under 1%.

### 2.2 $Q_{eng}$ ceiling [N on E inputs]

I use the proposer's own plant model ($\eta_{th}$ 0.40, supply 0.9, $M$ 1.15).

| Basis | $P_f$ | $Q_{eng}$ |
|---|---|---|
| Table 5 neutron rate, $2.4\times10^{19}$/s | 68 MW | **1.56** |
| $5P_\alpha$ | 125 MW | 2.46 |
| $Q_{sci}P_{in}$ | 140 MW | 2.67 |
| Optimistic $f=0.2$, at $P_f$ = 125 MW | 125 MW | 3.1 |

Table 5 is internally inconsistent by about a factor 2. The proposer's "$P_f=125$ MW [E,10]" is not stated anywhere in the paper.

Limits on the base case, all from MCTrans++ itself [E]:
- The reactor point sits at the model's validity and equilibrium limits ($M_A=1.25$, $\rho^*\approx0.1$).
- It assumes classical transport and $R_{exh}=R_{min}$, which the paper calls the optimistic choice.
- It assumes $Z_{eff}$ 3.
- The paper itself flags high-voltage breakdown as a major challenge.

### 2.3 Prior art and the bench test

The pieces are all published:
- Alpha channeling into rotation (Fetterman–Fisch).
- The centrifugal-mirror reactor and its circuit model with plasma R and C (MCTrans++).
- CMFX experiments (8.4e6 n/s and 1500 km/s [M]; $T_i$ 720 eV [inferred], arXiv 2505.23047, opened).

The only new piece, closing the loop on the supply, is the accounting error.

On the bench test:
- The rotational kinetic energy in a 1 L, $10^{18}$ m⁻³ bench plasma is 0.1–80 mJ [N]. That is comparable to the energy stored in the cables and capacitor, so a "recovery fraction" would measure the circuit, not the plasma.
- The bench is safe and cheap, but it measures a number that does not matter at reactor scale.

**Verdict: killed** as a new concept. Its parent, the centrifugal-mirror reactor, survives as known prior art with an extrapolated $Q_{eng}\approx1.6$–2.7.

---

## 3. C3: a Greenwald-free lithium-wall compact pulsed tokamak

### 3.1 The Greenwald break is irrelevant [N]

- Case E: $n=2.42\times10^{20}$ at an operating $f_{GW}=0.36$.
- At 5.3 T: $n=1.06\times10^{20}$, also beta-limited.
- The size scan is identical for $f_{GW}=0.85$ and $1.3$.
- The DIII-D $f_{GW}>1$ result [M, Ding Nature 629, 555, opened] was at high $\beta_p$, $q_{95}\approx8.5$, $I_p$ 0.73 MA. At $q_{95}=3.5$ it is both unneeded and unshown.

### 3.2 Radial build and flux set the size, not H [N]

Fixed inputs: $B_{pk}=23$ T, as on ARC's coil [M, ARC], so $B_0=23(R_0-a-\Delta)/R_0$; A = 3; TF leg at 150 MA/m² with 50% steel; the CS fills the bore up to 20 T; PF coils supply half the ramp flux; $f_{bs}$ 0.5. Plasma physics is the proposer's, plus brems, fast ions and beam-target.

**Without a flat-top requirement:**

| Target | Δ | H | $R_0$ | $B_0$ | CS flux vs ramp |
|---|---|---|---|---|---|
| $Q_{eng}=1$ | 0.85 | 2.0 | 2.02 m | 5.7 T | 0 Wb vs 20 Wb |
| 100 MWe | 0.85 | 2.0 | 2.34 m | 7.0 T | 10 Wb vs 33 Wb |

In both rows there is **no flat-top at all**.

**Requiring a 30 min inductive flat-top:** $R_0=$ **2.9 m** at Δ 0.6, and **3.3 m** at Δ 0.85, for H = 1.0, 1.5 or 2.0 alike. The CS flux sets the size, H does not. That is ARC size.

Other checks:
- At the proposer's case E ($R_0=1.56$), Δ 0.85 gives $B_{pk}=66$ T.
- At the 100 MWe point ($R_0=1.94$), Δ 0.85 gives $B_{pk}=35$ T, and HTS life with a 0.5–0.6 m shield is 0.12–0.47 FPY.

### 3.3 Other weaknesses

- **H ≈ 2 rests on LTX-β alone.** LTX-β shows 2–4× scaling in a small, cold device with a flat $T_e$ [M, Boyle NF 63, osti 1968526, opened]. Nothing shows it at reactor heat flux.
- **The 100 MWe point is fragile.** The proposer's $Q_p\approx120$ is near ignition, where tiny changes in H swing the result.
- **The lithium wall is unproven at these loads.** A 3 MW/m² neutron wall load under a liquid-Li wall, and T retention in Li, are untested [N/E].

### 3.4 Prior art and bench test

- Compact high-field pulsed tokamaks and Li-wall confinement are known. The integration scan is new bookkeeping, not a new device.
- The Li-coupon D-retention bench is D-D-glow only, feasible and cheap. It re-measures a known effect.

**Verdict: killed** as "the smallest net-electric tokamak at 1.4–1.6 m". What survives is a pulsed ARC-class (about 3 m) machine, which is known.

---

## 4. Citation audit (all opened)

| # | Source | Status |
|---|---|---|
| 1 | Siphore | **Misapplied.** 0.64 is for 1 MeV, 30 A D⁻. At 200 keV it is about 0.49 [N]. |
| 2 | Maslov NF 63 112002 | Correct: 59 MJ, 50.5 MJ in 5 s, 10.1 MW, Q 0.33, 15/85, scenario designed to maximize beam-target. |
| 3 | Liu 2024 | Correct. |
| 4 | CNL | Correct. |
| 5 | Parisi 2024 | **Misused for C1.** The paper's case is T-lean (D-rich); PBAT is T-rich 85%. The <0.1 kg figure does not transfer. |
| 6 | ARC | Correct: 89 MW of drive is 31% of 283 MWe gross. |
| 7 | LTX-β | Correct. |
| 8 | Ding | Correct. Its relevance at $q_{95}$ 3.5 is overstated, which the proposer admits. |
| 9 | Fetterman–Fisch | Correct. The proposer's drive-subtraction formula does not follow from it. |
| 10 | MCTrans++ | "$P_f=125$ MW" is not in the paper. Table 5's neutron rate implies 68 MW, and $Q_{sci}$ 7 implies 140 MW. |
| 11 | CMFX | Correct. |
