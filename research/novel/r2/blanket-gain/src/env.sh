# sourced by run.sh: OpenMC env from the repo (see reactor/tools.md)
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
export PATH="$REPO/.envs/openmc/bin:$PATH"
export OPENMC_CROSS_SECTIONS="${OPENMC_CROSS_SECTIONS:-$REPO/.envs/nucdata/endfb-viii.0-hdf5/cross_sections.xml}"
export BG_SCRATCH="${BG_SCRATCH:-${TMPDIR:-/tmp}/a8917-r2-blanket-gain}"
export OMP_NUM_THREADS="${BG_THREADS:-4}"
PY="$REPO/.envs/openmc/bin/python"
