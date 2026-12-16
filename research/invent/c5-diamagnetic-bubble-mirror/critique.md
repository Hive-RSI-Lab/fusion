# Critique: c5-diamagnetic-bubble-mirror (wall C5 refuter, round c1)

**Verdict: killed.** Corrected Q_eng **0.103** nominal (range **0.039 to 0.189**). Q_sci **3.52e-3** nominal
(6.8e-6 to 0.171). The proposer claimed Q_eng 0.199 (0.105 to 0.339) and Q_sci 1.34e-2 (4.74e-4 to 0.171).
D-T reference at the corrected nominal: Q_sci 0.35, Q_eng 0.108.

The published bubble lifetime formula, used as written, makes the bubble worse than a plain mirror at bench
size. At this scale the bubble's boundary layer is as wide as the plasma, so there is no bubble. Q_eng is in any
case set by recycling NBI power through the converter. With confinement 1000 times better than the proposer's
optimistic value, Q_eng is 0.177.

Run: `.envs/sys/bin/python research/invent/c5-diamagnetic-bubble-mirror/refute.py` (about 1 s). It imports
model.py unchanged and reproduces the proposer's 0.1054 / 0.1990 / 0.3387 before applying corrections.

## Flaws and their effect on Q_eng (nominal point, proposer 0.199)

| # | Flaw | Q_eng with this flaw alone corrected | Q_sci |
|---|---|---|---|
| F1 | Beklemishev lifetime formula as published | 0.2025 (floor artefact) | 7.1e-5 |
| F1/F2 | no bubble gain (layer ≥ plasma radius) | 0.2016 | 3.5e-3 |
| F3 | NBI shine-through | 0.169 | 1.34e-2 |
| F4 | NBI wall-plug efficiency 0.25 | 0.143 | 1.34e-2 |
| F5 | converter acts on ion share only | 0.166 | 1.34e-2 |
| all | corrected nominal | 0.103 | 3.5e-3 |

### F1. The lifetime formula is misquoted (main physics flaw)

Beklemishev 2016 (arXiv:1606.05454; Phys. Plasmas 23, 082506), Eq. 40, gives the bubble particle lifetime as
τ_n = √(2 τ⊥ τ_GDT). Here τ_GDT = L·R/(2 v) is the **gas-dynamic** escape time through the throat, not the
collisional mirror time. model.py puts τ_ii·log10 R (the collisional, Pastukhov-like mirror time) in the place of
τ_GDT [checked against the arXiv PDF].

At the nominal point:
- τ_GDT = 1.55 µs, the collisional mirror time is 0.112 s, and the proposer's classical-×10 τ⊥ is 1.40 s.
- The published formula gives τ = 2.09 ms. The plain mirror with radial loss in series gives 0.104 s, and the
  proposer's expression gives 0.396 s.
- The bubble beats the plain mirror only if τ⊥ > 4.0e3 s, which is 2884 times the proposer's value.

The ion mean free path is 2.6e5 m against L 0.8 m, so the plasma is deeply collisionless and the gas-dynamic
picture may itself be pessimistic. That kinetic-versus-gas-dynamic question is the decisive uncertainty below.
No published derivation gives the proposer's √(τ_mirror τ⊥) [checked: none in Beklemishev 2016].

The effect on Q_eng is nil (0.199 → 0.2025) because the nominal Q_eng sits on the NBI recycling floor. A lower τ
means more injected power is recycled. That the number rises when confinement drops 190 times shows the
headline is not measuring fusion.

### F2. At bench size there is no field-free core

Kotelnikov et al. (arXiv:2001.10894, abstract checked) find the bubble boundary layer is 6 to 8 ion Larmor radii,
computed in the vacuum field.

| Point | Layer width (6 to 8 ρ_i, vacuum B0) | Plasma radius a | layer / a |
|---|---|---|---|
| nominal | 13.7 to 18.3 cm | 15 cm | 0.91 to 1.22 |
| pessimistic | – | 10 cm | 1.42 to 1.89 |

The layer fills the plasma, so the β → 1 state is a high-β mirror with no confined field-free core. The
corrected nominal therefore uses no bubble gain (the "nobub" case: classical mirror time in series with radial
loss). Q_eng effect alone: 0.2016.

### F3. NBI shine-through

model.py absorbs all of the beam. The absorbed fraction is 1 − exp(−n σ_s l). Inputs:
- σ_s = 3e-20 m² (range 2 to 5e-20) for 100 keV D into a 50 keV plasma (Janev, Boley and Post 1989,
  Nucl. Fusion 29, 2125, UNVERIFIED) [extrapolated].
- Path l = 1.41 × diameter for 45° injection [invented].

Nominal f_abs 0.83 and pessimistic 0.48. The rest heats the beam dump. Q_eng alone: 0.169.

### F4. NBI wall-plug efficiency

To heat ions to 50 keV the beam needs about 100 keV D (50 keV/amu). The proposer quotes positive-ion figures at
20 to 50 keV. The D⁺ neutralisation efficiency falls steeply above about 40 keV/amu (gas-cell equilibrium
fraction, ITER Physics Basis 1999 ch. 6, UNVERIFIED) [extrapolated]. Nominal 0.25 (0.20 to 0.35) in place of
0.35 (0.25 to 0.50). Q_eng alone: 0.143.

### F5. The direct converter only takes the ion share

End-loss electrons carry about 2Te each and reach the end plate as heat, not as converted current. Ion share
f_ion = (Ti + (E_pair − 2)Te)/(Ti + E_pair·Te), with E_pair/Te = 7.0 / 7.0 / 5.0 taken from model.py's own end-loss
energy. Nominal f_ion 0.81. Q_eng alone: 0.166.

### Further problems not scored

- **Instabilities hidden by the 0-D model.**
  - An axisymmetric mirror at high β is flute-interchange unstable without end-plate biasing (vortex
    confinement) or kinetic stabilisation, as in GDT (UNVERIFIED).
  - NBI-driven sloshing ions with a loss-cone anisotropy drive DCLC and Alfvén ion-cyclotron modes.
  - Each of these sets an extra loss that the model leaves out.
- **Magnets.** The 12 to 25 T throat coils are HTS magnets in the class of a WHAM-type mirror (17 T), not a
  low-cost individual build [extrapolated].
- **Fusion-off floor.** Fusion never lifts Q_eng off the floor. With τ⊥ multiplied by 1e3 at the optimistic
  point, Q_sci 1.76 and Q_eng 0.177. At the proposer's optimistic point, 27 kW of D-D fusion against
  about 160 kW absorbed means the converter and thermal chain set the number.

## Corrected points

| Point | Lifetime case | τ (s) | f_abs | η_NBI | f_ion | P_fus (W) | Q_sci | Q_eng |
|---|---|---|---|---|---|---|---|---|
| low | Beklemishev as published | 3.0e-4 | 0.48 | 0.20 | 0.81 | 720 | 6.8e-6 | 0.039 |
| nominal | no bubble gain | 0.104 | 0.83 | 0.25 | 0.81 | 6570 | 3.5e-3 | 0.103 |
| high | proposer's claim kept | 3.15 | 0.97 | 0.35 | 0.76 | 26900 | 0.171 | 0.189 |
| D-T ref | no bubble gain | 0.104 | 0.83 | 0.25 | 0.81 | 6.5e5 | 0.35 | 0.108 |

## Decisive uncertainty

Is the cross-layer loss of a collisionless bench bubble gas-dynamic (Beklemishev Eq. 40) or kinetic and slower?
This sets whether a bubble helps at all, but not the label. Even an ideal bubble leaves Q_eng below 0.2, because
D-D fusion at this size is far below the injected power.

## Cheapest experiment

A desk re-analysis of published high-β NBI shots on GDT, and of the Novosibirsk device built to test diamagnetic
confinement (UNVERIFIED which shots are published). Plot measured τ_p against β and against the layer width in
units of ρ_i. If τ_p does not rise above the plain-mirror time once the layer is comparable to a, the bench bubble
is ruled out with no new hardware.

## Citations

- Checked in this critique: Beklemishev 2016, Eq. 40 (arXiv PDF); Kotelnikov et al. 2020 (arXiv abstract).
- UNVERIFIED: Janev et al. 1989 (beam stopping), ITER Physics Basis ch. 6 (neutralisation), GDT stabilisation.
