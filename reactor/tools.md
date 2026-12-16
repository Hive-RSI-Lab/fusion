# Reactor toolchain (R0)

Every code the reactor track runs, which version, and how to rebuild it. All codes are open source and run on one workstation (20 cores, 30 GB; CPU only).

| Code | Version | Env | Used for |
|---|---|---|---|
| cfspopcon | 9.0.2 | `.envs/sys` | 0-D POPCON scans, operating points (`run_popcon.py`, `benchmark.py`) |
| radas | 2.0.3 | `.envs/sys` | atomic data (radiation) that cfspopcon reads |
| TORAX | 2.0.0 (JAX 0.12.1, CPU) | `.envs/sys` | 1-D transport, time-dependent (`torax/run_example.py`) |
| PROCESS | git `9536f7a` (ukaea/PROCESS) | `.envs/process` | systems code: whole-plant sizing and costing |
| OpenMC | 0.16.0 | `.envs/openmc` | neutronics: TBR, shielding, heating (`neutronics/`) |

Python 3.12, environments made with `uv`. Pinned package sets: `requirements-sys.txt`, `requirements-process.txt`.

## Rebuild

```
uv venv .envs/sys --python 3.12
uv pip install --python .envs/sys/bin/python -r reactor/requirements-sys.txt
```

**xarray must stay below 2026.12.** cfspopcon 9.0.2 breaks on the newer xarray (unit handling through pint-xarray). The freeze pins 2026.9.0.

**Atomic data.** cfspopcon reads radas output from `WORKING_DIR/radas_dir`. `run_popcon.py` runs cases from `.data/`, so build it there once:

```
cd .data && radas -d ./radas_dir -c <cfspopcon checkout>/radas_config.yaml
```

The data come from OpenADAS. They are not committed; `.data/` is in `.gitignore`.

**PROCESS** installs from git (`requirements-process.txt` names the commit). Its test case `large_tokamak` reproduces Q 10.9 and 400 MWe net. The fusion power solved is 2117 MW.

**OpenMC** is not on PyPI with its C++ core, so it comes from conda-forge through a local micromamba, not `uv`:

```
curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C .envs/mm bin/micromamba
.envs/mm/bin/micromamba create -p .envs/openmc -c conda-forge python=3.12 "openmc=0.16.0=dagmc_nompi*" pandas matplotlib
```

Nuclear data: ENDF/B-VIII.0 in OpenMC's HDF5 format, neutron and photon sublibraries, about 13 GB unpacked, from the official OpenMC data page (`https://anl.box.com/shared/static/uhbxlrx7hvxqw27psymfbhi7bx7s6u6a.xz`). Unpack it to `.envs/nucdata/` and point OpenMC at it:

```
export OPENMC_CROSS_SECTIONS=$PWD/.envs/nucdata/endfb-viii.0-hdf5/cross_sections.xml
export PATH=$PWD/.envs/openmc/bin:$PATH     # run_case.py calls the openmc binary
```

`neutronics/run_case.py` sets both itself if they are unset. The data are not committed (`.envs/` is in `.gitignore`).

## Running

- cfspopcon and PROCESS fit in the 1.5 GB quick lane: `heavy --quick ...`.
- TORAX (JAX) needs more than 1.5 GB, so it goes through plain `heavy timeout N ...`. On CPU, `basic_config` takes 5 s once JAX has compiled.
- `run_popcon.py --set KEY=VALUE` overrides any top-level `input.yaml` key.
- OpenMC runs through `heavy timeout N ...` with `--threads 18`. Memory is small (about 300 MB). The coupled n-γ ARC model runs at about 5,000 analog particles a second. `--particles` is per batch.
- Coil fluence comes from `neutronics/coil_fast.py`, not from the coupled run: neutrons only, stopped at 0.1 MeV, with radial weight windows. 50,000 histories reach ±18 % in about 30 s of transport. `neutronics/run_coil_fast.sh SCRATCH case ...` runs the benchmark and the named scan cases and skips finished ones. The coupled coil run (about 70 histories a second) is kept for coil heating only.
- **`openmc.model.Polygon` needs `merge_surfaces=True`.** Polygon splits a non-convex outline into convex pieces and builds a separate surface for each copy of a shared edge, with coefficients that differ at about 1e-14. Particles can then land in the wrong cell; in one case a layer's flux was 8 times too high and TBR 0.02 low. Build the geometry with `openmc.Geometry(..., merge_surfaces=True)`. The overlap check does not catch this.
- OpenMC cannot score photon heating with the track-length estimator; the heating tallies use the default (collision) estimator.
- Point specs support maximize/minimize, `nearest_to` and `interp_to`, the last pinning an exact (n, T).

## Known model limits

- The case inputs inherit the SPARC example's profile shape: `temperature_peaking` 2.5, density peaking offsets -0.1/-0.2. At a given volume average this overstates fusion power for flatter H-mode profiles; see `benchmark.md` and `results/peaking_scan.json`.
- Confinement is IPB98(y,2) × H. A 0-D code cannot predict H; it is an input.
