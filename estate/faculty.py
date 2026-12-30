"""Numerical-faculty contract pem-faculty/1 (work package B2).

A faculty receives a request naming the contract, the expected derivation, the symbolic inventory (by SHA-256),
the context (symbol sequence, and literal forms only if the faculty declares that it reads literals), the evidence
cursor and evidence revision. It returns log p(z) over the declared inventory, or abstains with a reason.

Every faculty declares: name, model SHA-256, contract, derivation, inventory SHA-256, whether it reads literals, and
whether it is itself derived from substrate evidence (then the substrate does not apply the lift, so the same
evidence is never counted twice as if it were independent reinforcement).

The substrate rejects: a different contract, a different derivation, a different inventory, a distribution of the
wrong length, non-finite values, or one that is not normalised (|logsumexp| > 1e-6).
"""
import math, json, hashlib, collections
import numpy as np
CONTRACT = 'pem-faculty/1'
class IncompatibleFaculty(ValueError): pass
class InvalidDistribution(ValueError): pass

def check_compatible(dec, sub):
    for k, want in (('contract', CONTRACT), ('derivation', sub['derivation']), ('inventory_sha256', sub['inventory_sha256'])):
        if dec.get(k) != want: raise IncompatibleFaculty(f'{k}: faculty declares {dec.get(k)!r}, substrate requires {want!r}')
def request(sub, ctx, ev, reads_literals):
    r = dict(contract=CONTRACT, derivation=sub['derivation'], inventory_sha256=sub['inventory_sha256'], symbols=[list(z) for z in ctx['symbols']],
             cursor=ev['cursor'], evidence_revision=ev['evidence_revision'])
    if reads_literals: r['forms'] = list(ctx['forms'])
    return r
def validate_logp(lg, K=None):
    import substrate as S
    K = K or S.K; lg = np.asarray(lg, dtype=np.float64)
    if lg.shape != (K,): raise InvalidDistribution(f'expected {K} log-probabilities, got shape {lg.shape}')
    if not np.all(np.isfinite(lg)): raise InvalidDistribution('non-finite log-probability')
    lse = float(np.log(np.exp(lg - lg.max()).sum()) + lg.max())
    if abs(lse) > 1e-6: raise InvalidDistribution(f'not normalised: logsumexp = {lse:.3g}')
    return lg

class Faculty:
    name = 'abstract'
    def declaration(self): raise NotImplementedError
    def predict(self, req): raise NotImplementedError
    def _check(self, req):
        d = self.declaration()
        if req.get('contract') != CONTRACT or req.get('derivation') != d['derivation'] or req.get('inventory_sha256') != d['inventory_sha256']:
            return 'request incompatible with this faculty'
        if not req['symbols']: return 'no context'
        return None

class FrozenFaculty(Faculty):
    """A frozen sequence model (Arm A 'sym', or SPR 'spr') through the contract. Inference only."""
    def __init__(self, stem):
        from seqmodel import FrozenModel
        import substrate as S
        self.m = FrozenModel(stem)
        maps = json.load(open(stem + '.maps.json')); self.inv = hashlib.sha256(json.dumps(maps['symbols']).encode()).hexdigest()
    def declaration(self):
        return dict(contract=CONTRACT, name=self.m.name, model_sha256=self.m.sha256, architecture=self.m.arch, derivation='v1', inventory_sha256=self.inv,
                    reads_literals=self.m.arch == 'spr', uses_substrate_evidence=False, trained=True)
    def predict(self, req):
        bad = self._check(req)
        if bad: return dict(abstained=bad)
        import torch
        st = [tuple(z) for z in req['symbols']]; forms = req.get('forms') or ['<unk>'] * len(st)
        T = self.m.T; x, z = self.m.ids(forms[-(T - 1):] if len(forms) >= T else forms, st[-(T - 1):] if len(st) >= T else st)
        with torch.no_grad(): lg = torch.log_softmax(self.m.net(torch.tensor([x]), torch.tensor([z])), -1)[0, -1].numpy().astype(np.float64)
        return dict(logp=lg)

class CountFaculty(Faculty):
    """Count-only symbolic faculty: the registered N4 form (interpolated absolute discounting, D = 0.75, orders 1-3 of
    type-symbol history, add-0.5 unigram base) over the education training partition. No training. Because it is
    derived from the same conserved evidence the substrate holds, it declares uses_substrate_evidence: the substrate
    then does not lift it, so that evidence is not counted twice."""
    D = 0.75
    def __init__(self, edu_root):
        import substrate as S
        self.S = S; self.edu = edu_root; K = S.K; z = []
        for pid, lx, st in S.education_threads(edu_root): z += [S.canon(s) for s in st]
        z = np.array(z); self.uni = (np.bincount(z, minlength=K) + 0.5) / (len(z) + 0.5 * K)
        self.c = [collections.defaultdict(collections.Counter) for _ in range(3)]
        for j in range(len(z)):
            for n in range(1, 4):
                if j - n < 0: break
                self.c[n - 1][tuple(z[j - n:j].tolist())][int(z[j])] += 1
        seal = hashlib.sha256(open(edu_root + '/FROZEN.json', 'rb').read()).hexdigest()
        self.sha = hashlib.sha256(f'count-faculty N4 D=0.75 orders1-3 add-0.5 base; training partition; generation seal {seal}'.encode()).hexdigest()
    def declaration(self):
        return dict(contract=CONTRACT, name='count-N4', model_sha256=self.sha, architecture='count', derivation='v1', inventory_sha256=self.S.INVENTORY_SHA256,
                    reads_literals=False, uses_substrate_evidence=True, trained=False)
    def predict(self, req):
        bad = self._check(req)
        if bad: return dict(abstained=bad)
        h = [self.S.canon(s) for s in req['symbols']][-3:]; p = self.uni.copy()
        for n in range(1, 4):
            if len(h) < n: break
            c = self.c[n - 1].get(tuple(h[-n:]))
            if not c: continue
            N = sum(c.values()); q = np.zeros(self.S.K)
            for k, v in c.items(): q[k] = max(v - self.D, 0) / N
            p = q + self.D * len(c) / N * p
        return dict(logp=np.log(p))
