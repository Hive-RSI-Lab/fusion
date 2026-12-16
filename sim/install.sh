#!/usr/bin/env bash
# Rebuild the fusion sim lab's codes: bash sim/install.sh [cpu|env|warpx|athenak|all]
# Everything lands under .envs/ (gitignored). No root needed: the CUDA toolkit comes from conda-forge.
# Versions are pinned here and listed in sim/INSTALL.md; change them in one place.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
ENVS="$REPO/.envs"
ENV="$ENVS/simgpu"                 # conda env: CUDA 12.9 toolkit, gcc 14, python 3.12
SRC="$ENVS/simsrc"                 # source trees and build dirs
MM="$ENVS/mm/bin/micromamba"       # micromamba binary (any micromamba/conda works)
export MAMBA_ROOT_PREFIX="$ENVS/mm/root"

WARPX_TAG=26.12                    # https://github.com/BLAST-WarpX/warpx
WARPX_DIMS="${WARPX_DIMS:-RZ;3}"    # the GPU is worth it in RZ and 3-D; 1-D and 2-D decks run on the CPU env
ATHENAK_COMMIT=c5a0d7f9155a70149931bf0be5a4ffb673f2532a   # https://github.com/IAS-Astrophysics/athenak (2026-09-11, Kokkos 4.7.02 submodule)
CUDA_ARCH=12.0                     # RTX 5060 Ti = Blackwell sm_120
JOBS=${JOBS:-1}                    # one ptxas process for sm_120 was seen at 5 GB, so allow 5-6 GB per job

step_env() {
  if [ -x "$ENV/bin/python" ]; then
    echo "env exists: $ENV"
    # added after the first build: cupy lets PICMI callbacks write fields on the GPU
    "$ENV/bin/python" -c "import cupy" 2>/dev/null || { mm_boot; "$MM" install -y -p "$ENV" -c conda-forge 'cupy-core=14.2' cuda-nvrtc 'cuda-version=12.9'; }
    return
  fi
  mm_boot
  "$MM" create -y -p "$ENV" -c conda-forge python=3.12 'cuda-nvcc=12.9' 'cuda-version=12.9' \
    cuda-cudart-dev cuda-profiler-api libcurand-dev libcufft-dev libcusparse-dev libcublas-dev cuda-nvtx-dev 'gxx_linux-64=14' 'gcc_linux-64=14' \
    cmake ninja numpy scipy matplotlib h5py 'openpmd-api=*=nompi*' pip packaging pybind11 'cupy-core=14.2' cuda-nvrtc
}

envsetup() {
  # conda compiler activation without a shell hook
  export PATH="$ENV/bin:$PATH"
  export CC="$ENV/bin/x86_64-conda-linux-gnu-gcc" CXX="$ENV/bin/x86_64-conda-linux-gnu-g++"
  export CUDACXX="$ENV/bin/nvcc" CUDAHOSTCXX="$CXX" CUDA_HOME="$ENV" CUDA_PATH="$ENV"
  export CMAKE_PREFIX_PATH="$ENV" LD_LIBRARY_PATH="$ENV/lib:${LD_LIBRARY_PATH:-}"
}

mm_boot() {
  # micromamba is a single static binary; fetch it if no conda is around
  [ -x "$MM" ] && return
  mkdir -p "$ENVS/mm"
  curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "$ENVS/mm" bin/micromamba
}

step_cpu() {
  # CPU WarpX from conda-forge (no GPU, no compile): the fallback for every deck, and what the
  # validation numbers in VALIDATION.md were first measured with.
  if [ -x "$ENVS/warpx/bin/python" ]; then
    echo "env exists: $ENVS/warpx"
  else
    mm_boot
    "$MM" create -y -p "$ENVS/warpx" -c conda-forge python=3.11 "warpx=$WARPX_TAG" numpy scipy matplotlib pytest
  fi
  # numba for the test-particle codes (runs/alpha_mirror)
  "$ENVS/warpx/bin/python" -c "import numba" 2>/dev/null || "$ENVS/warpx/bin/python" -m pip install "numba==0.68.1"
}

step_warpx() {
  envsetup; mkdir -p "$SRC"
  [ -d "$SRC/warpx" ] || git clone --branch "$WARPX_TAG" --depth 1 https://github.com/BLAST-WarpX/warpx.git "$SRC/warpx"
  cd "$SRC/warpx"
  cmake -S . -B build -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DWarpX_COMPUTE=CUDA -DAMReX_CUDA_ARCH="$CUDA_ARCH" \
    -DWarpX_DIMS="$WARPX_DIMS" -DWarpX_PYTHON=ON -DWarpX_MPI=OFF \
    -DWarpX_FFT=OFF -DWarpX_QED=OFF -DWarpX_OPENPMD=ON -DWarpX_openpmd_internal=OFF \
    -DWarpX_PRECISION=DOUBLE -DWarpX_PARTICLE_PRECISION=DOUBLE \
    -DPython_EXECUTABLE="$ENV/bin/python"
  cmake --build build -j "$JOBS" --target pip_install
  "$ENV/bin/python" -c "import pywarpx; print('pywarpx', pywarpx.__version__)"
}

step_athenak() {
  envsetup; mkdir -p "$SRC"
  [ -d "$SRC/athenak" ] || git clone --recursive https://github.com/IAS-Astrophysics/athenak.git "$SRC/athenak"
  cd "$SRC/athenak"; git checkout -q "$ATHENAK_COMMIT"; git submodule update --init --recursive
  export NVCC_WRAPPER_DEFAULT_COMPILER="$CXX"
  # one build per problem generator: built-in tests (Orszag-Tang, linear waves, ...) and our own pgens
  for pg in built_in_pgens ${ATHENAK_PGENS:-}; do
    local b="build_${pg//\//_}"; b="${b%.cpp}"
    local extra=(); [ "$pg" = built_in_pgens ] || extra=(-DPROBLEM="$pg")
    cmake -S . -B "$b" -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_CXX_COMPILER="$SRC/athenak/kokkos/bin/nvcc_wrapper" \
      -DKokkos_ENABLE_CUDA=ON -DKokkos_ARCH_BLACKWELL120=ON -DKokkos_ENABLE_CUDA_LAMBDA=ON "${extra[@]}"
    cmake --build "$b" -j "$JOBS"
  done
  ls -l "$SRC"/athenak/build_*/src/athena
}

case "${1:-all}" in
  cpu) step_cpu ;;
  athenak) step_athenak ;;
  env) step_env ;;
  warpx) step_warpx ;;
  all) step_cpu; step_env; step_warpx; step_athenak ;;
  *) echo "usage: $0 [cpu|env|warpx|athenak|all]"; exit 2 ;;
esac
