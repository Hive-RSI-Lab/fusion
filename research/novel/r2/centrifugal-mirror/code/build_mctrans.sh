#!/usr/bin/env bash
# Build MCTrans++ (pinned commit) twice: pristine upstream and the round-2 patched copy.
# Everything goes under <repo>/.envs/mctrans (gitignored). Idempotent.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../../.." && pwd)"
ENV="$REPO/.envs/mctrans"
COMMIT=32bcd2354f4a6592365ca37e51196d0a286bc162
MM="$REPO/.envs/mm/bin/micromamba"
if [ ! -x "$MM" ]; then  # static micromamba binary, no root needed
  mkdir -p "$REPO/.envs/mm"
  curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "$REPO/.envs/mm" bin/micromamba
fi

if [ ! -f "$ENV/include/toml.hpp" ] && [ ! -d "$ENV/include/toml11" ]; then
  "$MM" create -y -p "$ENV" -c conda-forge --override-channels "sundials>=6" netcdf-cxx4 boost-cpp toml11
fi

PATCH_SHA="$(sha256sum "$HERE/patch_mctrans.py" | cut -c1-64)"
build() {  # $1 dir, $2 patch?(0/1)
  local d="$ENV/$1"
  if [ -x "$d/MCTrans++" ]; then
    if [ "$2" = 0 ] || [ "$(cat "$d/.r2-patch.sha256" 2>/dev/null)" = "$PATCH_SHA" ]; then return; fi
    # patch script changed since this copy was built: apply the new sections (idempotent) and relink
    python3 "$HERE/patch_mctrans.py" "$d"
    (cd "$d" && make -j4 MCTrans++ >/dev/null)
    echo "$PATCH_SHA" > "$d/.r2-patch.sha256"
    return
  fi
  rm -rf "$d"
  git clone -q https://github.com/ianabel/MCTrans.git "$d"
  git -C "$d" checkout -q "$COMMIT"
  cat > "$d/Makefile.local" <<MK
SUNDIALS_DIR = $ENV
TOML11_DIR = $ENV/include
BOOST_DIR = $ENV/include
NETCDF_DIR = $ENV
MK
  if [ "$2" = 1 ]; then python3 "$HERE/patch_mctrans.py" "$d"; fi
  (cd "$d" && make -j4 MCTrans++ >/dev/null)
  if [ "$2" = 1 ]; then echo "$PATCH_SHA" > "$d/.r2-patch.sha256"; fi
}
build MCTrans-pristine 0
build MCTrans-r2 1
echo "built: $ENV/MCTrans-pristine/MCTrans++ $ENV/MCTrans-r2/MCTrans++"
