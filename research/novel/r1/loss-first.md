# Loss-first concepts, round 1 (key `loss-first`): INTERIM, unfinished

Status: interim. The run was cut short when the agent that started it was asked to hand back. Concepts 1 and 2 have their literature checked and rough numbers. Concept 3 only has a short framing. What is left is listed at the end.

Scratch: `$TMPDIR/a8917-nov-loss-first/quick.py` (Bosch-Hale D-He3 reactivity, NRL bremsstrahlung, Fetterman-Fisch energy ledger).

## Loss ledger: what causes each loss

| Loss | Scaling | Main cause | What would remove or recycle it |
|---|---|---|---|
| Bremsstrahlung | $P_{br}\propto Z_{eff} n_e^2 T_e^{1/2}$ | hot electrons | $T_e\ll T_i$ (hot-ion mode), low $Z$, degenerate electrons |
| Synchrotron | $\propto n_e T_e B^2 (1-R)^{1/2}$ (roughly) | hot electrons | high $\beta$, reflecting wall, **turn it into current drive** |
| Line radiation | impurities | electrons exciting ions | clean low-Z walls |
| Transport | electron heat channel (ETG/TEM) dominates in reactors | hot electrons | lower $T_e$, wall confinement |
| Charge exchange | depends on neutral density | edge neutrals | low recycling, no beams |
| End losses (open systems) | Pastukhov/centrifugal | ions scattering into the loss cone, electron heat | plugging, direct conversion |
| Alpha loss / alpha heating of electrons | $E_\alpha\gg E_{crit}$, so alphas heat electrons | fusion products | **alpha channeling** into waves, ions or the confining E field |
| Recirculating driver | current drive, rotation drive, NBI | the machine itself | bootstrap current, **self-driven** current or rotation |

Main finding (new): the hot electron carries four or five of the eight losses. Most of the concepts below either starve electrons of fusion-product energy or reuse what electrons radiate.

## Concept 1: Metasurface synchrotron ratchet (SyCD) for a high-$T_e$ advanced-fuel spherical tokamak

**Mechanism.** The first wall carries a blazed metagrating that reflects electron-cyclotron (synchrotron) radiation unevenly along the toroidal direction. When the plasma reabsorbs the reflected photons, it takes up their parallel momentum, which drives current (Fisch-Boozer). One wall removes two losses: synchrotron loss falls because the mean reflectivity $\sigma_0$ is high, and current-drive power falls because the uneven reflectivity $\Delta\sigma$ drives current with no recirculating power.

**Prior art.** Dawson & Kaw proposed this in 1982 (PRL 48, 1730) with a "fish-scale" wall. Their rough theory found enough current for steady state at $T_e\sim$30-50 keV. Fidone, Giruzzi & Granata (Fusion Sci. Technol. 39, 33 (2001)) reviewed it. They showed that the loss depends on $\sigma_0$, that the current-drive efficiency depends on $\Delta\sigma/(1-\sigma_0)$, and that both are hard to measure. I found no experiment and nothing published after 2001 (search on 2026-12-14).

**What is new.** (a) Since 2017, metagratings reach close to 100 % anomalous reflection into a single chosen diffraction order (Ra'di, Sounas, Alù, PRL 119, 067404 (2017); a PCB metagrating was demonstrated in arXiv:1809.01938). A fish-scale wall is a crude form of this. (b) The concept is aimed at D-He3 or catalyzed D-D at $T_e\ge 50$ keV, where synchrotron is the dominant loss and is therefore the biggest pool of photon power to reuse. (c) A bench measurement of $\Delta\sigma$ is now cheap.

**Power balance (rough, still to finish).** Current-drive power that would be displaced (new estimate): an advanced-fuel ST with $I_p=10$ MA and 70 % bootstrap needs $I_{CD}\approx 3$ MA. With $\gamma_{20}=n_{20}R I/P\approx 0.3$ A W$^{-1}$ m$^{-2}$, $n_{20}=1.5$ and $R=3$ m, that is $P_{CD}\approx 45$ MW. Synchrotron emission reabsorbed after wall reflection in D-He3 at $T_e\sim 70$ keV is expected to be about 100 MW (still to compute with the Albajar-Fidone formula; I could not fetch the PROCESS source to check it). So SyCD covers the current drive if the effective directionality $D=\Delta\sigma/(1-\sigma_0)$ times the ECCD efficiency gives $\gtrsim 0.45$ of the reabsorbed power's worth of $\gamma$. **Not yet done.**

**Biggest risk.** After many bounces the radiation field becomes more isotropic, and high-harmonic absorption is weak, so the real $D$ may be much smaller than one bounce suggests. A hot metagrating also has to survive the first-wall environment.

**First simulation.** A 1-D or 2-D radiation-transport code with reflection boundary conditions that depend on angle (Fredholm form, as Fidone et al. describe), coupled to a bounce-averaged Fokker-Planck solver such as CQL3D. A 0-D model of the ST in cfspopcon or PROCESS with the SyCD term added.

**First bench test (about CAD 6k, new estimate).** A 94 GHz Gunn source and detector with a 3D-printed, metallized blazed metagrating. Measure the reflectivity that depends on direction, $\sigma(\theta)$, and get $\Delta\sigma$. No plasma is needed. This can be done in a garage.

## Concept 2: Fusion dynamo, a centrifugal mirror whose confining electric field is powered by alpha channeling and whose end electrodes run as generators

**Mechanism.** In a supersonically rotating mirror, static coil ripple with high $n_\theta$ makes stationary waves that move alpha energy into the radial electric potential (alpha channeling). Fetterman & Fisch showed in simulation that this can sustain the rotation with no electrode drive (Phys. Plasmas 17, 042112 (2010)). The new step: when alpha-to-potential power is larger than viscous and end losses, the radial current reverses. The same end electrodes then work as a homopolar generator and deliver the surplus as DC at the confining voltage. Two losses go together: the recirculating rotation-drive power, and alpha heating of electrons (which drives electron end loss and bremsstrahlung). Alpha energy goes to the potential and the ions instead.

**Numbers from the literature (simulation results, Fetterman & Fisch 2010).** $B_0=2$ T, $E_0=88$ kV/cm, rotation energy 200 keV, $T_i=40$ keV, $T_e=12$ keV, $n_0=1.5\times10^{19}$ m$^{-3}$, mirror ratio 5, plasma 40 m long. 26 % of alphas are lost at once, 32 % are channeled within 1 s, and 42 % stay. Channeled alphas give 64 % of their energy (2.5 MeV) to the potential. On average each fusion adds 1.38 MeV to the potential against 1.0 MeV of creation cost, a net 0.38 MeV. Loss about 110 kW, net alpha power 150 kW, fusion power 9 MW, Q without channeling about 30.

**My check (new).** At 9 MW D-T the fusion rate is $3.19\times10^{18}$ s$^{-1}$. At 0.38 MeV each, that is 194 kW, not 150 kW. The gap needs to be reconciled. Either way the surplus is only about 1-2 % of fusion power, so in this unoptimized point the generator output is small. The gain is that recirculating power is close to zero, so $Q_{eng}$ is set by $\eta_{th}P_n$ against magnets and pumps only.

**Recent experiments.** CMFX (Maryland) sustained D-D neutron production of about $10^7$ n/s at up to 85 kV for hundreds of ms (APS DPP 2025 JO05.5). The fusion yield is absolutely calibrated (arXiv:2505.23047, Nucl. Fusion 66, 016010). Up to $1.5\times10^7$ n/s and $T_i\approx 950$ eV were modeled with MCTrans++ (arXiv:2603.10134). I found no published work on the rotating plasma as a homopolar generator, or on recovering energy through the electrodes. The closest is end-mirror direct conversion in the UMD centrifugal fusion-drive thesis and patent application.

**Biggest risk.** Stationary-wave channeling has never been demonstrated (Fetterman & Fisch say so). MHD stability at supersonic rotation, and the critical ionization velocity limit near the electrodes, are also open.

**First simulation.** A 0-D MCTrans++ model (the open Maryland centrifugal-mirror code) with an added alpha-to-potential source and a reversible electrode circuit. Then full-orbit test particles in the rippled field, extending Fetterman & Fisch.

**First bench test (garage, D-D, about CAD 15-25k, new estimate).** A small centrifugal mirror (water-cooled copper or permanent-magnet mirror, about 0.3 T, 10-20 kV bias, D$_2$). Measure (1) how much electrical energy comes back from the spinning plasma through a load when the bias supply is disconnected (regenerative braking), and (2) with a 10-20 keV ion beam standing in for alphas, whether a static high-$n_\theta$ ripple cuts the bias current. Neutron yield would be well below CMFX's, so neutrons are not the goal.

## Concept 3: Electron-starved hot-ion D-He3 / catalyzed D-D (framing only)

Bremsstrahlung and synchrotron both come from hot electrons, so lowering $T_e/T_i$ removes both at once. Bremsstrahlung against fusion power for 50:50 D-He3 at $n_e=10^{20}$ (new, `quick.py`; Bosch-Hale reactivity, NRL bremsstrahlung with relativistic correction):

| $T_i$ (keV) | $T_e/T_i=1$ | 0.5 | 0.3 |
|---|---|---|---|
| 50 | 0.38 | 0.25 | 0.19 |
| 70 | 0.24 | 0.16 | 0.12 |
| 100 | 0.19 | 0.12 | 0.09 |

(Entries are $P_{br}/P_{fus}$. Synchrotron, which scales more steeply with $T_e$, is not yet included.) The cost of low $T_e$ is ion-to-electron energy transfer $P_{ie}\propto n^2 (T_i-T_e)/T_e^{3/2}$. The 14.7 MeV proton has to be channeled to ions to pay for it. The proton carries 80 % of D-He3 fusion power, almost all of it into electrons. arXiv:2607.25313 (Appendix C) points to it as a channeling target. Prior work: Snyder et al. 1994 (fuel optimization with alpha power diverted to ions), Mitarai (ARIES slides, D-He3 with channeling, $f_i=0.8$, $T_i>98$ keV), and Ochs et al. 2022 for p-B11. Still to do: a two-temperature 0-D ignition solve over ($T_e/T_i$, channeled fraction $f_{ch}$, wall reflectivity), combined with Concept 1.

## Killed or parked by numbers (short)
- Pure-ion (non-neutral) plasma: no bremsstrahlung or synchrotron, but the Brillouin limit $n\le\varepsilon_0B^2/2m_i\approx5\times10^{17}$ m$^{-3}$ at 20 T gives about 40 W/m$^3$ of D-T fusion power (new). Parked.
- D$^+$/D$^-$ pair-ion plasma: no electron bremsstrahlung, but D$^-$ (electron affinity 0.75 eV) is stripped at once at keV energies. Killed.
- Direct conversion of synchrotron with THz rectennas at 12 T ($f_{ce}=336$ GHz, harmonics in the THz): rectenna efficiency at THz is far too low. Parked for low-field (about 1 T, 28 GHz) high-beta devices.

## Left to do
1. Concept 1: check the Albajar-Fidone synchrotron formula against a primary source, compute emitted, reabsorbed and lost power for a D-He3 ST, and get the effective $D$ needed. Read Dawson-Kaw for their efficiency numbers.
2. Concept 2: reconcile 150 kW against 194 kW, and size a D-T and a D-He3 point where the surplus as a share of fusion power is reactor-relevant ($B\sim 5$-8 T). Get the full $Q_{eng}$.
3. Concept 3: two-temperature 0-D ignition map in Python, including $P_{ie}$, synchrotron with reflection, and the channeled fraction.
4. Itemized bench-test costs.

## Sources (opened)
- Fidone, Giruzzi, Granata, FST 39 (2001) abstract: https://wx1.ans.org/pubs/journals/fst/a_149
- Dawson & Kaw 1982 (listed in search, not opened): https://www.doi.org/10.1103/PHYSREVLETT.48.1730
- Fetterman & Fisch, Phys. Plasmas 17, 042112 (2010): https://w3.pppl.gov/~fisch/fischpapers/2010/Fetterman.POP10.pdf
- CMFX fusion yield: https://arxiv.org/html/2505.23047v1 ; APS DPP 2025: https://meetings-archive.aps.org/dpp/2025/jo05/5/ ; MCTrans++ modeling: https://arxiv.org/html/2603.10134v1 (search summaries only, not yet opened in full)
- Metagratings: https://link.aps.org/accepted/10.1103/PhysRevLett.119.067404 ; https://arxiv.org/pdf/1809.01938 (search summaries only)
- D-He3 channeling: https://arxiv.org/pdf/2607.25313 ; https://aries.pppl.gov/LIB/MEETINGS/0501-USJ-PPS/Mitarai.pdf ; https://w3.pppl.gov/~fisch/fischpapers/1994/snyder_optimization94.pdf (search summaries only)
