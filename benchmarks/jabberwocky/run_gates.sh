set -u; J=/home/claude/jbw; PEM=/home/claude/plastic-ex-machina; cd $PEM
python3 scripts/conservation_check.py $J/conservation_before.json --compare /home/claude/geometry/conservation/baseline.json --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > $J/conservation_before.log 2>&1; echo "E5 conservation before: $?"
python3 experiments/live/check_seals.py estate/tests/adoption/seals_reference.json | head -c 12; echo
sha256sum /home/claude/estates/education-gen2/*.sqlite /home/claude/estates/exports/personal-2026-12-3*.pex | cut -c1-16 > $J/files_before.txt
cd benchmarks/jabberwocky && python3 gates.py $J/gates-run1 $J/gates.json > $J/gates.log 2> $J/gates.err; echo "gates exit $?"; grep -E "PASS|FAIL|targets|construction|ALL" $J/gates.log | cut -c1-300
cd $PEM; python3 scripts/conservation_check.py $J/conservation_after.json --compare /home/claude/geometry/conservation/baseline.json --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > $J/conservation_after.log 2>&1; echo "E5 conservation after: $?"
python3 experiments/live/check_seals.py estate/tests/adoption/seals_reference.json | head -c 12; echo
sha256sum /home/claude/estates/education-gen2/*.sqlite /home/claude/estates/exports/personal-2026-12-3*.pex | cut -c1-16 > $J/files_after.txt; cmp $J/files_before.txt $J/files_after.txt && echo "estate and checkpoint files unchanged"
echo run done
