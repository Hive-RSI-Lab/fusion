# Non-thermal and beam-driven fusion: loopholes in Rider's argument (lens `nonthermal`, round 1, PARTIAL)

Status: **partial, stopped early.** The parent agent asked for work to come back early. The numbers below are first-pass 0-D estimates. What is still left is listed at the end.
Scratch scripts: `$TMPDIR/a8917-nov-nonthermal/calc.py`, `mirror.py`.
Tags: [M] measured, [X] extrapolated, [N] new estimate by this agent.

## 0. Rider's argument and the loopholes, in numbers

Rider (MIT PhD 1995; Phys. Plasmas 4, 1039 (1997)) used Fokker-Planck calculations to find the minimum power that must be recycled to hold a plasma away from equilibrium. His result was that this recirculating power exceeds the fusion power for advanced fuels. A 2024 re-check for p-11B, using new cross-sections, confirms it (Liu et al., arXiv:2405.13260 [M, simulation]).

**Loophole A: electron-free stopping.** Take a beam on a target that has no electrons. The ratio of fusion energy made to beam energy lost to ion-ion Coulomb drag, per unit path, is
$R_{ii}=\dfrac{\sigma Q\, m_t v^2}{4\pi (e^2/4\pi\epsilon_0)^2\ln\Lambda}$
For D at 100-150 keV on a cold T target this gives $R_{ii}=5$-$12$ (with $\ln\Lambda=20$ and $10$) [N]. That matches Kishimoto's "factor 3-10" (arXiv:2601.09458; 2605.04104, 2026). With cold electrons present, R is about 0.01 [Kishimoto]. So the loophole is real only if the target has no electrons.
- **Kill by space charge [N]:** a magnetically held target with no electrons must be non-neutral, so its density cannot exceed the Brillouin limit $n_B=\epsilon_0B^2/2m_i$. For tritium that is $3.5\times10^{17}$ m$^{-3}$ at 20 T and $1.4\times10^{18}$ at 40 T. The radius is limited by the space-charge well $e\phi=m\Omega^2r^2/8$. At 40 T with a 1 MV well, fusion power is only about $2\times10^{-3}$ MW/m$^3$, about 1 W per metre of column. Kishimoto assumes $10^{18}$-$10^{20}$ m$^{-3}$ and does not treat space charge. **Verdict: electron-free beam-target is killed for steady state by Brillouin, by about 6 orders of magnitude in power density.** It stays useful as a physics bench test (see C3 below).

**Loophole B: spin polarization.** For D-T, $\sigma=\sigma_0(1+\tfrac12P_DP_T)$, so full polarization gives ×1.5. **Both D and T must be polarized** [N, Clebsch-Gordan count: with only one species polarized the averaged S=3/2 weight stays at 2/3]. Polarized pellets keep their polarization for minutes (LiD) to months (HD) (Baylor et al., Nucl. Fusion 2023, from the search abstract, not opened). Waves depolarize T only weakly. For D, Alfvenic and ion-ion-hybrid waves are the threat, with a Larmor frequency of 0.86 $\Omega_{cD}$. Relative wave amplitudes of $10^{-4}$ are harmless; $10^{-3}$ on resonance depolarizes D in a few hundred cyclotron periods (Cook et al., Nucl. Fusion 66, 056044 (2026); arXiv:2509.25506, opened). That paper does **not** treat magnetic mirrors or the AIC instability.

**Loophole C: alpha channeling.** Ochs & Fisch extend the 0-D balance for p-11B with channeling and direct conversion (arXiv:2310.18508; Ochs et al., PRE 2022, arXiv:2210.08076; from search abstracts, not opened). ENN reports beam-driven ion Bernstein waves putting energy into fast protons in p-11B in PIC simulations (arXiv:2603.02728, 2026, abstract opened, no numbers given). In a simple D-T mirror only 20% of fusion power is alphas, so channeling raises $Q_{plasma}$ by just 3-9% [N, table below].

**Loophole D: energy recovery.** Rider's heat goes to ions at 10-100 keV. Its Carnot limit is about 1, but only if it can be taken out directly, for example as mirror end loss through an expander and electrostatic collector. That is why mirrors are the natural home for this lens.

## C1. PolAC mirror: polarized-NBI D-T sloshing-ion mirror with perpendicular alphas and channeling
**Mechanism.**
1. A high-field HTS axisymmetric mirror (WHAM/Realta line) is fueled only by neutral beams of spin-polarized D and T.
2. The polarized atoms come from UV photodissociation of DI/DBr (Rakitzis method, not yet cited) into a high-field surface ionizer (B much greater than $B_c$(D)=11.7 mT, so nuclear spin decouples), then go through D$^-$ acceleration and a neutralizer.
3. The photon cost is small [N]: 40 A of D is $2.5\times10^{20}$ s$^{-1}$. At 4.7 eV per photon that is about 190 W of UV, or 2-20 kW at 1-10% ionizer yield.
4. Polarized D-T (spins along B) emits products roughly as $\sin^2\theta$ [to verify: Kulsrud 1982]. Alphas are then born mostly perpendicular to B.
5. The fraction of alphas born in the loss cone falls from 5.1% (isotropic) to 0.39% at $R_m=10$, and from 2.5% to 0.10% at $R_m=20$ [N]. That is 13-27 times fewer prompt alpha losses.
6. Waves launched outside the "D-NMR band" channel the perpendicular alphas into the sloshing ions.

**New risk found [N].** The deuteron NMR frequency is $0.857\,\Omega_{cD}$. The Alfven-ion-cyclotron (AIC) instability driven by sloshing ions sits at about 0.7-0.95 $\Omega_{ci}$ [range to cite: TMX/GAMMA-10]. So the standard mirror microinstability radiates left-hand waves right on the D spin resonance at the midplane. Separately, a mirror's B spans $B_0$ to $R_mB_0$. Any wave between $6.54B_0$ and $6.54R_mB_0$ MHz therefore crosses an NMR layer somewhere. **Design rule:** channeling waves must lie outside 6.54·[B_min, B_max] MHz, and AIC must be suppressed.

Landau-Zener spin flip per pass, with $v_\parallel=2\times10^6$ m/s and $dB/ds=5$ T/m:
- $B_1$ = 0.1 G: $6\times10^{-10}$ per pass, about $6\times10^{-4}$/s
- $B_1$ = 1 G: $6\times10^{-8}$ per pass, 0.06/s
- $B_1$ = 10 G: $6\times10^{-6}$ per pass, 6/s, which kills the polarization

T is safe ($f_L/f_c$ = 8.9).

**Power balance (0-D, `mirror.py`) [X/N].** Ion-ion Pastukhov-type $n\tau\approx10^{19}(E_b/100)^{1.5}\log_{10}R_m$ m$^{-3}$s [X, Post scaling, citation to add]. Beam-target $\langle\sigma v\rangle$ is taken at half the mono-energetic value. $Q_{pl}=n\tau\langle\sigma v\rangle E_f/4E_b$. $Q_{eng}$ uses 40% thermal conversion on neutron and blanket power, 60% direct conversion of end loss, and a 60% efficient NBI wall-plug.

| $R_m$ | $E_b$ keV | unpolarized $Q_{pl}$ | pol ×1.5 | pol + 50% channeling | $Q_{eng}$ (best) |
|---|---|---|---|---|---|
| 10 | 100 | 0.34 | 0.51 | 0.54 | 0.52 |
| 20 | 150 | 0.53 | 0.79 | 0.86 | 0.61 |

**Verdict.** A simple mirror cannot reach $Q_{eng}>1$ even with every loophole stacked. It needs about 3-4 times more $n\tau$, from electrostatic end plugs (a tandem or rotating mirror). Polarization is the biggest single lever (×1.5), and it is worth having only if the AIC/NMR clash is solved.

**First simulation.** A 0-D mirror balance with polarization and a channeling term (extend cfspopcon-style, or Realta-type 0-D). Then a Fokker-Planck/PIC calculation of the AIC spectrum and the $B_\perp(\omega=0.857\Omega_{cD})$ amplitude at WHAM parameters (WarpX hybrid-PIC, or Gkeyll).

**Bench test (garage, no fusion).**
- Polarize $^3$He by metastability-exchange optical pumping (1083 nm fiber laser) and put it into an RF-sustained magnetized discharge (0.1-0.3 T).
- Drive a left-hand antenna at the $^3$He NMR frequency, and measure $T_1$ by NMR as a function of $B_1$ and gradient. This tests the Landau-Zener model.
- About CAD 25k [N].

## C2. (Kept as a kill) Brillouin-limited electron-free beam target
See Loophole A. The killing number is $n_B(T,40\text{ T})=1.4\times10^{18}$ m$^{-3}$, giving about $10^{-3}$ MW/m$^3$. The gap to the claims is about $10^{6}$.

## C3. Garage D-D stopping-power test of the electron-free claim
**Mechanism.** A Penning-Malmberg trap holds a D$^+$ non-neutral column near Brillouin density. At 1 T, $n_B(D)=1.3\times10^{15}$ m$^{-3}$ [N]. A 20-50 keV D$^+$ beam passes through it along the axis. Measure the beam energy loss per pass with an electrostatic analyzer, and compare against a neutral D$_2$ gas target of the same areal density. The test checks the predicted factor of about 1000-2000 reduction in stopping. D-D neutrons will be too few to count; the stopping measurement is the result.

**Cost.** About CAD 40-60k [N], using a resistive or permanent-magnet 0.5-1 T solenoid and a surplus 50 kV supply.

**Power balance.** Not energy positive by design. The bench checks $R_{ii}$ only.

## Left to do
1. Open the primary sources and cite them: Rider 1995/1997, Baylor 2023, Ochs-Fisch 2310.18508, Kulsrud 1982 (the $\sin^2\theta$ angular law and the 1.5 factor), AIC frequencies in TMX/GAMMA-10/WHAM, Post's mirror $n\tau$, and Rakitzis polarized-D photodissociation.
2. Replace the mono-energetic beam $\langle\sigma v\rangle$ with a Fokker-Planck slowing-down distribution, and add a tandem/rotating-mirror $n\tau$ multiplier scan.
3. Develop a fourth concept on colliding beams with direct energy recovery, and make a full Rider-ratio table for D-3He and p-11B.

## Sources (opened)
- https://arxiv.org/abs/2405.13260 (Liu et al. 2024, Rider revisited for p-11B)
- https://arxiv.org/html/2601.09458v2 (Kishimoto 2026, electron-free target)
- https://arxiv.org/abs/2605.04104 (Kishimoto 2026, extended breakeven)
- https://arxiv.org/html/2509.25506v1 (Cook et al., D/T depolarization by waves; Nucl. Fusion 66 056044)
- https://arxiv.org/abs/2603.02728 (ENN 2026, beam-driven IBW in p-11B)

## Sources (seen in search results only, to open)
- https://dspace.mit.edu/handle/1721.1/11412 (Rider thesis)
- https://doaj.org/article/ddf928a2cdbf4e439da3a1165b29608e (Baylor et al. 2023)
- https://ar5iv.labs.arxiv.org/html/2310.18508 (Ochs & Fisch p-11B)
- https://arxiv.org/abs/2210.08076 (Ochs et al. 2022)
- https://arxiv.org/pdf/2504.09869 (spin-polarized D-3He revisited)
