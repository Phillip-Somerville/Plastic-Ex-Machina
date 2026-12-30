#!/bin/bash
# Registered accretion run, once, between conservation and seal checks. Any discrepancy stops it.
set -u; R=/home/claude/accretion/run; HERE=$(cd "$(dirname "$0")" && pwd); PEM=$(cd "$HERE/../.." && pwd); mkdir -p /home/claude/accretion/conservation
[ -e "$R" ] && { echo "STOP: already run; the run is once"; exit 3; }
check() {
  python3 "$PEM/scripts/conservation_check.py" /home/claude/accretion/conservation/$1.json --compare /home/claude/geometry/conservation/baseline.json \
    --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > /home/claude/accretion/conservation/$1.log 2>&1 || { echo "STOP: conservation ($1)"; exit 2; }
  python3 "$PEM/experiments/live/check_seals.py" /home/claude/live/gates/seals_ref.json > /home/claude/accretion/conservation/$1.seals.json || { echo "STOP: seals or designation ($1)"; exit 2; }
  echo "conservation and seals $1: ok"
}
check before
python3 "$HERE/measure.py" /home/claude/accretion/material_288.json 1,10,25,50,100,150,200,250,288 "$R" --replay-at-end > /home/claude/accretion/run.log 2>&1 || { echo "measurement failed"; exit 1; }
python3 -c "import sys; sys.path.insert(0, '$PEM/estate'); import estate_io as X, json; v = X.verify('$R/estate'); print(json.dumps(dict(ok=v['ok'], passages=v['passages'], units=v['units'], postings_equal=v['postings_equal'])))" > /home/claude/accretion/estate_verify.json
check after
