set -u; J=/home/claude/jbw; PEM=/home/claude/plastic-ex-machina; cd $PEM
FILES="/home/claude/estates/education-gen2/*.sqlite /home/claude/estates/exports/personal-2026-12-3*.pex /home/claude/estates/education-gen2/neural/sym_type_s0_n3000.safetensors benchmarks/stagecplus/fresh/fresh_phase2_sealed.jsonl"
python3 scripts/conservation_check.py $J/confirm_conservation_before.json --compare /home/claude/geometry/conservation/baseline.json --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > $J/confirm_conservation_before.log 2>&1; echo "conservation before: $?"
python3 experiments/live/check_seals.py estate/tests/adoption/seals_reference.json | head -c 12; echo
sha256sum $FILES > $J/confirm_files_before.txt
cd benchmarks/jabberwocky && python3 confirm.py /home/claude/jbw/run1 results/choices.json 5162958e10721795dcd2b75a1f3dfbb1df2fbf60b1b39aa00fc63d709afaead6 $J/confirm.json > $J/confirm.log 2> $J/confirm.err; echo "confirm exit $?"
cd $PEM; python3 scripts/conservation_check.py $J/confirm_conservation_after.json --compare /home/claude/geometry/conservation/baseline.json --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > $J/confirm_conservation_after.log 2>&1; echo "conservation after: $?"
python3 experiments/live/check_seals.py estate/tests/adoption/seals_reference.json | head -c 12; echo
sha256sum $FILES > $J/confirm_files_after.txt; cmp $J/confirm_files_before.txt $J/confirm_files_after.txt && echo "estate, checkpoint, generator and sealed files unchanged"
echo run done
