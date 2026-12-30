"""Read-only migration inventory: every estate in the workspace, classified under the eligibility policy.
An estate needs the logged recount only if it holds a conserved passage that is not experiential evidence."""
import sys, glob, os, sqlite3, json, collections
sys.path.insert(0, '/home/claude/plastic-ex-machina/estate'); import eligibility as EL
roots = sorted({os.path.dirname(p) for p in glob.glob('/home/claude/**/literal.sqlite', recursive=True)})
out = dict(policy=EL.POLICY, rules_sha256=EL.RULES_SHA256, estates=len(roots), by_status=collections.Counter(), needing_recount={}, by_area=collections.Counter())
for r in roots:
    L = sqlite3.connect(f'file:{r}/literal.sqlite?mode=ro', uri=True); st = collections.Counter(s for s, _ in EL.statuses(L).values()); L.close()
    out['by_status'].update(st)
    if set(st) - {EL.EXPERIENTIAL}: out['needing_recount'][r] = dict(st)
    out['by_area'][r.split('/')[3]] += 1
named = ['/home/claude/estates/education-gen1', '/home/claude/estates/education-gen2', '/home/claude/estates/personal']
out['named'] = {n: (n in out['needing_recount']) for n in named}
print(json.dumps(out, indent=1, default=dict)); json.dump(out, open(sys.argv[1], 'w'), indent=1, default=dict)
