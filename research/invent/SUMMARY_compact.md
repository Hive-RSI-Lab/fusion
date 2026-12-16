# Compact-device track, round c1 (all five walls)

Goal set by the lead: plant Q_eng > 1 at a size of about 1 m or less, Q_sci reported beside it, D-D or aneutronic fuel for anything meant to be built. Pipeline: `swarm_compact.js` (propose → refute → deep → check), common ledger `common/ledger.py`, bench balance of plant charged explicitly.

Run: workflow wf_28cc8b56-2e5, 9 agents, no errors, no safeguard flags. 13 mechanisms proposed, **13 killed at the refute stage**, so no deep or check stage ran. Each kill below is a result; the number is the refuter's corrected Q_eng (nominal, with its low–high range) and corrected Q_sci.

| Wall | Mechanism | Fuel, size | Q_eng proposer → corrected (range) | Q_sci corrected | Fatal number |
|---|---|---|---|---|---|
| c1 Rider relaxation | held resonant beam | D-He3, 0.6–1 m | 0.173 → 0.021 (0.003–0.036) | 0.053 | mirror coil set about 25 MW at 4 T; RF bucket cancels drag, not diffusion (leak 2–18×) |
| c1 | POPS breathing | D-D, 1 m | 2e-7 → 9e-17 | 3e-15 | E_z = 0 along B in a magnetised Penning well: no 3-D well, ions lost in one transit |
| c1 | velocity-matched alpha channeling | p-B11, 1 m | 0.127 → 0.034 (0.013–0.054) | 0.011 | dF/dv_par ≤ 0 for any isotropic alphas: they absorb the wave, never drive it |
| c2 grid/electrode | current-shielded grid | D-D, 0.2 m | 7e-6 → 6.5e-4 (recycled beam heat) | 4.5e-9 | 55 kA wire melts in 0.8 ms; pinch stress 382 MPa to 1.5 GPa |
| c2 | Kingdon counter-orbit | D-D, 0.3 m | 1.5e-7 → 2.2e-7 | 3.4e-9 | virial theorem fixes orbit energy at 0.128 Φ, not 0.4–0.6 Φ |
| c2 | Penning space-charge cap | D-D, 0.3 m | 0.0036 → 0.0036 (fusion part 1.9e-16) | 5.3e-14 | ion space charge eats the well; POPS gain capped at 3 |
| c3 small-size brems | electron-lag pinch | D-D | → 0.024 (0–0.052), fusion part 3.3e-7 | 1.4e-5 | ion-electron exchange about 100× brems; ORC source only 40–90 C |
| c3 | X-ray TPV shell (blanket on an assumed host) | D-D, 1 m | 0.436 → 0.112 (0.023–0.257) | 1 (assumed host) | filtered TPV takes 6–10 W/cm² net against 200 needed |
| c4 pulsed-power efficiency | twin-bank shuttle | D-D, 0.5 m | 0.061 → 0.035, fusion part 2e-10 | 6.2e-9 | column-build work 36 kJ/shot hidden by fixed-L circuit |
| c4 | adiabatic spring | D-D, 1 m | 0.038 → 0.014, fusion part 2e-8 | 1.5e-6 | reversible cycle capped at P_fus/P_brems 1.68 against 13–49 needed |
| c5 bench confinement | diamagnetic bubble mirror | D-D, 1 m | 0.199 → 0.103 (0.039–0.189) | 3.5e-3 | Beklemishev lifetime misquoted: as published it gives 2.1 ms |
| c5 | Li-wall high-field torus | D-D, 1 m | 0.043 → 0.036 (0.020–0.080) | 1.7e-3 | D-D radiation ceiling caps Q_sci at 0.29 even at H = 1e4 |
| c5 | catalysed D-D, classical β = 1 | cat. D-D, 1.9 m | 0.284 → 0.227 (0.118–0.481) | 4.7e-4 | holding β = 1 at 15 T needs about 8 GW of RMF |

## Lesson

Almost every nonzero Q_eng here is the ledger recycling the device's own driver heat through a small heat engine: a fusion-off floor of about η_th × η_driver. The fusion-attributable part of Q_eng is 1e-16 to 1e-2. A compact proposal should report Q_eng with fusion switched off next to Q_eng with it on; only the difference is evidence. Suggested ledger change (not made): print `Q_eng_fusion_off` and `Q_eng − Q_eng_fusion_off` for every concept.

At bench size the binding numbers are: D-D bremsstrahlung against fusion power (caps Q_sci near 0.3 even with perfect confinement), the energy cost of holding a field or a well (coil, RMF or grid power above fusion power by 10³ or more), and the low exergy of bench waste heat (η_th 0.02–0.06, not 0.10).

None of the 13 is a candidate. Speculative throughout; nothing here is a win.

Per-mechanism files: `c*-*/README.md`, `critique.md`, `refute.py`. Options the proposers set aside: `rejected/c1-compact.md` … `rejected/c5-compact.md`.
