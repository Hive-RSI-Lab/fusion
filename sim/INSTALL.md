# Sim lab: install

Everything installs under `.envs/` in the repo (gitignored) with no root: the CUDA toolkit and compilers
come from conda-forge, and only the NVIDIA driver comes from the system. Rebuild with

    bash sim/install.sh all        # or one step: cpu | env | warpx | athenak

The steps are idempotent (an existing env is kept; delete its folder to rebuild it). Put the build
through `heavy` on the tower: one `ptxas` process for sm_120 was seen at 5 GB, so the
default is one compile job at a time, and three at once got the build killed for memory:
`heavy timeout 21600 bash sim/install.sh warpx`. A stopped build carries on where it left off.

## Versions

| Piece | Version | Where it comes from |
|---|---|---|
| GPU | NVIDIA GeForce RTX 5060 Ti, 8 GB, Blackwell sm_120 | the tower |
| NVIDIA driver | 595.99.02 | system |
| micromamba | 2.10.0 | `micro.mamba.pm`, fetched by `install.sh` if missing |
| **CPU WarpX** (`.envs/warpx`) | WarpX 26.12 (conda-forge `warpx-26.12`, AMReX / pyAMReX 26.12, double precision, no MPI), Python 3.11.18, numpy 2.4.6, scipy 1.17.1, openPMD-api 0.17.1, pytest 9.2.0, numba 0.68.1 (pip, for the test-particle codes) | `install.sh cpu` |
| GPU toolchain (`.envs/simgpu`) | CUDA 12.9 (nvcc 12.9.86), gcc/g++ 14.4.0, Python 3.12.16, libcusparse-dev 12.5.10.65, libcublas-dev 12.9.2.10, cupy-core 14.2.0 (scipy 1.17.1 after it) | `install.sh env` |
| **GPU WarpX** (`.envs/simsrc/warpx`) | tag 26.12, commit a95aa20 (2026-12-03); dims RZ and 3 (set `WARPX_DIMS` for more; 1-D and 2-D decks run on the CPU env); CUDA, double precision, no MPI, no FFT, no QED, openPMD on | `install.sh warpx` (source build, pip-installs `pywarpx` into `simgpu`) |
| **AthenaK** (`.envs/simsrc/athenak`) | commit c5a0d7f9 (2026-09-11), Kokkos 4.7.02 submodule, CUDA, `Kokkos_ARCH_BLACKWELL120` | `install.sh athenak` |

The CPU WarpX env is the fallback for every WarpX deck and what the first validation numbers were
measured with. The GPU build is the same WarpX release built from source for sm_120.

## Notes from the build

- WarpX 26.12 needs the cuSPARSE and cuBLAS headers at configure time even with FFT off
  (`libcusparse-dev`, `libcublas-dev` in the env step). Without them the CMake configure fails.
- AMReX 26.12 includes `cuda_profiler_api.h`, which conda ships in its own package (`cuda-profiler-api`).
  Without it the GPU build stops early, in `AMReX_GpuDevice.cpp`. An env made before the
  package was added to the env step needs
  `micromamba install -p .envs/simgpu -c conda-forge cuda-profiler-api cuda-version=12.9`.
- AthenaK builds one binary per problem generator. `build_built_in_pgens` holds the built-in tests
  (Orszag-Tang, linear waves, shock tubes and more). Set `ATHENAK_PGENS="path/to/pgen.cpp"` to build
  our own generators next to it.
- The RZ hybrid-PIC decks write B_theta from Python, because the RZ build ignores parsed
  B_x/B_y initial fields (see `validation/bennett.py`).
- At run time, `sim/run.py` sets `LD_LIBRARY_PATH` to `.envs/simgpu/lib` so that `pywarpx` and AthenaK
  find the conda CUDA runtime.
- On the GPU build those Python field writes go through cupy. Without it the first GPU Bennett run stopped at
  start-up with `ModuleNotFoundError: No module named 'cupy'`. The env step now installs `cupy-core` 14.2 and
  `cuda-nvrtc` (an older env gets them on `install.sh env`). cupy finds the CUDA headers through
  `CONDA_PREFIX`, which `sim/run.py` sets to `.envs/simgpu` for GPU jobs; run by hand, set it yourself.

## Checking an install

    .envs/warpx/bin/python -c "import pywarpx; from pywarpx import picmi"
    .envs/simgpu/bin/python -c "import pywarpx"            # GPU build
    CONDA_PREFIX=$PWD/.envs/simgpu LD_LIBRARY_PATH=.envs/simgpu/lib \
        .envs/simgpu/bin/python -c "import cupy; print(float((cupy.arange(10.)**2).sum()))"   # 285.0
    python3 sim/run.py submit sim/validation/athenak/orszag_tang.athinput \
        mesh/nx1=128 mesh/nx2=128 meshblock/nx1=128 meshblock/nx2=128 --quick

Then run the validation tests (`sim/VALIDATION.md`):

    .envs/warpx/bin/python -m pytest sim/validation/test_validation.py            # fast checks, seconds
    SIMLAB_SLOW=1 heavy timeout 3600 .envs/warpx/bin/python -m pytest sim/validation/test_validation.py
