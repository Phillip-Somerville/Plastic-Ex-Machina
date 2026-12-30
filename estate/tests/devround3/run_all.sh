set -u
R=/home/claude/devE; PEM=/home/claude/plastic-ex-machina; cd $PEM
OPSHA0=$(sha256sum /home/claude/estates/OPERATIONAL.json | cut -c1-64)
python3 scripts/conservation_check.py $R/conservation_before.json --compare /home/claude/geometry/conservation/baseline.json --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > $R/conservation_before.log 2>&1; echo "conservation before: $?"
python3 experiments/live/check_seals.py /home/claude/accretion/seals_ref.json > $R/seals_before.json 2>&1; echo "seals before: $(head -c 14 $R/seals_before.json)"
cd $PEM/estate
python3 tests/eligibility_tests.py $R/elig $R/eligibility_tests.json > $R/elig.log 2>&1; echo "eligibility C0-C8: $(tail -1 $R/elig.log)"
python3 tests/eligibility_routes.py $R/elig/T $R/elig/K $R/eligibility_routes_substrate.json /home/claude/devB/sub-designation.json > $R/routes_sub.log 2>&1; echo "routes (substrate designation): $(grep all_pass $R/routes_sub.log)"
python3 tests/eligibility_routes.py $R/elig/T $R/elig/K $R/eligibility_routes_v01.json > $R/routes_v01.log 2>&1; echo "routes (Version 0.1 designation, informative): $(grep all_pass $R/routes_v01.log)"
python3 tests/adoption_tests.py $R/adopt $R/adoption_tests.json > $R/adopt.log 2>&1; echo "adoption G1-G5: $(python3 -c "import json;print(json.load(open('$R/adoption_tests.json'))['all_pass'])")"
PEM_AN_MODULE=anticipate_substrate python3 tests/anticipate_tests.py $R/a5-substrate $R/anticipate_substrate.json > $R/a5-substrate.log 2>&1; echo "stage 5 gates, substrate: $(tail -1 $R/a5-substrate.log)"
python3 tests/anticipate_tests.py $R/a5-v01 $R/anticipate_v01.json > $R/a5-v01.log 2>&1; echo "stage 5 gates, Version 0.1: $(tail -1 $R/a5-v01.log)"
python3 tests/substrate_tests.py $R/substrate $R/substrate_tests.json > $R/substrate.log 2>&1; echo "substrate S1-S8: $(tail -1 $R/substrate.log)"
python3 tests/derive_v2_tests.py $R/v2 $R/derive_v2_tests.json > $R/v2.log 2>&1; echo "v2 T1-T7: $(tail -1 $R/v2.log)"
mkdir -p $R/reg; for f in results_explore.json results_frozen_education_gen1.json results_migration.json results_recruit.json results_teach.json; do cp tests/$f $R/reg/$f.committed; done
python3 tests/estate_tests.py /home/claude/estates/education-gen2 /home/claude/stageA/nltk_data $R/reg/estate /home/claude/estates/education-gen2/neural/sym_type_s0_n3000 > $R/reg/estate.log 2>&1; echo "estate tests: $(tail -2 $R/reg/estate.log | tr '\n' ' ')"
python3 tests/migration_tests.py /home/claude/estates/education-gen1 /home/claude/estates/education-gen2 /home/claude/stageA/nltk_data $R/reg/migration /home/claude/armA/models/SEAL.json > $R/reg/migration.log 2>&1; echo "migration: $(tail -1 $R/reg/migration.log)"
for t in teach recruit explore; do python3 tests/${t}_tests.py /home/claude/stageA/nltk_data /home/claude/estates/education-gen2 $R/reg/$t > $R/reg/$t.log 2>&1; cp tests/results_$t.json $R/reg/results_$t.json; echo "$t: $(python3 -c "import json;print(json.load(open('$R/reg/results_$t.json')).get('all_pass'))")"; done
for f in results_explore.json results_frozen_education_gen1.json results_migration.json results_recruit.json results_teach.json; do cp $R/reg/$f.committed tests/$f; done
python3 $R/a8.py $R/a8 $R/a8_routes.json > $R/a8.log 2>&1; echo "A8 old vs corrected code: $(python3 -c "import json;print(json.load(open('$R/a8_routes.json'))['ok'])")"
cd $PEM; cp app/tests/results_ui.json $R/results_ui.committed.json
python3 -c "
import sys;sys.path.insert(0,'estate');import estate_io as X
for n in ('ui-sub','ui-op'): X.restore('/home/claude/estates/exports/personal-2026-12-31-humpty-dumpty.pex','$R/'+n)" > /dev/null 2>&1
for pair in "8331 ui-sub /home/claude/devB/sub-designation.json" "8332 ui-op /home/claude/estates/OPERATIONAL.json"; do set -- $pair
  PEM_DESIGNATION=$3 python3 app/server.py --education operational --personal $R/$2 --nltk /home/claude/stageA/nltk_data --port $1 > $R/$2.log 2>&1 & SP=$!
  for i in $(seq 1 240); do curl -s localhost:$1/api/status > /dev/null && break; sleep 1; done
  kill -0 $SP && ANTICIPATE=on python3 app/tests/ui_acceptance.py http://localhost:$1 $R/shots-$2 > $R/ui-$2.log 2>&1; cp app/tests/results_ui.json $R/results_ui_$2.json
  kill $SP; wait $SP 2>/dev/null
  echo "UI $2: $(python3 -c "import json;d=json.load(open('$R/results_ui_$2.json'));print(sum(1 for v in d.values() if v is True),'pass',[k for k,v in d.items() if v is False],'errors',d.get('page_errors'))")"
done
cp $R/results_ui.committed.json app/tests/results_ui.json
python3 scripts/conservation_check.py $R/conservation_after.json --compare /home/claude/geometry/conservation/baseline.json --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > $R/conservation_after.log 2>&1; echo "conservation after: $?"
python3 experiments/live/check_seals.py /home/claude/accretion/seals_ref.json > $R/seals_after.json 2>&1; echo "seals after: $(head -c 14 $R/seals_after.json)"
echo "designation unchanged: $([ "$OPSHA0" = "$(sha256sum /home/claude/estates/OPERATIONAL.json | cut -c1-64)" ] && echo yes || echo NO)"
sha256sum /home/claude/estates/exports/personal-2026-12-3*.pex | cut -c1-16
git -C $PEM status --short
echo run_all done
