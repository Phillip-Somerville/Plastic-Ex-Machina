#!/bin/bash
# Registered Arm A run. Stage "train" or "score"; each between conservation checks against the baseline.
# Any discrepancy stops the run. Models go only to /home/claude/armA/models; nothing is written to any estate.
set -u
STAGE=$1; R=/home/claude/armA; HERE=$(cd "$(dirname "$0")" && pwd); PEM=$(cd "$HERE/../.." && pwd); mkdir -p "$R/models" "$R/results" "$R/conservation"
check() {
  python3 "$PEM/scripts/conservation_check.py" "$R/conservation/$1.json" --compare /home/claude/geometry/conservation/baseline.json \
    --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > "$R/conservation/$1.log" 2>&1
  if [ $? -ne 0 ]; then echo "STOP: conservation discrepancy ($1)"; exit 2; fi; echo "conservation $1: ok"
}
if [ "$STAGE" = train ]; then
  check before_training
  for s in 0 1; do
    [ -e "$R/models/sym_type_s${s}_n3000.safetensors" ] && { echo "STOP: model exists (seed $s); the run is once"; exit 3; }
    python3 "$HERE/train_armA.py" /home/claude/stageA/seq/data.npz "$R/models" --head sym --seed $s --steps 3000 > "$R/models/log_s$s.txt" 2>&1 || { echo "training failed (seed $s)"; exit 1; }
    chmod 444 "$R/models/sym_type_s${s}_n3000".*
  done
  check after_training
elif [ "$STAGE" = score ]; then
  [ -e "$R/results/armA_scores.json" ] && { echo "STOP: already scored; the run is once"; exit 3; }
  check before_scoring
  python3 "$HERE/score_armA.py" "$R/results" > "$R/results/run.log" 2>&1 || { echo "scoring failed"; exit 1; }
  check after_scoring
fi
