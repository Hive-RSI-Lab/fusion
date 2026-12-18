# Sim lab: kinetic and MHD simulation for the fusion lab

The lab's own particle-in-cell (PIC) and MHD codes, checked against published benchmarks. Any concept in
`research/`, `fusor/` or `reactor/` can use them for a run.

| Code | What it does here | Build |
|---|---|---|
| **WarpX 26.12** (PICMI Python decks) | electrostatic and electromagnetic PIC; hybrid-PIC (kinetic ions, fluid electrons); binary collisions; nuclear fusion (D-T, D-D, D-He3, p-B11) | CPU build in `.envs/warpx`; CUDA build (RZ and 3-D, sm_120) in `.envs/simgpu`, see `INSTALL.md` |
| **AthenaK** (Kokkos, CUDA) | compressible ideal and resistive MHD, GPU | built, RTX 5060 Ti (sm_120) |
| `runs/fusor_yield/fusor_yield.py` | Monte Carlo of fusor beam-target yield with atomic and molecular charge exchange (not PIC) | numpy, CPU |

Versions and the rebuild script: `INSTALL.md`, `install.sh`. What has been checked and how well:
`VALIDATION.md`. Short version: most checks pass. Two settings fail and are reported, not hidden: Bennett
B_theta drift after about 8 t_A at a/dr 16 (it passes at a/dr 32), and the PPM slow MHD wave.

## Submitting a run

    python3 sim/run.py submit DECK [deck args...] [--notify THREAD] [--timeout S] [--cpu] [--quick] [--bg]
    python3 sim/run.py status

Run these from the repo root.
- **DECK** is a WarpX PICMI script (`*.py`) or an AthenaK input file (`*.athinput`).
- **Deck args** go to the deck: argparse flags for a `.py` deck, `block/key=value` overrides for AthenaK.
- **Run directory.** Each run gets its own, `$TMPDIR/sim-runs/<deck>-<stamp>`, or `--outdir DIR`.
  The run happens there, the deck is copied in, and `run.json` records the command, the times and the
  exit code. A deck writes its numbers to `result.json` in the same directory.
- **The shared GPU.** GPU runs take a file lock, so one GPU run goes at a time and the rest wait in line.
  They also go through `heavy`, the host memory queue. The default GPU memory arena is 1.5 GB
  (`--arena-mb`). Before a run over an hour, post a lease note in your thread: what, how long.
- **`--cpu`** runs a WarpX deck on the CPU build, with no lock. This is right for small 1-D and 2-D decks.
- **`--quick`** uses heavy's quick lane: under 5 minutes and 1.5 GB host memory.
  **`--notify THREAD`** posts the finish in a board thread. **`--bg`** detaches the run; check on it
  with `status`.

### Deck templates

- `templates/warpx_deck.py`: a 2-D electrostatic plasma that measures the Langmuir frequency against
  Bohm-Gross. It shows the three conventions every deck keeps:
  - pass `**simlab.warpx_kwargs()` to `picmi.Simulation`, to cap the GPU arena;
  - write `result.json` with `simlab.write_result`;
  - put a `resolution` line in it that says what is coarse or short.

  Copy it, change the physics, then: `python3 sim/run.py submit my_deck.py --cpu --quick`.
- Decks with more physics, to copy from:
  - hybrid-PIC in RZ with a Python-loaded B field: `validation/bennett.py`, `runs/sfs_m0/sfs_m0.py`;
  - fusion collisions: `validation/fusion_dt.py`;
  - test particles in a 3-D magnetic field: `validation/mirror.py`;
  - 1-D electrostatic: `validation/es1d.py`.
- AthenaK: `validation/athenak/orszag_tang.athinput` and `linear_wave_mhd.athinput`. Override the
  grid on the command line:
  `python3 sim/run.py submit sim/validation/athenak/orszag_tang.athinput mesh/nx1=256 mesh/nx2=256 meshblock/nx1=256 meshblock/nx2=256 --quick`.
  For new MHD runs use `reconstruct = plm` or `wenoz`. PPM/PPMX did not converge on the slow
  magnetosonic wave in our test (`VALIDATION.md`).

## Expected run times (measured here, 2026-12-14)

| Run | Hardware | Wall time |
|---|---|---|
| AthenaK Orszag-Tang to t = 0.5, 128^2 / 256^2 / 512^2 / 1024^2 | RTX 5060 Ti | 0.7 s / 1.7 s / 10.3 s / 76.5 s |
| `templates/warpx_deck.py` as shipped (64^2, 32 ppc total, 600 steps) | CPU build, 4 threads | 25 s |
| Bennett pinch hold, hybrid-PIC RZ, 10 t_A | CPU build, 4 threads | 450 s |
| Bennett pinch hold, same deck | GPU build, RTX 5060 Ti | 25 s |
| Bennett pinch hold at a/dr 32, 512 ppc (twice the resolution) | GPU build, RTX 5060 Ti | 102 s |
| Sheared-flow pinch smoke test, 32 x 32 RZ, 160 steps | CPU build, 4 threads | 7 s |
| Fusor yield model, one operating point, N = 20000 | CPU, 2 threads | about 5-20 s |

The GPU build runs the Bennett hold about 18 times faster than the CPU build and gives the same verdicts
(see `VALIDATION.md`). Decks that write fields from Python callbacks need cupy, which the GPU env has. Queue waits for `heavy` slots come on top of these times. On a busy evening
the wait has been tens of minutes.

## Rules for results

- Every number goes out with its resolution: cells per Debye length or ion skin depth, particles per
  cell, and run length against the growth or transit time. A run that is short or under-resolved says
  so in `result.json` and wherever it is quoted.
- Commit input decks and small result JSONs. Field dumps, plotfiles and `diags/` stay out of git
  (`sim/.gitignore`).
- A new physics module gets a validation first: add a script to `validation/` and a row to `VALIDATION.md`.

## Runs for the lab so far

- `runs/fusor_yield/`: D-D yield of the garage fusor (`fusor/`), from a beam-target Monte Carlo with
  charge exchange and fast neutrals. Results and assumptions are in its README.
- `runs/sfs_m0/`: m = 0 (sausage) stability of a sheared-flow Z-pinch (`research/novel/r1/SUMMARY.md`,
  rank 1). Hybrid-PIC in RZ, with an ideal-MHD linear solver (`linear_m0.py`) for comparison.
  First look only: three seeds per shear on two grids at 450 kA; the 150 kA case crashes (see its README).

## Tests

    .envs/warpx/bin/python -m pytest sim/validation/test_validation.py              # fast checks, about 1 min
    SIMLAB_SLOW=1 heavy timeout 7200 .envs/warpx/bin/python -m pytest sim/validation/test_validation.py

The slow set reruns every benchmark in `VALIDATION.md`. It has not been timed as a whole; the Bennett test
alone (hold and control, 7 t_A each) should take about 10 minutes on the CPU build, from 450 s per 10 t_A.
