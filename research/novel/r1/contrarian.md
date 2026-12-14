# R1 novel concepts, contrarian lens

Lens key: `contrarian`. This audit takes five assumptions the field treats as settled, makes the strongest numeric case that each one is wrong, and keeps only the breaks that survive the numbers. Three concepts are built from the breaks that survived.

Status: first pass, cut short on request. The power balances are 0-D Python estimates. They have not been run through a code yet. Section 6 lists what is left.

Number tags:
- **[M]** measured, taken from an opened source.
- **[E]** extrapolated, from a design study in an opened source.
- **[N]** new, my own estimate in this note. Scripts are listed under Reproduce.

Reproduce (numpy only, no scipy on this box):
`python3 $TMPDIR/a8917-nov-contrarian/pb2.py`. The output is in `pb2.out` in the same folder.

---

## 1. Shared tools

**Reactivities.** These use the Bosch–Hale fits.

Checks:
- $\langle\sigma v\rangle_{DT}(10\,\text{keV}) = 1.14\times10^{-22}$ and $(20\,\text{keV}) = 4.33\times10^{-22}\ \text{m}^3/\text{s}$.
- $\sigma_{DT}(64\,\text{keV, CM}) = 5.06$ b.
- $\langle\sigma v\rangle_{DD,\text{total}}(20\,\text{keV}) = 5.0\times10^{-24}$.

All of these match the published tables.

**Plant power balance (driven, no current drive) [N].** The model:

$$P_{gross}=\eta_{th}\big[Q_p P_{in}(0.8M+0.2)+P_{in}\big],\quad P_{recirc}=P_{in}/\eta_{drv}+0.06P_{gross}$$

Inputs: $\eta_{th}=0.45$, blanket multiplication $M=1.15$, house load 6% of gross.

Result:

| $\eta_{drv}$ | $Q_{eng}=1$ needs $Q_p$ | $Q_{eng}=3$ needs $Q_p$ |
|---|---|---|
| 0.26 (ITER-class NBI, <30% [M]) | 7.2 | 27 |
| 0.40 | 4.4 | 17 |
| 0.64 (photoneutralizer NBI design [E]) | **2.4** | 10.4 |

The point of this table is that **driver efficiency matters as much as plasma Q**. The ITER NBI figure (below 30%), the DEMO target (above 60%) and the 0.64 wall-plug photoneutralizer design are from Siphore [1].

---

## 2. Audit of the five assumptions

### A1. "Fusion plasmas must be thermal Maxwellians." Partly broken.

**The case against it.**
- JET's 59 MJ record pulse used a 15/85 D/T mix with pure-D NBI plus fundamental D ICRF.
- That scenario was deliberately built to maximise beam-target fusion at the expense of thermonuclear fusion [M, 2].
- It made 50.5 MJ over 5 s, which is $P_{fus}=10.1$ MW at $Q=0.33$ [M, 2].
- So the best fusion energy ever made in a magnetic device was mostly non-thermal.

**My slowing-down integral [N].** One D ion slows on electrons and ions in an 85% T plasma (Stix form, cold target). Its energy multiplication is $Q_{bt}=E_{fus}/E_b$:

| $T_e$ (keV) | $E_c$ (keV) | $E_b$=100 | 200 | 500 | 1000 keV |
|---|---|---|---|---|---|
| 10 | 149 | 0.97 | 1.83 | 1.26 | 0.74 |
| 20 | 299 | 1.18 | 2.56 | 2.03 | 1.28 |
| 30 | 448 | 1.25 | 2.86 | 2.46 | 1.64 |

$Q_{bt}$ does not depend on density. It peaks near $E_b\approx200$ keV, at **about 2–3**.

**What survives.** Beam-target alone tops out at $Q_{bt}\approx3$. Even with a 0.64 driver that is only $Q_{eng}\approx1.2$, so it cannot be the whole plant.
- It is a free **additive** term on top of a modest thermal $Q$, and it pulls the breakeven $Q_p$ down by 2–3.
- Rider-type limits still kill large non-Maxwellian gain for aneutronic fuel. Liu et al. 2024 find that p-¹¹B recirculating power stays substantially greater than fusion power, whether the electrons are Maxwellian or not [M, 3].
- So this break is real for D-T as an amplifier, and not real as a path to p-B.

**Killed by numbers: beam into a solid tritide [N].** A D beam at 100–1000 keV gives $1.7\times10^{-5}$ to $1.0\times10^{-4}$ fusions per ion, which is $Q\approx2$–$4\times10^{-3}$. The assumed stopping power is about 50 keV/µm. The +15% electrochemical loading effect seen at UBC (search snippet only, not opened) changes nothing at that scale.

### A2. "D-T is the only near-term fuel." Survives, with a twist.

**The case against it.**
- Civilian tritium stock is about 30 kg and decaying, production is only a few kg/yr, and a 1 GW reactor needs 50–60 kg/yr [M, 4].
- My numbers [N]: 100 MW of D-T fusion burns 5.6 kg T per full-power year, and 500 MW burns 28 kg.

**Why the break fails.**
- Catalysed D-D, where the tritium and ³He bred in a pure-D plasma are burned in place, gives only 2.6–2.8% of the D-T power density at 10–20 keV.
- At equal T that means about **35–39× the D-T $n\tau$**, still 17× at 50 keV [N].
- A pure-D plasma at 20 keV self-sustains only $n_T/n_D\approx0.3\%$ [N].
- D-T stays the reactor fuel.

**The twist that survives.** Tritium-*lean* D-T keeps the power and cuts the tritium inventory.
- Spin polarization raises the D-T cross section by $A_J=1+P_DP_T/2$, up to ×1.5 [M theory, 5].
- In a tritium-lean mix, tritium burn efficiency rises from 7% (50:50 unpolarized) to 23–32% [E, 5].
- An ARC-class minimum startup inventory falls from 0.69 kg to 0.03–0.08 kg [E, 5].
- JET already ran 15/85 D/T, the mirror image of this [M, 2].
- The garage track stays D-D only, as the rules require.

### A3. "Steady state beats pulsed." Broken for compact machines.

**The case against it.**
- ARC's published balance: LHCD 25 MW (69.6 MW wall-plug) plus ICRF 13.6 MW (about 19 MW wall-plug) [M, 6].
- That is 89 MW of wall-plug drive out of 283 MWe gross, **31% of gross**, for a net of 190 MWe [M, 6].
- My redo [N]: the same plant run pulsed with no current drive, 0.85 duty and a 5% dwell penalty nets **about 222 MWe time-averaged**, 17% more than the steady-state version.

**My 0-D size scan [N].** Assumptions: IPB98(y,2) scaling, A=3, κ=1.8, q95=3.5, ⟨T⟩=12 keV, βN ≤ 3, heating and current-drive launchers shared.

Results:
- At $Q_{eng}=1$, pulsed needs a radius about 4% *larger*, because the duty penalty outweighs the saved current-drive power when $Q_p\approx5$.
- At a 100 MWe target and B=8 T with $f_{GW}=1.3$, H=1.5: pulsed reaches $R_0=2.42$ m against 2.62 m steady, with $Q_{eng}$ 1.78 against 1.41.

**Verdict.** Pulsed wins wherever the bootstrap fraction is below about 0.6 and $Q_p$ is above about 10. It is a wash at marginal Q. It loses if fatigue sets the lifetime (not modelled).

### A4. "Bigger is better." Partly broken.

**The case against it.** The size-scaling argument rests on fixed $H$, fixed $f_{GW}\le0.85$ and $\eta_{drv}\approx0.3$. Relax those three and the minimum net-electric radius drops a long way [N, from the scan].

| Case (B0 = 8 T) | $R_0$ at $Q_{eng}=1$ | $P_f$ | $Q_p$ |
|---|---|---|---|
| A steady, $f_{GW}$ 0.85, H 1.0, η 0.40 | 3.44 m | 1360 MW | 4.5 |
| D pulsed, $f_{GW}$ 1.3, H 1.5 | 2.18 m | 384 MW | 5.4 |
| E pulsed, $f_{GW}$ 1.3, H 2.0 | 1.56 m | 141 MW | 5.8 |
| F as E plus η 0.64 driver | **1.38 m** | 97 MW | **3.1** |

At B0 = 5.3 T the same cases give 6.06, 3.84, 2.72 and 2.42 m.

**Sanity check.** With the ARC parameters, the model gives 409 MW and 30 MW of current drive, against the published 525 MW and 38.6 MW. That is about 20% low, which is conservative.

**What survives.** Smallness is not ruled out by physics. It hangs on two empirical bets, H ≈ 2 and $f_{GW}$ ≈ 1.3, which A5 addresses. Wall load in case F is 2.1 MW/m², which is acceptable.

### A5. "Confinement scaling laws are fixed." Partly broken.

**The case against it.**
- **Lithium walls.** LTX-β, with low-recycling lithium walls, shows confinement that frequently exceeds the ohmic and H-mode scalings by 2–4×. It has flat $T_e$ with a hot edge, and NBI heating does not degrade $\tau_E$ [M, 7].
- **Density.** DIII-D held $f_{Gr}>1$ with H98 ≈ 1.5 for 2.2 s (24 τE), reaching line-averaged $f_{Gr}$ up to 1.3, on-axis 1.7, and H98 up to 1.8 [M, 8].
- That DIII-D shot had βN ≈ 3.5, q95 ≈ 8.5, Ip 0.73 MA and BT 1.89 T [M, 8].
- Fusion pilot plant designs need $1\le f_{Gr}\le1.3$ and $1\le H_{98}\le1.65$ [M, 8].

**Caveats.**
- LTX-β is a tiny, low-temperature device, so its 2–4× is not yet a reactor H factor.
- The DIII-D result was at high q95, low current.
- EAST "density-free" and negative-triangularity $f_{GW}\approx1.7$–2 results came up in search snippets only and are **not cited**, because I did not open them.

**Verdict.** H = 1.5 with $f_{GW}$ = 1.3 is measured, separately, in the right regime. H = 2 combined with $f_{GW}$ = 1.3 at reactor q95 is extrapolated.

### Killed by logic: the oscillating-compression tokamak [N]

The idea is to cycle major-radius compression C(t), which gives $P_f\propto C^{14/3}$.

- A sinusoid of amplitude 0.3 time-averages to 1.39× the uncompressed power.
- Simply sitting at C = 1.3 gives 3.40×.
- So oscillation always loses to holding the compressed state. Dropped.

---

## 3. Concept C1: PBAT, a Pulsed Beam-Augmented Tritium-lean amplifier tokamak

**One line.** A compact inductive (no current drive) D-T tokamak that is meant to run at low thermal Q (about 3). Its gain is topped up by deliberate beam-target fusion from efficient 200 keV D beams into a tritium-rich, polarized core, as an amplifier and not an ignition machine.

**Mechanism.**
- Plasma current is purely inductive, pulsed at about 0.85 duty with a long flat-top. This breaks A3.
- 200 keV D neutral beams from photoneutralizer injectors at $\eta\approx0.64$ inject into a 15/85 D/T core.
- At $T_e$ = 20 keV each beam ion returns $Q_{bt}\approx2.6$ [N], which breaks A1.
- Thermal $Q_{th}\approx3$ comes from high density ($f_{GW}$ 1.3) and H ≈ 2 on lithium walls (A5).
- Optional spin-polarized T pellets add the ×1.5 cross section and raise tritium burn efficiency (A2 twist).

**Fuel.** Tritium-lean D-T. The beams carry D and the core is T-rich. The bred T inventory target is below 0.1 kg [E, 5].

**Prior art and what is new.**
- Prior art: the two-component torus (1970s) and JET's 2021–23 beam-target-maximised scenario [M, 2].
- The Siphore photoneutralizer design [E, 1] and spin-polarized, tritium-lean fuel [E, 5].
- New: nobody has designed a *power plant* that runs at low thermal Q on purpose. Here Q_eng > 1 comes from the product of efficient drivers, beam-target gain and no current-drive tax.
- The design rule this note derives [N]: $Q_p^{breakeven}=2.4$ at $\eta_{drv}$ = 0.64, against 7.2 at ITER-class 0.26.

**Power balance [N].** Case F scan point: R0 = 1.38 m, a = 0.46 m, B0 = 8 T, Ip 4.5 MA, n = 2.4e20, H 2.0, $f_{GW}$ 1.3.
- Thermal: $P_f$ = 97 MW from 31 MW of beams, so $Q_{th}$ = 3.1.
- Beam-target adds $Q_{bt}$ = 1.5–2.5, giving total Q = 4.6–5.6.
- $Q_{eng}$ = 1.6–1.9 at η = 0.64, or 1.04–1.21 at η = 0.40.
- Lawson: $nT\tau_E$ with τE ≈ 0.4 s is about 1.2e21 keV·s/m³. That is below ignition, which is the point.

**Biggest risk.**
- **Beam penetration.** At n = 2.4e20 the e-folding length is about 0.28 m against a = 0.46 m [N, rough $\sigma_s$ = 1.5e-20 m²]. Beams deposit off-axis, where $T_e$ is lower and $Q_{bt}$ drops.
- Higher $E_b$ lowers $Q_{bt}$ (table in A1).
- H ≈ 2 at $f_{GW}$ 1.3 is unproven at once [E].
- The photoneutralizer is a design paper, not hardware [E, 1].

**First simulation.** In order:
1. Extend the 0-D model with a radial beam deposition and slowing-down kernel. Done properly with NUBEAM-like physics, that becomes TORAX with a beam source.
2. Then run a cfspopcon POPCON over ($f_{GW}$, H, $E_b$, $P_{NB}$) to map where $Q_{th}+Q_{bt}$ > 2.4.

**First bench test.**
- A 30 kV, D-D-only ion beam energy-recovery collector on the fusor HV supply: a retarding-grid collector that sends the un-neutralized beam fraction back to the supply.
- Measure the recovered current fraction against space-charge density.
- This tests the "recovery" term that the 0.64 wall-plug figure depends on.
- Estimated cost about **CAD 2,500** [N]: grids, a ceramic standoff, a 30 kV divider, a Faraday cup and a picoammeter, reusing the F1 chamber and supply.

---

## 4. Concept C2: the fusion homopolar, a centrifugal mirror with alpha-to-rotation channeling and DC extraction

**One line.** A supersonically rotating D-T mirror plasma is a giant homopolar flywheel. Alpha energy is channeled into rotation instead of heat, and the rotation's stored energy and current come back out as DC through the end electrodes, skipping part of the thermal cycle.

**Mechanism.**
- A radial E field crossed with an axial B drives E×B rotation at Mach about 4.5.
- The centrifugal potential $e\phi/T_e\approx(1/R_m-1)M^2/4$ confines the ions axially.
- Fetterman and Fisch showed that alpha energy can be channeled directly into rotation energy, and alphas removed fast [M theory, 9].
- New here: treat the plasma as the rotor of a homopolar machine. Channeled alpha power cuts the drive power the electrodes must supply.
- At the end of a pulse, the 290 MJ rotational energy [E, 10] is recovered capacitively, not dumped.

**Fuel.** D-T for the reactor. The garage version is D-D or hydrogen at low power.

**Prior art and what is new.**
- CMFX measured up to 8.4e6 n/s at 65 kV and rotation up to 1500 km/s [M, 11].
- CMFX inferred $T_i$ about 720 eV and $nT\tau$ about 1.9e17 keV·s/m³ [inferred, 11].
- The MCTrans++ reactor case reaches $Q_{sci}$ = 7 with $P_{in}$ = 20 MW [E, 10].
- The channeling theory is from Fetterman and Fisch [9].
- New: closing the loop electrically. Channeling sends alpha power to rotation, the electrodes see a lower drive load, and the stored kinetic energy is recovered at shutdown. The plant becomes a regenerative DC machine rather than a heat engine with a driver.

**Power balance [N on E inputs].** Inputs are MCTrans++ values [E, 10]: $P_\alpha$ = 25 MW, $P_f$ = 125 MW, $P_{in}$ = 20 MW, η_th = 0.40.

| Alpha fraction channeled | Supply η | Drive | Gross | $Q_{eng}$ | Net |
|---|---|---|---|---|---|
| 0 | 0.90 | 20 MW | 64 MWe | 2.46 | 38 MWe |
| 0.3 | 0.90 | 12.5 MW | 61 MWe | 3.48 | 44 MWe |
| 0.6 | 0.90 | 5 MW | 58 MWe | **6.42** | 49 MWe |

The rotational energy loss at a 0.8–0.9 recovery fraction is 29–58 MJ per pulse.

**Biggest risk.**
- Whether alpha channeling into rotation works at high efficiency in a real mirror geometry is unproven.
- The MCTrans++ case assumes classical perpendicular transport and $Z_{eff}$ = 3 [E, 10].
- Electrode–plasma arcing and insulator breakdown at 5 MV [E, 10].

**First simulation.**
1. MCTrans++ (open) with an added channeling source term, to find the channeling fraction needed for $Q_{eng}$ > 3.
2. Then Gkeyll gyrokinetic or Vlasov runs of the rotating mirror, to check end losses and whether wave-driven alpha diffusion couples to rotation.

**First bench test.**
- A permanent-magnet NdFeB mirror (R about 3–5) with a central coaxial electrode, making a rotating hydrogen or argon plasma at 0.5–2 kV.
- Measure the rotation by Doppler shift with a cheap fibre spectrometer.
- Measure the energy returned to a capacitor bank when the drive is crowbarred. This is the "plasma as capacitor" recovery fraction, the key homopolar number.
- No tritium and no meaningful neutrons.
- Estimated cost about **CAD 3,000** [N]: magnets, a turbopump borrowed from F1, a capacitor bank, a spectrometer, and a 2 kV supply.

---

## 5. Concept C3: a Greenwald-free lithium-wall compact pulsed tokamak (smallest net-electric tokamak)

**One line.** Use the three empirical breaks together: density above Greenwald, H ≈ 2 from low-recycling flat-profile lithium walls, and pulsed operation with no current drive. The goal is to find the smallest tokamak with $Q_{eng}$ > 1, about 1.4–1.6 m at 8 T, against about 3.4 m for the conventional assumptions.

**Mechanism.**
- A liquid or evaporated lithium first wall gives low recycling, so the edge stays hot and $T_e$ stays flat [M, 7].
- That raises the effective H.
- High-q95, high-βp operation of the DIII-D kind allows $f_{GW}$ ≈ 1.3 [M, 8].
- Inductive pulses avoid the 31%-of-gross current-drive tax [M → N, 6].

**Fuel.** D-T, tritium-lean. The garage studies are D-D only.

**Prior art and what is new.**
- Prior art: the LTX-β lithium wall results [7], the DIII-D high-density, high-confinement regime [8] and ARC [6].
- New: an integrated size scan with all three breaks applied together and the driver efficiency made explicit [N].
- That scan shows each break buys about 30–40% in radius, and together about 2.5× less radius (about 15× less volume). It also shows which single parameter (H) carries most of the gain.

**Power balance [N].** At B0 = 8 T:
- Case E (η 0.40): R0 = 1.56 m, Ip 5.1 MA, $P_f$ 141 MW, $Q_p$ 5.8, $Q_{eng}$ 1.06.
- For 100 MWe net: R0 = 1.94 m, $P_f$ 270 MW, $Q_p$ about 120 (near ignition), $Q_{eng}$ 8.5, wall load 3.0 MW/m².
- The baseline (A) needs 3.54 m for the same net.

**Biggest risk.**
- H ≈ 2 is shown only in a small, cold device. Lithium walls at reactor heat flux and neutron fluence, plus tritium retention in lithium, are untested.
- The DIII-D $f_{GW}$ > 1 shots were at q95 ≈ 8.5, not 3.5 [M, 8].
- Combining both at low q95 is an extrapolation [E].

**First simulation.** cfspopcon POPCON scans over (R0, B0, $f_{GW}$, H, q95), then PROCESS to check the full plant, magnets and costs. Add a TORAX flat-profile transport run with the edge temperature as a boundary condition, to see whether H ≈ 2 follows from the low-recycling edge.

**First bench test.**
- Lithium-coating recycling measurement in the F1 fusor chamber, using D-D glow only.
- Evaporate Li onto a heated coupon, run a D₂ glow, then measure D retention by gas balance (pressure-rise after shutoff) and by thermal desorption with an RGA.
- Compare against a bare stainless coupon.
- Estimated cost about **CAD 1,500** [N]: Li evaporator, coupon heater, RGA time and a capacitance gauge.

---

## 6. What is left (cut short on request)

- The C1 beam-target figure uses a cold-target, on-axis estimate. A radial deposition model is not written yet.
- The C2 alpha-channeling fraction is a free parameter, not derived.
- No open code (cfspopcon, TORAX, MCTrans++, Gkeyll) has been run. All numbers are 0-D.
- The EAST density-free and negative-triangularity high-$f_{GW}$ claims need their pages opened before they can be cited.
- No optional fourth concept.

## Sources (all opened)

1. Siphore photoneutralizer NBI design: https://arxiv.org/pdf/1911.12210
2. Maslov et al., NF 63 (2023) 112002, JET D-T record scenario: https://iris.cnr.it/retrieve/5e186c29-3f67-4a84-9de5-72aa19bb0782/prod_487577-doc_202607.pdf
3. Liu et al. 2024, Rider revisited: https://arxiv.org/abs/2405.13260
4. CNL on tritium supply: https://www.cnl.ca/?p=18553
5. Parisi, Diallo, Schwartz, NF 64 (2024), spin-polarized tritium-lean fuel: https://arxiv.org/html/2406.05970v1
6. Sorbom et al. 2015, ARC: https://ar5iv.labs.arxiv.org/html/1409.3540
7. Boyle et al., NF 63 (2023), LTX-β: https://www.osti.gov/biblio/1968526
8. Ding et al., Nature 629, 555 (2024), DIII-D high density: https://escholarship.org/content/qt5wp162pb/qt5wp162pb.pdf
9. Fetterman and Fisch, PRL 101, 205003 (2008): https://w3.pppl.gov/~fisch/fischpapers/2008/fetterman.PRL08.pdf
10. Schwartz et al., JPP 90 (2024), MCTrans++: https://arxiv.org/html/2304.01496v3
11. CMFX results: https://arxiv.org/html/2505.23047v1
