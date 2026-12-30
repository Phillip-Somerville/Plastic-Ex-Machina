set -u; F=/home/claude/devF; PEM=/home/claude/plastic-ex-machina; cd $PEM
python3 -c "
import sys;sys.path.insert(0,'estate');import estate_io as X
for n in ('srv','cli','ui'): X.restore('/home/claude/estates/exports/personal-2026-12-31-humpty-dumpty.pex','$F/'+n)" > /dev/null 2>&1
python3 app/server.py --education operational --personal $F/srv --nltk /home/claude/stageA/nltk_data --port 8341 > $F/srv.log 2>&1 & SP=$!
for i in $(seq 1 240); do curl -s localhost:8341/api/status > /dev/null && break; sleep 1; done
python3 - <<'P' > $F/server_check.json
import json, urllib.request, sys
sys.path.insert(0, '/home/claude/plastic-ex-machina/estate')
get = lambda p: json.loads(urllib.request.urlopen('http://localhost:8341' + p).read())
post = lambda p, d: json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:8341' + p, data=json.dumps(d).encode(), headers={'Content-Type': 'application/json'})).read())
st = get('/api/anticipate/status'); a = post('/api/anticipate', dict(context='A rath is a sort of green')); r = post('/api/converse', dict(mode='recall', text='toves wabe'))
print(json.dumps(dict(status_kind=st.get('kind'), status_state=st.get('state'), anticipate_kind=a.get('kind'), implementation=a.get('state', {}).get('implementation'),
  top=[(s['symbol'], round(s['probability'], 4)) for s in a.get('symbols', [])[:3]], machine_derived_excluded=a['provenance']['evidence']['machine_derived_excluded'],
  recall_results=len(r['results']), verify=get('/api/verify').get('ok')), indent=1))
P
kill $SP; wait $SP 2>/dev/null; echo "server: $(python3 -c "import json;d=json.load(open('$F/server_check.json'));print(d['anticipate_kind'],d['implementation'],d['verify'])")"
cd estate && PEM_EDUCATION=operational PEM_NLTK=/home/claude/stageA/nltk_data PEM_PERSONAL=$F/cli python3 pem.py anticipate "A rath is a sort of green" > $F/cli.json 2> $F/cli.err; echo "cli: $(python3 -c "import json;d=json.load(open('$F/cli.json'));print(d.get('kind'),d.get('state',{}).get('implementation'))" 2>&1)"
cd $PEM; cp app/tests/results_ui.json $F/results_ui.committed.json
python3 app/server.py --education operational --personal $F/ui --nltk /home/claude/stageA/nltk_data --port 8342 > $F/ui.log 2>&1 & SP=$!
for i in $(seq 1 240); do curl -s localhost:8342/api/status > /dev/null && break; sleep 1; done
ANTICIPATE=on python3 app/tests/ui_acceptance.py http://localhost:8342 $F/shots > $F/ui-run.log 2>&1; cp app/tests/results_ui.json $F/results_ui_operational.json; kill $SP; wait $SP 2>/dev/null
cp $F/results_ui.committed.json app/tests/results_ui.json
echo "UI: $(python3 -c "import json;d=json.load(open('$F/results_ui_operational.json'));print(sum(1 for v in d.values() if v is True),'pass',[k for k,v in d.items() if v is False],'errors',d.get('page_errors'))")"
cd estate && PEM_AN_MODULE=anticipate_substrate python3 tests/anticipate_tests.py $F/a5 $F/anticipate_post.json > $F/a5.log 2>&1; echo "stage 5 gates after adoption: $(tail -1 $F/a5.log)"
python3 tests/eligibility_tests.py $F/elig $F/eligibility_post.json > $F/elig.log 2>&1; echo "eligibility C0-C8 after adoption: $(tail -1 $F/elig.log)"
cd $PEM; python3 scripts/conservation_check.py $F/conservation_after.json --compare /home/claude/geometry/conservation/baseline.json --edu /home/claude/estates/education-gen1 --models /home/claude/estates/education-gen1/neural /home/claude/stageA/seq/runs > $F/conservation_after.log 2>&1; echo "conservation after: $?"
python3 experiments/live/check_seals.py > $F/seals_after.json; echo "seals after (generations): $(python3 -c "import json;d=json.load(open('$F/seals_after.json'));print(d['ok'], d['education-gen1']['seal_sha256'][:12], d['education-gen2']['seal_sha256'][:12], d['designation_sha256'][:12])")"
python3 -c "import json;a=json.load(open('/home/claude/accretion/seals_ref.json'));b=json.load(open('$F/seals_after.json'));print('generations equal to reference:', all(a[g]==b[g] for g in ('education-gen1','education-gen2')))"
sha256sum /home/claude/estates/exports/personal-2026-12-3*.pex | cut -c1-16; git -C $PEM status --short | head
echo post done
