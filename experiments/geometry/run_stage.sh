#!/bin/bash
# Run one registered stage between two conservation checks against the baseline. Any discrepancy stops everything.
# Usage: run_stage.sh STAGE   (g0 g1 g2 g3 g4 g5)
set -u
R=/home/claude/geometry; HERE=$(cd "$(dirname "$0")" && pwd); PEM=$(cd "$HERE/../.." && pwd); S=$1
check() {
  python3 "$PEM/scripts/conservation_check.py" "$R/conservation/$S-$1.json" --compare "$R/conservation/baseline.json" \
    --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > "$R/conservation/$S-$1.log" 2>&1
  if [ $? -ne 0 ]; then echo "STOP: conservation discrepancy $1 stage $S (see $R/conservation/$S-$1.log)"; exit 2; fi
  echo "conservation $1 $S: ok"
}
check before
cd "$HERE"
if [ "$S" = g5 ]; then python3 g5.py "$R/results" > "$R/results/$S.log" 2>&1; else G1_DIR="$R/results" G2_JSON="$R/results/g2.json" python3 stages.py "$S" "$R/results" > "$R/results/$S.log" 2>&1; fi
rc=$?; [ $rc -ne 0 ] && { echo "stage $S failed (exit $rc)"; exit 1; }
check after
