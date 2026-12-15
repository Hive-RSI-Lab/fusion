#!/bin/sh
# One command reruns everything for the centrifugal-mirror track:
#   build MCTrans++ -> benchmark -> scans -> insulator -> CIV -> Q_eng ledger and verdict.
# Heavy steps go through the shared `heavy` queue when it exists (quick lane for steps < 5 min; the two
# review checks at the end use the normal lane with a 25 min cap). At most 4 cores per step (SCAN_PROCS).
set -eu
cd "$(dirname "$0")"
export H2_HEAVY_AUTO_NOTIFY=0
if command -v heavy >/dev/null 2>&1; then H="heavy --quick timeout 290"; HL="heavy timeout 1500"; else H="timeout 290"; HL="timeout 1500"; fi
export SCAN_PROCS="${SCAN_PROCS:-4}"

bash code/build_mctrans.sh
$H python3 code/benchmark.py
if [ "${1:-}" != "--no-scan" ]; then
  # baseline (bh_O): full grid in 8 parts; sensitivity variants: lighter grid, one call each
  for i in 0 1 2 3 4 5 6 7; do $H python3 code/scan.py --part=$i/8 bh_O; done
  python3 code/scan.py --merge bh_O
  for v in paper bh bh_C bh_Ar bh_O_pickup clean clean_pickup bh_O_Rmext \
           bh_Ar_pickup bh_Ar_rec bh_Ar_rec_pickup bh_O_rec clean_rec; do $H python3 code/scan.py $v; done
  # low-density extension (added after the review): baseline in 4 parts, variants one call each
  for i in 0 1 2 3; do $H python3 code/scan.py --part=$i/4 bh_O_low; done
  python3 code/scan.py --merge bh_O_low
  for v in paper bh bh_C bh_Ar bh_O_pickup clean clean_pickup bh_Ar_pickup bh_Ar_rec bh_Ar_rec_pickup bh_O_rec clean_rec; do
    $H python3 code/scan.py ${v}_low
  done
fi
python3 code/insulator.py
python3 code/civ.py
$H python3 code/ledger.py
# review check: is the pickup-heating Q_p drop between s 0.1 and 0.2 a solver branch? (needs the scans above)
$HL python3 code/pickup_jump.py
# review check: baseline Q_p ceiling on a finer density and width grid around its peak (s 0.02-0.12, 3 MV)
$HL python3 code/ceiling_fine.py
echo "done: see results/verdict.json"
