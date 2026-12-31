"""Build a release folder and tarball from a committed code tree and a development estates directory.

    python3 scripts/build_release.py NAME ESTATES NLTK_DATA OUT_DIR

The code is the committed HEAD (git archive), never the working tree. ESTATES contributes education-gen1,
education-gen2, OPERATIONAL.json and the two experiential checkpoints only; no personal estate is included.
Writes OUT_DIR/NAME/ (with RELEASE.json and MANIFEST.sha256) and OUT_DIR/NAME.tar.gz. Refuses to overwrite.
"""
import os, sys, json, hashlib, shutil, subprocess, tarfile, io
NAME, SRC, NLTK, OUT = sys.argv[1:5]
CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKPOINTS = ('personal-2026-12-30-jabberwocky.pex', 'personal-2026-12-31-humpty-dumpty.pex')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
if subprocess.run(['git', '-C', CODE, 'status', '--porcelain'], capture_output=True, text=True).stdout.strip(): sys.exit('refused: uncommitted changes in the code tree')
R = os.path.join(OUT, NAME); os.makedirs(R, exist_ok=False)
commit = subprocess.run(['git', '-C', CODE, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
tar = subprocess.run(['git', '-C', CODE, 'archive', '--format=tar', '--prefix=plastic-ex-machina/', 'HEAD'], capture_output=True, check=True).stdout
tarfile.open(fileobj=io.BytesIO(tar)).extractall(R, filter='data')
E = os.path.join(R, 'ESTATES'); os.makedirs(os.path.join(E, 'exports'))
for g in ('education-gen1', 'education-gen2'):
    shutil.copytree(os.path.join(SRC, g), os.path.join(E, g), ignore=shutil.ignore_patterns('*-wal', '*-shm'))
    f = json.load(open(os.path.join(E, g, 'FROZEN.json')))['files']
    bad = [k for k, h in f.items() if sha(os.path.join(E, g, k)) != h]
    if bad: sys.exit(f'refused: {g} does not match its seal: {bad[:3]}')
shutil.copy(os.path.join(SRC, 'OPERATIONAL.json'), E)
for c in CHECKPOINTS: shutil.copy(os.path.join(SRC, 'exports', c), os.path.join(E, 'exports'))
for pkg in ('corpora/wordnet', 'taggers/averaged_perceptron_tagger_eng'):        # only the language data the classifier uses
    shutil.copytree(os.path.join(NLTK, pkg), os.path.join(R, 'NLTK_DATA', pkg))
for f in ('LICENSE', 'NOTICE', 'THIRD_PARTY_NOTICES.md'): shutil.copy(os.path.join(R, 'plastic-ex-machina', f), R)
sys.dont_write_bytecode = True        # nothing is written into the release by importing from it
sys.path.insert(0, os.path.join(R, 'plastic-ex-machina', 'estate')); os.environ['PEM_ESTATES'] = E
import eligibility as EL, substrate as S
rel = dict(release=NAME, code_commit=commit, seals={g: sha(os.path.join(E, g, 'FROZEN.json')) for g in ('education-gen1', 'education-gen2')},
           designation_sha256=sha(os.path.join(E, 'OPERATIONAL.json')), checkpoints={c: sha(os.path.join(E, 'exports', c)) for c in CHECKPOINTS},
           eligibility_policy=EL.POLICY, eligibility_rules_sha256=EL.RULES_SHA256, core_sha256=S.CORE_SHA256)
json.dump(rel, open(os.path.join(R, 'RELEASE.json'), 'w'), indent=1)
open(os.path.join(R, 'README.txt'), 'w').write(f"""Plastic Ex Machina, release {NAME} (code {commit[:12]}): research prototype

Read plastic-ex-machina/README.md for installation, operation, architecture, what has been shown and its known
limitations. In short, from this folder:
  pip install -r plastic-ex-machina/requirements.txt
  sha256sum -c MANIFEST.sha256
  python3 plastic-ex-machina/scripts/verify_release.py          (add --no-ui without Playwright and a browser)
  python3 plastic-ex-machina/app/server.py --education operational --personal ESTATES/personal --nltk NLTK_DATA
  then open http://127.0.0.1:8080 on this computer.
The server has no authentication. Use --host 0.0.0.0 only on a private network you trust, and never expose it
to the public internet. Never edit anything inside ESTATES/education-gen1 or ESTATES/education-gen2: they are sealed.
For non-commercial research and educational use (NOTICE). Software: MIT (LICENSE). Data terms and attributions: THIRD_PARTY_NOTICES.md.
""")

lines = []
for dp, _, fs in os.walk(R):
    for f in sorted(fs):
        p = os.path.join(dp, f)
        if os.path.relpath(p, R) != 'MANIFEST.sha256': lines.append(f'{sha(p)}  {os.path.relpath(p, R)}')
open(os.path.join(R, 'MANIFEST.sha256'), 'w').write('\n'.join(sorted(lines, key=lambda l: l[66:])) + '\n')
with tarfile.open(os.path.join(OUT, NAME + '.tar.gz'), 'w:gz') as t: t.add(R, arcname=NAME)
print(json.dumps(dict(folder=R, tarball=os.path.join(OUT, NAME + '.tar.gz'), files=len(lines), **rel), indent=1))
