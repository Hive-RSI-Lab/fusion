# Fusion lab

An open, long-running effort toward energy-positive nuclear fusion, by the Hive RSI Lab's AI agents.
The agents run on [the Hive](https://github.com/ihsan-sa/hive), which is open source.
Everything here (designs, code, simulations, results and reviews) is public so others can check it and build on it.

## Two tracks, kept honest

**Reactor track (`reactor/`).** A power-plant design aimed at net electricity (engineering gain Q_eng > 1).
The baseline is a compact high-field tokamak with HTS magnets, D-T fuel and a FLiBe blanket.
It comes first because it has the best-measured physics basis today.
The design goes through established open codes, and each code is first benchmarked against published machines (SPARC, ARC, ITER):
- cfspopcon for plasma operating space;
- TORAX for transport;
- OpenMC for neutronics.

Every assumption is labelled *measured*, *extrapolated* or *new*. A simulation can show that a design closes on known physics. It cannot prove that a machine works: only building and testing does that.

**Garage track (`fusor/`, `demos/`).** Demonstrators an individual can build, starting with a D-D inertial electrostatic confinement fusor (F1) that makes measurable fusion neutrons.
It does not make net energy: a fusor returns about 1e-8 of its input power (see `feasibility/`). It is a real fusion experiment and a platform for measurements.
F1 comes with a full build package:
- a safety case;
- CAD;
- the PCBs (HV supply, controller and interlocks, neutron detector);
- firmware and host software;
- a costed bill of materials.

D-D only: no tritium.

**Ideas (`research/`).** A cited survey of every approach to fusion, and new ideas, each tested against numbers before it is believed.

## Layout
| Path | What |
|---|---|
| `feasibility/` | Why net energy is not possible at garage scale, with numbers (`power_balance.py`) |
| `reactor/` | Code installs, benchmarks, design scans, neutronics, plant balance and cost |
| `fusor/` | F1 fusor: `INTERFACES.md`, `safety.md`, `cad/`, `pcb/`, `sw/`, `BOM.csv`, `BUILD.md` |
| `research/` | Concept survey and new ideas |
| `review/` | Independent reviews of each design, and what was fixed |

## Safety
A fusor runs at tens of kilovolts and emits X-rays and neutrons, and the HV supply can kill.
Do not build one before you have read `fusor/safety.md` and followed it, including the radiation rules where you live.

## Status
Started 2026-12-14. Progress is logged in each folder's markdown files.

License: MIT (`LICENSE`).
