#!/bin/bash
# Registered live-ingestion run. Stage "ingest" (four experimental estates) or "score" (once), each between conservation
# and seal checks; any discrepancy stops the run. Nothing is written to any education generation or the designation.
set -u
STAGE=$1; R=/home/claude/live/run; HERE=$(cd "$(dirname "$0")" && pwd); PEM=$(cd "$HERE/../.." && pwd); L=/home/claude/live/lists; mkdir -p "$R/conservation"
check() {
  python3 "$PEM/scripts/conservation_check.py" "$R/conservation/$1.json" --compare /home/claude/geometry/conservation/baseline.json \
    --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > "$R/conservation/$1.log" 2>&1 || { echo "STOP: conservation discrepancy ($1)"; exit 2; }
  python3 "$HERE/check_seals.py" /home/claude/live/gates/seals_ref.json > "$R/conservation/$1.seals.json" || { echo "STOP: seal or designation changed ($1)"; exit 2; }
  echo "conservation and seals $1: ok"
}
if [ "$STAGE" = ingest ]; then
  check before_ingestion
  python3 "$HERE/ingest_live.py" "$R/I-rel" "$L/partI_test.json" "$R/I-rel.jsonl" --education-duplicates || exit 1
  python3 "$HERE/ingest_live.py" "$R/I-unrel" "$L/partI_unrel.json" "$R/I-unrel.jsonl" --education-duplicates || exit 1
  python3 "$HERE/ingest_live.py" "$R/II-rel" "$L/partII_rel.json" "$R/II-rel.jsonl" || exit 1
  python3 "$HERE/ingest_live.py" "$R/II-unrel" "$L/partII_unrel.json" "$R/II-unrel.jsonl" || exit 1
  for e in I-rel I-unrel II-rel II-unrel; do python3 -c "import sys; sys.path.insert(0, '$PEM/estate'); import estate_io as X, json; v = X.verify('$R/$e'); print('$e', json.dumps(dict(ok=v['ok'], units=v.get('units'), passages=v.get('passages'), postings_equal=v.get('postings_equal')))); sys.exit(0 if v['ok'] else 2)" >> "$R/estate_verify.txt" || { echo "STOP: experimental estate $e does not verify"; exit 2; }; done
  check after_ingestion
elif [ "$STAGE" = score ]; then
  [ -e "$R/results/live_scores.json" ] && { echo "STOP: already scored; the run is once"; exit 3; }
  check before_scoring; mkdir -p "$R/results"
  LIVE_SCRATCH=$R/_extract_scratch python3 "$HERE/score_live.py" "$R/results" "$R" > "$R/results/run.log" 2>&1 || { echo "scoring failed"; exit 1; }
  check after_scoring
fi
