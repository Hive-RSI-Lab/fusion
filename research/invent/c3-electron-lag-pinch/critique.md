# Critique: c3-electron-lag-pinch (wall C3, refuter's report)

**Verdict: killed.** Corrected Q_eng is **0.024** at nominal, range **0.000 to 0.052**. Q_sci is **1.4e-5** at nominal, range 2e-8 to 3.7e-4. The fusion part of that Q_eng is **3.3e-7**. All the rest is the device's own driver losses run back through a heat engine. The proposer's label was already "fails" at 0.073. This critique shows the 0.073 is about 3x too high, and that even the most generous ledger needs Q_sci of 0.9 to 5. The device gets 1e-5 to 4e-4.

Reproduce from the repo root:
`.envs/sys/bin/python research/invent/c3-electron-lag-pinch/refute.py` (about 2 s). It imports the proposer's `model.py` and does not change it. Every number below is printed by that script.

## What the proposer claims

- A 1 cm radius D-D FRC is compressed by a theta-pinch at 10/15/25 T, faster than ions can pass heat to electrons.
- Ions are at 1/5/20 keV while electrons are at 0.2/0.6/2.5 keV, so bremsstrahlung stays low.
- Claimed Q_eng is 0.034 / **0.073** / 0.129 and Q_sci is 2e-8 / 1.4e-5 / 3.7e-4 (`model.py`, README table).
- The README states that every Q_eng equals its fusion-off floor, and the refute run confirms it (0.0728 against 0.0728).

## Flaws, each with its effect on Q_eng

### 1. The gross electric is entirely recycled driver heat, at a heat-engine efficiency the source temperature cannot give. Effect at nominal: 0.073 to 0.024.

- **What the proposer did.** `model.py` puts all unrecovered driver energy into heat (`driver_to_heat` 1.0) and runs it through an ORC at eta_th 0.10.
- **Where the heat really goes.** It lands in two places, and neither is hot.
  - The plasma energy (W_p) goes to the discharge-tube wall. Water there is at about 90 C at most if the tube is to survive 1 Hz of shots. [invented, generous]
  - The circuit losses go to cooling water that has to stay near 40 C, because film capacitors derate above about 70-85 C. The losses come from bank ESR, the spark-gap or solid-state switch, the single-turn coil and the charger. [extrapolated from film-capacitor datasheets]
- **What a small ORC can do with that heat.** It reaches about 0.35 of Carnot (Quoilin et al. 2013, Renew. Sust. Energy Rev. 22, 168, small-ORC survey) [extrapolated to 10 kW sources]. That gives:
  - eta 0.063 at 90 C;
  - eta 0.017 at 40 C.
- **The 0.10 is out of reach.** It needs a source at about 150 C, and nothing in the device runs that hot.
- **Corrected treatment.** Wall heat goes to the ORC at 0.063. Circuit heat goes to a chiller.
- **Result at nominal.** Gross is 0.61 kW against the proposer's 1.78 kW. Recirculating power is 25.4 kW against 24.5 kW.
- **This is a heat-recycling artifact.** Any Q_eng here is bounded by eta_driver x eta_engine = 0.9 x 0.063 = **0.057**, with no fusion in the bound. In the r1 sense it is not a fusion gain.

### 2. The chiller is sized for heat the ORC is also said to use (double counting). Effect: included in the 0.024.

- The README fixes the chiller at 2.0 kW for "about 6 kW of bank and coil heat" [invented].
- The same circuit heat is also fed to the ORC as eta_th x heat. One stream of joules cannot both be turned into electricity and be pumped out by a chiller.
- **Corrected chiller loads** at COP 3 (ASHRAE 90.1-2019 Table 6.8.1-3, air-cooled chiller minimum) [measured, standard]:

| Point | Circuit heat | Chiller power | Proposer's figure |
|---|---|---|---|
| Nominal | 10.1 kW | 3.4 kW | 2.0 kW |
| Pessimistic | 9.3 kW | 3.1 kW | 2.0 kW |
| Optimistic | 253 kW | 84 kW | 2.0 kW |

- At the optimistic point (10 Hz, 25 T) the fixed 2.0 kW is off by a factor of 42.

### 3. Corrected points

| Point | Proposer Q_eng | Corrected Q_eng | Fusion part of corrected Q_eng | Q_sci |
|---|---|---|---|---|
| Pessimistic | 0.0340 | **0.0144** | 2.8e-10 | 1.97e-8 |
| Nominal | 0.0728 | **0.0239** | 3.3e-7 | 1.38e-5 |
| Optimistic | 0.1291 | **0.0272** | 9.9e-6 | 3.66e-4 |

Range at nominal:

- **0.000.** No heat engine at all, which is how a bench pinch is actually run. Nobody puts an ORC on a 10 kW, 40-90 C stream.
- **0.0515.** Grants the proposer's eta 0.10 on the wall heat plus an ORC on the 40 C circuit heat.
- **0.045.** The optimistic point with a 150 C wall.

### 4. The temperature lag itself is optimistic. Effect on Q_eng: none, because Q_eng is already the fusion-off floor. Effect on Q_sci: it lowers it.

- **Adiabatic compression heats electrons too.** It acts on both species as T proportional to n^(2/3). Only shock and viscous heating favour ions.
- **Te/Ti = 0.12 at nominal is therefore an upper bound on the lag** [extrapolated]. It is not a measured state.
- **Helion source.** The quote "> 8 keV ions, 1 keV electrons" is accurately copied, but it is a company statement with no peer-reviewed profile data behind it [extrapolated].
- **C-2 source.** The figure "Ti ≈ 5.5 Te" is attributed to Binderbauer et al., PRL 105 (2010) 045003. The proposer marks it UNVERIFIED, and this refuter could not confirm the ratio in that paper. It stays [unverified].
- **Equal temperatures cost the proposer little.** In the proposer's own radiation-limited ceiling, Te = Ti gives Q_sci 1.65 at 200 keV. At 5 / 0.6 keV the ceiling is only 0.002. The lag does not move the device into a burning regime at any temperature the 15 T pinch reaches.

### 5. The confinement law is extrapolated far outside its data. Effect on Q_eng: none. Effect on Q_sci: an upside that does not matter.

- **The fit's range.** tau_E is Slough's FRC fit (cited in `model.py`). The fit spans separatrix radii of a few cm to 0.2 m and densities near 1e21 m^-3.
- **Where the proposer uses it.** At r_s 1 cm and n 7.5e22. Both are outside the data [extrapolated].
- **Giving the confinement 100x the fit:** f_tau 10 gives Q_sci 5.9e-5, and f_tau 100 gives Q_sci 3.0e-4. That is still four orders of magnitude short of the bar in flaw 6.

### 6. The bar, recomputed generously. This is the kill.

- **The setup.** Drop the heat engine entirely. Take zero balance of plant. Recover the plasma energy inductively at eta_x. Direct-convert all charged fusion products at eta_dc. Then Q_eng = 1 needs these values:

| eta_x | eta_dc | eta_form | Q_sci needed |
|---|---|---|---|
| 0.0 | 0.6 | 0.6 | 5.15 |
| 0.5 | 0.6 | 0.6 | 3.75 |
| 0.9 | 0.7 | 0.6 | 2.26 |
| 0.9 | 0.7 | 0.9 | **0.93** |

- **The proposer's bar is harsher.** It was 18.7, set with heat recycling at eta_th 0.1.
- **Even the most generous row cannot be met.** It needs perfect confinement at about 200 keV with Te = Ti (ceiling 1.65). A 1 cm, 15 T pinch reaches 5 keV and Q_sci 1.4e-5. The gap is a factor of **7e4** at nominal and **2.5e3** at the optimistic point.

### 7. Engineering limits that the 0-D model hides. Not quantified in Q_eng, and each makes things worse.

- **Coil stress.** Magnetic pressure on the single-turn coil is 40 / 90 / 249 MPa at 10 / 15 / 25 T. At 1 Hz that is 3.2e7 cycles per year (10x that at the optimistic 10 Hz).
  - Hard copper's fatigue strength near 1e8 cycles is about 100 MPa [extrapolated from handbook S-N data].
  - So 15 T is marginal and 25 T is far beyond copper. A reinforced or single-use coil adds cost and recirculating power that are not in the ledger.
- **Field energy recovery.** eta_rec 0.9 in a microsecond circuit is unmeasured at this scale. The proposer cites "up to 0.98 claimed" from company material [extrapolated]. Each 0.1 of eta_rec moves recirculating power by about 1.9 kW at nominal (0.1 x 17.2 kJ x 1 Hz / 0.9) and leaves Q_eng still at the floor.
- **FRC stability.** A 1 cm FRC has s-bar (separatrix radius over ion gyroradius) of order 1. That is the kinetic regime where tilt is stabilised, but rotational n=2 modes and losses during formation are uncharacterised at this size [extrapolated]. The 0-D model has no loss channel for them.

## Corrected nominal and range

**Q_eng = 0.024 (range 0.000 to 0.052)**, at Q_sci 1.4e-5 (range 2e-8 to 3.7e-4).

- Device size: 0.3 m.
- Fusion-attributable Q_eng: 3.3e-7.
- Verdict: **killed**.
- The kill needs no uncertain number. Even with ideal recovery and direct conversion, the bar of Q_sci 0.9 to 5 is 1e4 times what the pinch delivers, and above the radiation ceiling at any temperature the pinch can reach.

## Decisive uncertainty

There is no uncertainty that could reverse the verdict. For the record, the physics claim that remains open is this:

- Whether Te/Ti is about 0.1-0.2 during the burn, which is about one ion-electron equilibration time.
- Whether tau_E holds at r_s 1 cm and n ~1e23.

Both affect only Q_sci, and even 100x on tau_E leaves it at 3e-4.

## Cheapest experiment

Put Thomson scattering, for Te and Ti from the ion feature, on an existing small theta-pinch or FRC formation experiment at 1-3 T. Time-resolve it over the first microseconds, and run a neutron counter at the same time.

- If Te/Ti stays below 0.3 over one equilibration time, the lag is confirmed. It would still not change this device's Q_eng.
- On paper, a 0-D two-temperature model with shock heating split from adiabatic heating would answer the same question in an afternoon.

## Deep simulation

None, because the mechanism is killed.
