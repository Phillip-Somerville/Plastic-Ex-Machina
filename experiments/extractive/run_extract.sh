#!/bin/bash
# The registered run between two conservation checks against the baseline; any discrepancy stops it.
set -u
R=/home/claude/extract; HERE=$(cd "$(dirname "$0")" && pwd); PEM=$(cd "$HERE/../.." && pwd); mkdir -p "$R/results" "$R/conservation"
check() {
  python3 "$PEM/scripts/conservation_check.py" "$R/conservation/$1.json" --compare /home/claude/geometry/conservation/baseline.json \
    --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > "$R/conservation/$1.log" 2>&1
  if [ $? -ne 0 ]; then echo "STOP: conservation discrepancy ($1)"; exit 2; fi; echo "conservation $1: ok"
}
check before
cd "$HERE" && python3 extract.py "$R/results" > "$R/results/run.log" 2>&1 || { echo "run failed"; exit 1; }
check after
