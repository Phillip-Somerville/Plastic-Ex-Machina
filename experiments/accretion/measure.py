"""Descriptive accretion measurement harness (work package C1). Fixed protocol: docs/ACCRETION_PROTOCOL.md.

Ingests a fixed list of public passages, in order, into a fresh scratch personal estate bound to education-gen2,
through the operational ingestion faculty with the operational generator, and at each fixed cumulative increment
records storage, working memory, latency and index-construction measurements. No predictive scoring: no bits, no
endpoint, nothing compared against an outcome. Read-only on every education generation and the designation.

Usage: python3 measure.py PASSAGES_JSON INCREMENTS OUT_DIR [--replay-at-end]
  INCREMENTS: comma-separated cumulative passage counts, e.g. 1,10,25,50,100,142
"""
import os, sys, json, time, subprocess, statistics, sqlite3, hashlib, platform
HERE = os.path.dirname(os.path.abspath(__file__)); EST = os.path.join(HERE, '..', '..', 'estate'); sys.path.insert(0, EST)
PJ, INC, OUT = sys.argv[1:4]; REPLAY = '--replay-at-end' in sys.argv
NL = '/home/claude/stageA/nltk_data'; GEN2 = '/home/claude/estates/education-gen2'
CONTEXTS = ['The man looked at the', 'She opened the door and', 'In the morning they went to the', 'It was a long and', 'He said that the']
os.makedirs(OUT, exist_ok=False); ROOT = os.path.join(OUT, 'estate')
inc = [int(x) for x in INC.split(',')]; passages = json.load(open(PJ)); assert inc == sorted(inc) and inc[-1] <= len(passages)
import nltk; nltk.data.path.insert(0, NL)
import generation as GEN
from ingest import Machine

PROBE = r'''
import sys, json, time, resource, tracemalloc
T0 = time.time()
sys.path.insert(0, {est!r}); import nltk; nltk.data.path.insert(0, {nl!r})
import substrate as S
from ingest import Machine
rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
r0 = rss(); m = Machine({edu!r}, {root!r}, {nl!r}, model=None); sub = S.Substrate({edu!r}, {root!r}, m); t_import = time.time() - T0
t = time.time(); cold = sub.distribution(sub.context({ctx0!r})); cold_s = time.time() - t; r_cold = rss()
lat = []
for c in {ctxs!r}:
    t = time.time(); sub.distribution(sub.context(c)); lat.append(time.time() - t)
av = []
for w in ('the', 'said', 'house'):
    t = time.time(); sub.availability(w); av.append(time.time() - t)
before = sub.distribution(sub.context({ctx0!r}))
S.CACHE.personal.clear(); S.CACHE.historical.clear()
t = time.time(); after = sub.distribution(sub.context({ctx0!r})); evict_s = time.time() - t
evict_same = json.dumps(before['symbols']) == json.dumps(after['symbols'])
fresh = S.EvidenceCache(99, 99, 10 ** 12)
t = time.time(); base, _ = S.education_base({edu!r}, fresh); base_s = time.time() - t
tracemalloc.start(); t = time.time(); idx, ev, _ = S.personal_evidence({root!r}, cache=fresh); full_s = time.time() - t; cur, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
ps = S.personal_history({root!r})[0]; k = {prev}
part = S.Index(); [part.add_passage((p['passage'], p['lex'], p['states'][-1][1], S.par_starts(p['lex']))) for p in ps[:k]]
t = time.time(); [part.add_passage((p['passage'], p['lex'], p['states'][-1][1], S.par_starts(p['lex']))) for p in ps[k:]]; inc_s = time.time() - t
same = part.c == idx.c and part.symof == idx.symof and part.tokens == idx.tokens
print(json.dumps(dict(process_start_to_ready_s=t_import, cold_first_distribution_s=cold_s, warm_distribution_latency_s=lat, availability_latency_s=av,
    eviction=dict(rebuild_after_evict_s=evict_s, identical_after_rebuild=evict_same),
    education_base_build_s=base_s, rss_mb=dict(start=r0, after_cold_call=r_cold, peak=rss()),
    personal_index=dict(keys=len(idx.c), tokens=idx.tokens, passages=ev['passages'], complete_build_s=full_s, tracemalloc_peak_mb=peak / 2 ** 20, tracemalloc_held_mb=cur / 2 ** 20),
    incremental=dict(from_passages=k, add_s=inc_s, equals_complete_build=same))))
'''
def probe(prev):
    code = PROBE.format(est=EST, nl=NL, edu=GEN2, root=ROOT, prev=prev, ctx0=CONTEXTS[0], ctxs=CONTEXTS)
    p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=3600)
    if p.returncode: raise RuntimeError(p.stderr[-800:])
    return json.loads(p.stdout.strip().split('\n')[-1])
def storage():
    s = {f: os.path.getsize(os.path.join(ROOT, f)) for f in os.listdir(ROOT) if f.endswith('.sqlite')}
    L = sqlite3.connect(f'file:{ROOT}/literal.sqlite?mode=ro', uri=True); A = sqlite3.connect(f'file:{ROOT}/associative.sqlite?mode=ro', uri=True)
    r = dict(bytes=s, units=L.execute('SELECT COUNT(*) FROM unit').fetchone()[0], passages=L.execute('SELECT COUNT(*) FROM passage').fetchone()[0],
             tokens=A.execute('SELECT COALESCE(SUM(n_tokens), 0) FROM thread').fetchone()[0], lexemes=A.execute('SELECT COUNT(*) FROM lexeme').fetchone()[0],
             symbols=A.execute('SELECT COUNT(*) FROM symbol').fetchone()[0], posting_rows=A.execute('SELECT COUNT(*) FROM posting').fetchone()[0],
             posting_total=A.execute('SELECT COALESCE(SUM(total), 0) FROM posting').fetchone()[0])
    L.close(); A.close(); return r

model, _ = GEN.load_operational(GEN2); Machine.create_personal(ROOT, GEN2); m = Machine(GEN2, ROOT, NL, model=model)
import resource, numpy, torch, nltk as _n
def cpu():
    try: return next(l.split(':', 1)[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name'))
    except Exception: return None
def memtotal():
    try: return next(l.split()[1] for l in open('/proc/meminfo') if l.startswith('MemTotal'))
    except Exception: return None
ENV = dict(python=platform.python_version(), implementation=platform.python_implementation(), os=platform.platform(), machine=platform.machine(), cpu=cpu(), cpus=os.cpu_count(),
           mem_total_kb=memtotal(), sqlite=sqlite3.sqlite_version, numpy=numpy.__version__, torch=torch.__version__, nltk=_n.__version__, torch_threads=torch.get_num_threads(),
           commit=subprocess.run(['git', '-C', os.path.join(HERE, '..', '..'), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(),
           note='shared cloud workspace; one run; timings indicative only')
rec = dict(protocol='docs/ACCRETION_PROTOCOL.md', material=dict(file=os.path.basename(PJ), sha256=hashlib.sha256(open(PJ, 'rb').read()).hexdigest(), passages=len(passages)),
           increments=inc, environment=ENV, generator=m.model.identity(), points=[])
done = 0; prev_storage = storage()
for target in inc:
    lat = []
    for p in passages[done:target]:
        t = time.time(); r = m.ingest(p['text'], title=p['title'], source=p['source']); lat.append(time.time() - t)
        if r.get('status') != 'ingested': raise RuntimeError(f"passage {p['tag']}: {r.get('status')}")
    st = storage(); new = {k: st[k] - prev_storage[k] for k in ('units', 'tokens', 'lexemes', 'posting_rows', 'posting_total')}
    newbytes = sum(st['bytes'].values()) - sum(prev_storage['bytes'].values())
    pt = dict(passages=target, storage=st, increment=dict(new, bytes=newbytes, bytes_per_token=newbytes / max(new['tokens'], 1),
                                                          new_literal_units_per_token=new['units'] / max(new['tokens'], 1)),
              ingestion_latency_s=dict(mean=statistics.mean(lat), median=statistics.median(lat), max=max(lat), n=len(lat)), probe=probe(done), ingest_process_peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    rec['points'].append(pt); prev_storage = st; done = target
    print(json.dumps(dict(passages=target, tokens=st['tokens'], units=st['units'])), flush=True)
if REPLAY:
    code = f'''
import sys, json, time, resource; sys.path.insert(0, {EST!r}); sys.path.insert(0, {os.path.join(EST, 'tests')!r})
import nltk; nltk.data.path.insert(0, {NL!r})
t = time.time(); import replay_reconstruct as RR; RR.replay({ROOT!r}, {os.path.join(OUT, 'replayed')!r})
print(json.dumps(dict(replay_s=time.time() - t, peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, identical=RR.derived({ROOT!r}) == RR.derived({os.path.join(OUT, 'replayed')!r}))))
'''
    p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=7200)
    rec['conservation_note'] = 'checked before and after the run by the wrapper'
    rec['full_replay_reconstruction'] = json.loads(p.stdout.strip().split('\n')[-1]) if p.returncode == 0 else dict(error=p.stderr[-500:])
json.dump(rec, open(os.path.join(OUT, 'accretion.json'), 'w'), indent=1); print('measured')
