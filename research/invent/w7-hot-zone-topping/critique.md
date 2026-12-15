# Critique: w7-hot-zone-topping (refuter, W7, round r1)

**Verdict: killed.** Corrected Q_eng on ARC's cycle is **1.88 nominal, range 1.85 to 1.89**. The proposer claimed 1.91 (1.86 to 1.97) and already labelled the idea "fails".

The correction makes it worse, for three reasons:
- the nominal counts 33 MW of heat that its own layout keeps cold;
- it uses the wrong neutron-heat basis for ARC's Table 6;
- it assumes multi-foil gap insulation.

Stacked on the corrected sCO2 cycle, it adds -0.001 to +0.022. That is within the uncertainty of the cold cycle, and it buys a second turbine island plus an uncosted TBR loss.

All numbers come from `.envs/sys/bin/python research/invent/w7-hot-zone-topping/refute.py`, which imports the proposer's model.py unchanged and reproduces its 1.907.

## Citation checks (Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, read in full text)

- **Table 6 is confirmed.** It gives MCNP nuclear heating of inner VV 26, coolant channel 33, neutron multiplier 81, outer VV 18, shield 2.8 and TF 0.014 MW.
- **The layout (sec. 5.4.3)** is 1 cm W tiles, a 1 cm inner VV, a 2 cm FLiBe channel, then a "non-structural 1 cm beryllium neutron multiplier attached to the 3 cm thick outer vacuum vessel". The double-walled VV with the Be multiplier is what gives TBR >= 1.1 (sec. 5.3), and "TBR is extremely sensitive to the amount and type of material between the neutron source and the breeding blanket". The maximum Inconel VV temperature is 1030 K.
- **ARC's own P_th is 708 MW** (Table 1), so ARC's neutron heat is 708 - 105 - 38.6 = 564 MW (M = 1.344). The ledger uses M = 1.2, giving 503.9 MW.

## Flaws, each with its Q_eng effect (on ARC's 0.40 cold cycle)

| # | flaw | effect |
|---|---|---|
| 1 | **Double count.** The nominal g = (33 + 81)/503.9 includes the 33 MW FLiBe coolant channel. But the proposer's layout puts the hot zone between that channel and the tank, so the channel stays at 800 to 900 K. | g 0.226 -> 0.161 |
| 2 | **Wrong basis.** Table 6 MW are on ARC's 564 MW neutron heat, but they are divided by the ledger's 503.9 MW. The share is 81/564 = 0.144, and 0.175 even with the structural outer VV. | g -> 0.144 |
| 3 | **Gap emissivity.** The 0.10 nominal needs multi-foil shields at about 1150 K inside the neutron field [invented by the proposer]. Bare CVD-SiC (about 0.88) facing oxidised Ni alloy (about 0.70) gives eps_eff 0.64 [extrapolated, handbook ranges]. Taken here as 0.30 nominal (some low-emissivity treatment), 0.55 pessimistic and 0.10 optimistic. Conduction through supports, manifolds and penetrations adds 10 to 30 % [invented]. | leak 2.5 -> 8.9 MW |
| 4 | **Be at 1150 K.** Keeping the 81 MW means keeping the Be multiplier inside the hot zone. Be in blankets is normally held below about 920 K for swelling and tritium retention [extrapolated from HCPB practice, not re-read here]. Replacing Be with SiC/graphite cuts the deposit (about half, [invented]) and cuts TBR, which ARC needs at 1.1. That is the pessimistic case. | pessimistic g 0.072 |
| 5 | **Radial build.** Two insulating gaps, helium channels and a SiC pressure boundary push the FLiBe tank outward, lowering TBR. ARC calls TBR "extremely sensitive" to exactly this region. This is not costed in Q_eng and could make the concept infeasible on its own [qualitative]. | feasibility |
| 6 | **The optimistic case counts the outer VV as hot.** The outer VV is ARC's structural vacuum boundary (Inconel, at most 1030 K). Making it hot needs a new cold structural shell outside it, which is more material in the TBR-critical region. | optimistic only |
| 7 | **Leak-tightness.** SiC/SiC holding several-MPa helium at 1200 K under irradiation is an unsolved engineering limit, the same issue seen in gas-cooled fast-reactor cladding [extrapolated]. It is not in the ledger. | feasibility |

## Corrected ledger (refute.py)

| case | g | hot MW | leak MW | eta_mix | Q_eng on ARC (gain) | Q_eng on corrected sCO2 0.4583 (gain) |
|---|---|---|---|---|---|---|
| proposer nominal (check) | 0.226 | 114.0 | 2.5 | 0.4155 | 1.907 (+0.071) | 2.129 (+0.025) |
| pessimistic: SiC replaces Be, 1100 K, eps 0.55 | 0.072 | 36.2 | 10.0 | 0.4021 | **1.845** (+0.009) | 2.102 (-0.001) |
| **nominal: Be in the hot zone, 1200 K, eps 0.30** | 0.144 | 72.3 | 8.9 | 0.4088 | **1.876** (+0.040) | 2.118 (+0.014) |
| optimistic: Be + outer VV hot, eps 0.10 | 0.175 | 88.4 | 2.7 | 0.4125 | **1.893** (+0.057) | 2.126 (+0.022) |

To reach the bar on ARC's cycle, the hot zone needs g = 0.51 before leaks. The available share is 0.18 at most, short by a factor of 2.9. No case reaches 2.0 alone. On the corrected sCO2 cycle the gain is at most +0.02, which buys a second helium turbine island, a hot Be or SiC zone of unproven durability, and a TBR loss with no number on it.

## Decisive uncertainty

The neutron heat share that an insulated hot layer between the FLiBe channel and the tank can hold while TBR stays at 1.1 or more. Even the optimistic 0.175 is far below the 0.51 needed, so this uncertainty cannot rescue the concept. It only decides whether the gain is +0.01 or +0.06.

## Cheapest experiment

The proposer's own suggestion is the right one: an OpenMC run of the repo's FLiBe tokamak model (reactor/neutronics/tokamak.py) with the Be multiplier moved into, or replaced by, a 2 to 10 cm SiC/graphite layer behind two 1 cm vacuum gaps, tallying heat in the layer and TBR. About one CPU-day. A kill-reversal would need a heat share >= 0.5 with TBR >= 1.1. Table 6 already shows the whole front structure at 0.28 on ARC's basis.
