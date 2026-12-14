# Critique of the small-scale lens, round 1 (PolarPinch, SpinBottle, Garage micro-pinch)

This is the physics critic's report on `small-scale.md`.

The scripts are in `$TMPDIR/a8917-nov-ss-critic/`:
- `crit.py`: pinch and polarization
- `crit2.py`: mirror, plus Q_eng for the pinch
- `crit3.py`: garage yields and counting

DT and DD reactivities use the Bosch-Hale fit. As a check, it gives $\langle\sigma v\rangle_{DT}=1.14\times10^{-22}$, $4.33\times10^{-22}$ and $8.39\times10^{-22}\,\mathrm{m^3/s}$ at 10, 20 and 45 keV.

Labels: **[M]** is measured and from a source I opened. **[X]** is extrapolated from a source. **[N]** is my own estimate.

## Summary

| concept | verdict | the number that decides it |
|---|---|---|
| PolarPinch | **killed** (as a polarized-fuel concept) | The cited polarized-D source is DI or HBr photolysis, which makes one I or Br atom per D. That makes radiation $\sim10^4$ times fusion [N]. Polarization is worth only 1 to 16% in current [N]. The polarized-fuel need is $10^{22}$ to $10^{23}$ atoms/s, against the ABS limit of $\sim10^{17}$/s [M]. |
| SpinBottle (short module) | **survives** (weakly; known variant) | The MCTrans++ reference point disagrees with itself: 68 MW (from its neutron rate) against 140 MW (from $Q_{sci}=7$). Add 3 to 10 MW of fixed load and an L = 3 m module gives $Q_{eng}\approx0.4$ to 1.5 [N]. The 5 MV DC drive does not shrink with L. |
| Garage micro-pinch (D-D) | **survives** as a demonstrator; its headline science goal is void | The "4.1 vs 9.4 ambiguity" it was built to settle is already answered in the cited paper: the 370 kA data were 100% D, so the exponent is 4.1 to 4.9 [M/N]. The yield at 100 kA spans $2\times10^1$ to $2\times10^5$ n/shot, which means 0.006 to 6 counts per shot per detector [N]. |

---

## 1. PolarPinch: SFS Z-pinch, spin-polarized D-T, and inductive recovery

### 1.1 What the sources actually say

- **Shumlak's design point.** The IAEA 2020 poster opens without trouble; the proposer reported a 403, but I got it with curl. It reads "SFS Z pinch achieves fusion breakeven conditions at **650 kA**", not 600 kA. The 650 kA comes from adiabatic scaling at fixed linear density, starting from the 50 kA ZaP parameters, with $Y_n\propto I^{11}$. The poster's sample reactor point is $I_p=2$ MA, $T=32$ keV, $a=120\,\mu$m, $L=75$ cm, $P_f=3.1$ TW and $Q=29$ [M, https://conferences.iaea.org/event/214/contributions/17405/attachments/10483/15006/iaea2020_shumlak_poster_P4-952.pdf].
  - From the Bennett relation $Nk(T_e+T_i)=\mu_0I^2/8\pi$, that point implies $N=1.95\times10^{19}\,\mathrm{m^{-1}}$. A flat profile then reproduces $P_f=3.12$ TW [N], so the poster is self-consistent.
  - Read as $Q=P_f\tau/W_{th}$, $Q=29$ implies $\tau\approx2.1\,\mu$s [N]. The definition of Q is not stated on the poster.
- **FuZE yields.** At 370 kA FuZE gave $4\times10^7$ n with "**100% deuterium gas injection**". The earlier 200 kA shots used "80% helium and 20% deuterium by gas valve puff pressure". The mean current over the 433-discharge set was 336 kA [M, https://arxiv.org/pdf/2408.05171].
  - The PRL gives $1.25\times10^5$ n at about 200 kA with 20% D and 80% **H** [M, https://arxiv.org/abs/1806.05894v4]. The two papers name different diluents.
  - Correcting the 200 kA point to pure D (yield $\propto f_D^2$, so $\times25$) gives an exponent of **4.14** between 200 and 370 kA, or **4.91** if the 336 kA mean is used [N]. The proposer's raw $I^{9.4}$ treats a 20%-D shot as a pure-D shot. The source text removes the "ambiguity".
  - Caveat: the bias voltage also changed (−6 kV to −25 kV), so even 4.1 to 4.9 is not a clean single-device exponent.
- **The FST 2024 paper.** Shumlak, Meier and Levitt's analysis includes the power needed to drive the flow and the advection losses. Because the flow is driven externally, the pinch cannot ignite. The page says nothing about energy recovery [M, https://www.ans.org/pubs/journals/fst/article-54919/].
- **Polarization physics.** For D-T with vector polarization $P_D^V$ and $P_T$ the total rate multiplier is $1+\tfrac12P_D^VP_T$. When both spins are parallel to B the angular factor is $W(\theta)=\tfrac94\sin^2\theta$, and the rate is 1.5 times unpolarized [M, Sandorfi et al., https://arxiv.org/abs/1703.06165].
  - **Both** species must be polarized. With $P_T=0$ there is no gain at all.
  - The same paper says the anisotropic alphas can excite Alfvén modes that shorten tritium depolarization times.
- **The polarized-D source.** It is **photodissociation of HBr and DI** [M, https://arxiv.org/abs/1807.08796]: density $\ge10^{19}\,\mathrm{cm^{-3}}$, lifetime about 10 ns, hyperfine beat about 3 ns for D. 1610.05089 was not opened, by the proposer or by me.
- **Depolarization times.** The Frontiers paper's "seconds to minutes" figures (e.g. minutes at 4 K) are **storage relaxation times of frozen pellets**, not depolarization times inside a plasma. The paper says in-plasma survival has never been measured, and names resonant waves at the nuclear precession frequency (D at $0.86\,\omega_{cD}$) as the main risk [M, https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2024.1355212/full].
- **Polarized-beam flux.** Stern-Gerlach atomic beam sources top out at a record $1.2\times10^{17}$ atoms/s (hydrogen, RHIC). "~$10^{17}$ at/sec is a real limit" [M, PoS PSTP2013 064, https://pos.sissa.it/182/064/pdf].
- **Prior art for polarized fuel in pulsed or magneto-inertial systems.** "The Benefits of Spin Polarization for Inertial and Magneto-Inertial Fusion Propulsion" covers it [M, abstract only, https://arxiv.org/abs/2108.01211v2]. Temporal et al., Nucl. Fusion 52 103011 (2012), studies polarized DT for ICF ignition [search result only, not opened]. So "nobody has paired it with a pulsed system" is too strong. The specific SFS-pinch pairing does look new.

### 1.2 Pinch power balance, redone

The model:
- Adiabatic Bennett compression at fixed line density N, with $T_e=T_i=T$, $T\propto I^2$ and $a\propto I^{-3/2}$.
- A flat profile, with $P_f'=(n/2)^2\langle\sigma v\rangle E_{DT}\pi a^2$ and $W'=\tfrac32NkT_{tot}=7.5\times10^{-8}I^2$ J/m.
- Two definitions of Q:
  - $Q_{10}=P_f'\tau/W'$ with $\tau=10\,\mu$s.
  - The **flow-through** gain $Q_{ft}=P_f'L/\dot E_{ex}$, where the exhaust (enthalpy plus Poynting flux) is $\dot E_{ex}=\tfrac52NkT_{tot}v_z+\tfrac{\mu_0I^2}{8\pi}v_z=1.75\times10^{-7}I^2v_z$ [N]. This takes $L=1$ m and the minimum stabilizing shear $v_z\approx0.1v_A$, with $v_A=\sqrt{2kT_{tot}/m_i}$.

  $Q_{ft}$ is the gain that fits an externally driven flow-through pinch, and it is what the proposer's $Q_{eng}$ formula needs: the exhaust is recovered thermally, through the "+1" term.

Two line densities bracket the problem. Path A is FuZE-like, $N=2.83\times10^{18}$ (n = $10^{23}$, a = 3 mm). Path B is Shumlak's $N=1.95\times10^{19}$. All entries are [N].

| I (kA) | A: T (keV) | A: $Q_{10}$ | A: $Q_{ft}$ | B: T (keV) | B: $Q_{10}$ | B: $Q_{ft}$ | B: $a$ (mm), $B_a$ (T) |
|---|---|---|---|---|---|---|---|
| 370 | 7.6 | 0.065 | 0.026 | 1.1 | 0.000 | 0.000 | 1.51, 49 |
| 600 | 19.9 | 0.86 | 0.21 | 2.9 | 0.09 | 0.06 | 0.73, 164 |
| 650 | 23.3 | 1.13 | 0.26 | 3.4 | 0.20 | 0.12 | 0.65, 201 |
| 800 | 35.3 | 1.99 | 0.37 | 5.1 | 1.17 | 0.57 | 0.47, 337 |
| 1000 | 55 | 2.93 | **0.43 (max)** | 8.0 | 6.1 | 2.37 | 0.34, 589 |
| 1500 | 124 | 3.93 | 0.39 | 18 | 55 | 14 | 0.19, 1620 |

What the table shows:
- The path-A row at 1500 kA (124 keV) lies outside the Bosch-Hale fit range, which ends at 100 keV, so treat it as indicative. On path B, bremsstrahlung is 12% of fusion power at 800 kA and 3.5% at 1 MA [N]. That is small, but it is not zero.
- **$Q\propto I^5$ is wrong in both directions.** On the low-N path, T overshoots the DT optimum. At fixed I and a, $Q\propto\langle\sigma v\rangle/T^2$, which peaks at 13.5 keV [N]. So $Q_{10}$ saturates near 4 and $Q_{ft}$ **never exceeds 0.43**. On the high-N path, Q rises as about $I^{7.4}$ near Q = 1.
- Neither path reproduces "Q = 1 at 600 kA" with a 10 µs dwell. Path B, which is Shumlak's own N, gives $Q_{10}=0.2$ at 650 kA. The poster's breakeven therefore needs a dwell of about 50 µs, or a different Q definition or profile [N].
- **The current needed** comes from the path-B flow-through solve [N]:

  | target | current |
  |---|---|
  | $Q_{ft}=1$ | 870 kA |
  | $Q_{ft}=2.65$ | 1.02 MA |
  | $Q_{ft}=5$ | 1.15 MA |

  The flow-limited transit time is 9 to 11 µs at L = 1 m, consistent with τ = 10 µs.
- **The proposer's own $Q_{eng}$ formula is mis-solved.** With $\eta_h=0.3$ and 80% of the uncoupled energy recovered, $Q_{eng}=1$ needs $Q_{sci}=2.65$, not 2.2 [N]. The other rows check out: 5.17, 7.20 and 1.78.
- **The 80% recovery is not physically available** for most of the energy. In a flow-through SFS pinch the delivered energy leaves as plasma exhaust into the end electrode, at $1.75\times10^{-7}I^2v_z$, about 7 to 18 GW at 710 kA [N]. That energy comes back only as heat. Only the circuit's stored inductive energy can be returned to the capacitors.
- **Coupling.** FuZE's thermal content at 370 kA is $W'\approx1.0\times10^4$ J/m, so about 5 kJ for a 0.5 m column, from a "100 kJ-class" bank [M bank / N ratio]. The instantaneous coupling is about 5%, so 0.15 is more defensible than 0.3.
- **The resulting $Q_{eng}$ at 1 MA** (path B, $Q_{ft}=2.37$), all [N]:

  | $\eta_h$ | recovery | $Q_{eng}$ |
  |---|---|---|
  | 0.3 | none | 0.42 |
  | 0.3 | 80% | 0.93 |
  | 0.15 | none | 0.21 |
  | 0.15 | 80% | 0.65 |

  Reaching $Q_{eng}>1$ needs about 1.15 MA with 80% recovery and $\eta_h\ge0.15$. That is unpolarized, and it is Zap's own path, a known variant.
- **The end electrode** at 710 kA takes 70 to 180 kJ per 10 µs pulse. Over 0.01 to 0.1 m² the heat-flux factor is 220 to 5800 MJ m⁻² s⁻¹ᐟ², against about 50 for tungsten melting [N]. That means a liquid-metal or sacrificial electrode.
- **Repetition rate.** One pulse makes only 0.02 to 0.06 MJ of fusion at 710 kA, so 100 MW of fusion needs 1.8 to 6 kHz [N].

  These are severe engineering problems, but they are Zap's problems, not new ones.

### 1.3 Kill attempts on the polarization add-on

1. **Halogen contamination (decisive).**
   - DI and HBr photolysis makes one I (Z = 53) or Br (Z = 35) atom per D atom. Iodine at 10 to 20 keV keeps about 45 electrons. Per fuel ion it then supplies about 46 electrons, so the fuel carries only about 2% of the Bennett pressure [N].
   - Taking $L_I\sim3\times10^{-32}$ to $3\times10^{-31}$ W m³ [N; I did not open a cooling-curve source, so treat this as an order of magnitude], $P_{rad}/P_{fus}\approx(330$ to $3700)\,f_I$ at 10 to 20 keV. With the electron multiplication, a DI-fuelled pinch radiates about $10^4$ times its fusion power. Breakeven on radiation alone needs $f_I\lesssim10^{-3}$ [N].
   - The polarized D lives about 10 ns at the cited density [M], which is far too short to separate it chemically or by mass.
2. **Tritium must be polarized too.** The cited source makes only D. With $P_T=0$, $E=1$ [M formula]. No polarized-T source at any useful flux is cited.
3. **Geometry.**
   - The pinch field is azimuthal and goes through zero on axis. A spin prepared along one fixed laboratory axis projects onto $\hat\theta$ as $\sin\phi$. Since both species project the same way, $E=1+\tfrac14P_DP_T$: 1.09 at $P=0.6$ and 1.25 at $P=1$ [N].
   - Ions crossing the axis see the field change faster than the D Larmor period. This non-adiabatic core is $r\lesssim0.2$ to 0.3 mm, or **11 to 28% of the pinch area** at 600 to 650 kA [N].
   - The gun's current sheet turns the field on in about 10 ns. At 1 T the D Larmor period is 153 ns, so the turn-on is sudden, not adiabatic [N].
4. **What polarization buys.** At $Q_{10}=2.2$ the current falls by:

   | path | $E=1.5$ | $E=1.18$ | $E=1.09$ |
   |---|---|---|---|
   | A | 16% | 7% | 4% |
   | B | 5% | 2% | 1% |

   All [N]. The proposer's 8% assumed $Q\propto I^5$.
5. **Fuel throughput.**
   - A flow-through pinch passes $Nv_z\approx6\times10^{23}$ to $1.5\times10^{24}$ ions/s while firing. At the kHz repetition needed for 100 MW, the average is $1.5\times10^{22}$ to $2\times10^{23}$ polarized atoms/s. That is **$10^5$ to $10^6$ times** the ABS limit of $10^{17}$/s [M limit / N ratio].
   - Frozen-spin pellets are the other source family. They are not gas puffs, and no production rate near this is cited.

**Verdict: killed.** The polarized-fuel part fails four ways, any one of which is enough: halogen co-fuel, no polarized T, flux short by $10^5$, and a gain of about 1 to 16% in current. Take polarization away and what remains is Zap's SFS pinch plus a recovery circuit. Its own ceiling is $Q_{eng}\approx0.4$ to 0.9 at 1 MA, with $Q_{eng}>1$ only at about 1.15 MA or more and optimistic coupling [N].

**The proposed bench test** (MEOP ³He plus a theta pinch) is a fine physics experiment: polarization survival through ionization. It does not test D or T, the azimuthal-field geometry, or a usable source, so it cannot rescue the concept.

---

## 2. SpinBottle: short, DC-driven centrifugal mirror

### 2.1 Sources

- **MCTrans++ reactor table** [M, https://arxiv.org/html/2304.01496v3]:
  - Inputs: $B_{max}=18$ T, $B_{min}=3$ T, $n_e=n_i=6\times10^{19}$, 5000 kV, 2a = 25 cm, L = 20 m, $Z_{eff}=3$.
  - Outputs: $T_i=45$ keV, $T_e=56$ keV, $P_{in}=20$ MW, $P_{thermal}=170$ MW, neutron rate $2.4\times10^{19}$/s, $\dot Q_\alpha=25$ MW, $\dot Q_{\parallel e}=19$ MW, kinetic energy 290 MJ, thermal energy 74 MJ, C = 23 µF, R = 1.3 MΩ, $\tau_\parallel=2.8$ s, $\nu^*=6.8\times10^{-5}$, $Q_{sci}=7.0$.
  - The arXiv v3 page names **no journal**, so the proposer's "JPP 2024" is unverified.
  - Parallel loss (Eq. 21) has no explicit L; L enters only through $\nu^*$.
- **CMFX** [M, https://arxiv.org/html/2505.23047v1]: $8.4\times10^6$ n/s at 65 kV. But $T_i=720$ eV and $nT\tau=1.9\times10^{17}$ are **inferred with MCTrans++/POPCON**, not measured directly. The proposal labels them [M] without saying so.
- **Mackie et al. 2026** [M, https://arxiv.org/abs/2603.10134]: $1.5\times10^7$ n/s at 70 kV. The 950 eV is again an interpretive inferred value.
- **MCX** (Maryland Centrifugal Experiment) already ran a small rotating mirror. Rotation stayed below the Alfvén speed, and was below the H critical-ionization velocity, though a strict CIV limit could not be established [M, Teodorescu et al., PoP 15, 042504 (2008), https://www.osti.gov/biblio/21120252]. Another source reports that MCX's "HR mode" exceeded the CIV by more than 2× [search snippet of the APS DPP 2005 abstract, not opened].
- **The angular claim is confirmed.** Parallel-polarized D-T gives $W=\tfrac94\sin^2\theta$ [M, 1703.06165]. The proposer's unverified claim is correct.

### 2.2 Power balance, redone

- **The reference point disagrees with itself.** The stored thermal energy of 74 MJ at the tabulated n, $T_i$ and $T_e$ implies a plasma volume of 51 m³ (an annulus at $R\approx1.6$ m). Using it [N]:

  | assumption | neutron rate | $P_{fus}$ |
  |---|---|---|
  | 100% fuel | $3.8\times10^{19}$/s | 108 MW |
  | 80% fuel | $2.45\times10^{19}$/s | 69 MW |

  The table's own neutron rate gives **68 MW**, its $\dot Q_\alpha=25$ MW gives **126 MW**, and $Q_{sci}=7$ gives **140 MW**. The range is $Q_{sci}=3.4$ to 7 [N]. With $Z_{eff}=3$ some fuel dilution is expected, which favours the lower end.
- **L-independence holds in 0-D.** Losses and fusion are both per particle, and $\nu^*\propto L$ only makes a short module more collisionless: about $1\times10^{-5}$ at 3 m. I accept the proposer's scaling argument [N].
- **Fixed loads break it.** The model is $Q_{eng}=\eta_{th}(1.08P_f+P_{in})/(P_{in}/0.9+0.05P_{th}+P_{fix})$, with $P_f$ per metre equal to 3.4 or 7 MW/m and $P_{in}$ equal to 1 MW/m [N]:

  | case | $P_{fix}$ | L = 2 m | 3 m | 4 m | 8 m | 20 m |
  |---|---|---|---|---|---|---|
  | $Q_{sci}=7$ | 0 | 2.67 | 2.67 | 2.67 | 2.67 | 2.67 |
  | $Q_{sci}=7$ | 3 MW | 1.23 | 1.50 | 1.68 | 2.07 | 2.39 |
  | $Q_{sci}=7$ | 10 MW | 0.55 | 0.74 | 0.91 | 1.35 | 1.92 |
  | $Q_{sci}=3.4$ | 3 MW | 0.69 | 0.85 | 0.96 | 1.18 | 1.38 |
  | $Q_{sci}=3.4$ | 10 MW | 0.30 | 0.41 | 0.50 | 0.76 | 1.10 |

  $P_{fix}$ covers cryogenics for two 18 to 30 T HTS throats, vacuum, HV supply standby, the tritium plant and controls. The 3 to 10 MW is my guess [N]. So the minimum plant is set by the fixed loads: about 4 to 8 m or more, not 2 to 4 m.
- **The voltage does not shrink with L.** $V\approx Mc_sB(2a)=4.96$ MV at the reference point [N], which matches the table's 5 MV. Voltage is set by M, $T_e$, B and a, not by L.
  - Vacuum surface flashover at 1 to 3 MV/m needs **1.7 to 5 m of insulator** for whatever holds the full voltage [N; I did not open a source for the flashover gradient].
  - The largest commercial DC system is the ±1100 kV Changji–Guquan line [M, https://www.enerdata.net/publications/daily-energy-news/state-grid-commissions-new-1100-kv-power-transmission-line-china.html]. 5 MV DC at 4 A (20 MW) is about 4.5 times that pole voltage.
  - The plasma stores 290 MJ of rotational energy, which equals $\tfrac12CV^2=288$ MJ [M/N]. An arc across the insulator releases it, about 43 MJ for a 3 m module.

  These fixed overheads work against a short module.
- **The polarized-neutron benefit is real but small.**
  - Fraction of neutrons reaching the two throats (r = 0.3 m, 0.5 m beyond the plasma end) [N]:

    | L | isotropic | fully polarized |
    |---|---|---|
    | 3 m | 2.3% | 0.20% |
    | 20 m | 0.41% | 0.03% |

    This helps throat-coil shielding.
  - It needs polarized D **and** T at $N_i/\tau_\parallel\approx1.1\times10^{21}$/s for the reference plant, or $1.6\times10^{20}$/s for a 3 m module [N]. That is 1600 to $10^4$ times the ABS limit [M].
  - It also needs survival over $\tau_\parallel=2.8$ s with recycling, and Sandorfi et al. flag recycling as a dilution path [M, 1703.06165].

  As specified, the add-on does not close.
- **$\eta_h=0.9$** for a DC-driven rotating plasma is reasonable for the plasma side: the plasma is a resistive and capacitive load. A 5 MV, 20 MW DC converter has never been built, though.

### 2.3 The garage bench (D-D)

The bench is 0.3 T, a = 4 cm, 2 to 3 kV [N]:
- The E×B speed is $1.7$ to $2.5\times10^5$ m/s.
- The D critical-ionization velocity is $\sqrt{2e\cdot13.6/m_D}=3.6\times10^4$ m/s, so the bench asks for **4.6 to 6.9 times CIV**.
- MCX stayed near or below CIV in normal operation (above). The bench will probably be clamped near CIV in the neutral-rich edge, reaching only about 14 eV of rotation energy per D, not the 0.3 to 0.65 keV the proposer quotes.
- With $T_e$ of 5 to 10 eV, $c_s\approx1.5$ to $2.2\times10^4$ m/s. Even at the CIV clamp, M is about 2, so an $e^{-cM^2}$ scan over M of 1 to 2 is still possible.
- The ion mean free path, 0.1 to 5 m, is comparable to L.

This is a fair student experiment, but it is not the "first small-device test": MCX and CMFX came first.

**Verdict: survives (weakly), known variant.**
- The concept is MCTrans++'s own design, cut shorter.
- Its $Q_{eng}$ ceiling at the reference physics is about 1.4 to 2.7 at long L, and about 0.4 to 1.5 for a 3 m module once fixed loads are counted [N].
- No physics kill was found. The 5 MV DC insulator and power supply is the dominant engineering limit, and it is independent of L.

---

## 3. Garage micro-pinch ladder (D-D only)

- **Measurement 1, the exponent, is already answered.** As in §1.1, the cited paper states the fuel mix. The exponent is 4.1 to 4.9, not 9.4 [M/N]. An exponent measured on a 5 cm gun would not carry over to FuZE's 20 cm, 1 m accelerator in any case.
- **Measurement 2, scale invariance at mm radius.** FuZE already ran at a = 3 mm [M, 1806.05894], and ZaP and ZaP-HD held 50 to 126 cm pinches stable from 1999 to 2015 [M, IAEA poster]. A 1 mm column at about 100 kA would add a data point, but it is weak.
- **Measurement 3, time-resolved isotropy.**
  - Anchored at $4\times10^7$ n at 370 kA, the yield at 100 kA is [N]:

    | exponent | yield (n/shot) |
    |---|---|
    | 4.1 | $1.9\times10^5$ |
    | 4.9 | $1.1\times10^5$ |
    | 9.4 | $1.8\times10^2$ |
    | 11 (Shumlak's adiabatic law) | 22 |

  - A 5×5 cm scintillator at 1 m with 15% efficiency records 0.006 to 6 counts per shot [N].
  - A 3σ bound on a 20 to 50 keV centroid shift (about a 5 keV beam at 42°/120°) needs about 80 to 500 counts per detector time-integrated, and about 5 times that time-resolved [N]. That is $10^2$ to $10^3$ shots at the high-yield end, and impossible at the low end.
  - Matching the statistics of Zap's 433 discharges at $4\times10^7$ would take about $10^5$ garage shots [N].
  - The proposer's "tens of shots" holds only for a coarse time-integrated bound with close detectors and $Y\ge10^5$.
- **The bank** is plausible: 100 to 200 µF at 12 to 15 kV is 11 to 14 kJ, with a short-circuit peak of 470 to 540 kA into 100 nH [N]. So 60 to 150 kA into a gun is fine. The D-D dose at $10^5$ n/shot is trivial.
- **Prior art.** This is a scaled-down ZaP or FuZE, a known variant.

**Verdict: survives as a demonstrator.** The device is safe and buildable. Its stated reason to exist, settling 4.1 against 9.4, is void, and its isotropy goal depends on a yield that is uncertain by four orders of magnitude. Its value is training and a check of the low-current SFS lifetime, not new physics.

---

## 4. Citation problems found

1. **The 600 kA design point.** The IAEA poster is accessible and says **650 kA**, from Shumlak's fixed-N adiabatic model. The proposal says 600 kA and calls the source unreachable.
2. **arXiv 2408.05171.** It explicitly gives 100% D at 370 kA and 20% D (80% He) at 200 kA, so the "ambiguity" is a misreading. It also gives He as the diluent where the PRL 1806.05894 gives H, a conflict the proposal does not mention.
3. **arXiv 1807.08796.** The polarized D comes from **DI and HBr** photolysis, so a halogen atom comes with every D. The proposal leaves this out, and it is the decisive problem. 1610.05089 was not opened.
4. **The Frontiers 2024 paper.** "Seconds to minutes" are pellet storage relaxation times, not in-plasma depolarization times. The paper says in-plasma survival is unmeasured.
5. **APS DPP 2025 FuZE-Q "> $10^{10}$ n".** The page is truncated and shows no number, so the claim should be [unverified], not [M].
6. **"JPP 2024" for MCTrans++.** The arXiv v3 page gives no journal reference. The quoted $Q_{sci}=7$ also disagrees with the same table's neutron rate (68 MW).
7. **CMFX $T_i=720$ eV and $nT\tau$, and $T_i=950$ eV in 2603.10134.** These are model-inferred, not measured.
8. **The sin²θ claim** was marked unverified by the proposer. It is correct [1703.06165].
9. **"Nobody has paired polarized fuel with a pulsed system."** Polarized DT for ICF and magneto-inertial fusion is studied in Temporal 2012 (not opened) and arXiv 2108.01211 (abstract opened).
10. **"Helion-style recovery"** is uncited, and the cited Shumlak FST paper does not discuss recovery.
11. **"First small-device test of $e^{-cM^2}$".** MCX (Teodorescu et al. 2008) and CMFX came first.

## 5. Sources opened by the critic

- https://conferences.iaea.org/event/214/contributions/17405/attachments/10483/15006/iaea2020_shumlak_poster_P4-952.pdf
- https://arxiv.org/pdf/2408.05171
- https://arxiv.org/abs/1806.05894v4
- https://www.ans.org/pubs/journals/fst/article-54919/
- https://www.ans.org/news/article-8636/zap-reaches-doe-milestones-for-plasma-pressure-and-stability/
- https://arxiv.org/abs/1703.06165 (Sandorfi et al., polarized D-T angular distribution and depolarization)
- https://arxiv.org/abs/1807.08796
- https://arxiv.org/html/2502.15941v1
- https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2024.1355212/full
- https://pos.sissa.it/182/064/pdf (ABS intensity limit)
- https://arxiv.org/abs/2108.01211v2 (abstract only)
- https://arxiv.org/html/2304.01496v3
- https://arxiv.org/html/2505.23047v1
- https://arxiv.org/abs/2603.10134
- https://www.osti.gov/biblio/21120252 (MCX velocity limits)
- https://www.enerdata.net/publications/daily-energy-news/state-grid-commissions-new-1100-kv-power-transmission-line-china.html
