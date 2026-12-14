# Energy-positive fusion at personal scale: feasibility check (a8917, 2026-12-14)

Verdict: no design exists, at any budget an individual has, that gives net energy from fusion.
Run `python3 power_balance.py` for the numbers.

- A hobby fusor (40 kV, 10 mA, up to 1e7 neutrons/s) returns about 3e-8 of its input power.
- A tabletop magnetic bottle with Bohm transport would need plasma pressure 7 to 300,000 times
  its magnetic pressure to reach D-T ignition; stable machines run at under 0.1 of it.
- Confinement time grows with size squared and field, which is why the smallest machine
  designed for Q>1 (SPARC) has a 1.85 m major radius and 12.2 T superconducting magnets.
- Best result to date: NIF, 8.6 MJ from 2.08 MJ of laser light on target (gain 4.13, April 2025);
  the lasers draw hundreds of MJ from the wall, so it is not net at the plug either.

Closest real build: a D-D fusor that makes real, measurable fusion (neutrons), at net loss.
