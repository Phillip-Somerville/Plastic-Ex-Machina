"""Generation cost per token at batch size 1 (context recomputed each step, same for all),
split into the shared body, the output stage (logits + softmax + sampling) and, for the
asymmetric models, static dictionary resolution. Run alone after training."""
import sys, json, time, math, numpy as np, torch, importlib, types
torch.set_num_threads(2)
sys.argv = [sys.argv[0]] + sys.argv[1:]
names = sys.argv[1:]
from lm2 import Resolver, tokens
L = open('data/0/stream.txt').read().split(); stream = list(map(int, L[0::2])); F = list(map(int, L[1::2]))
syl = list(map(int, open('data/0/syl.txt').read().split())); nV = len(syl)
out = {}
for name in names:
    log = json.load(open(f'nn/{name}.json')); args = log['args']
    # rebuild the model class by running the training module's definitions with steps=0
    argv = ['x'] + sum([[f'--{k}', str(v)] for k, v in args.items()], [])
    src = open('nn_train.py').read().split('model = M()')[0]
    g = {}; sys.argv = argv; exec(compile(src, 'nn_train', 'exec'), g)
    model = g['M'](); model.load_state_dict(torch.load(f'nn/{name}.pt')); model.eval()
    D = g['D']; head = args['head']; cls = g['cls']; T = args['T']
    rs = None
    if head == 'asym':
        c = list(D['cls_' + args['scheme']]); tr = tokens(stream, F, c, syl, 0, nV)
        rs = Resolver(c, nV, [(t[0], t[3]) for t in tr], 2); rs.index()
    if head == 'hier':
        members = [torch.nonzero(cls == k).flatten() for k in range(int(cls.max()) + 1)]
    x = torch.tensor(D['x2'][:T], dtype=torch.long).unsqueeze(0); cc = torch.tensor(D['cad2'][:T], dtype=torch.long).unsqueeze(0)
    gen = torch.Generator().manual_seed(0); N = 300; tb = to = tr_ = 0.0; hist = [int(v) for v in D['x2'][:T]]
    with torch.no_grad():
        for i in range(N):
            t0 = time.perf_counter(); h = model.body(x, cc)[:, -1]; t1 = time.perf_counter()
            if head.startswith('lit'):
                w = int(torch.multinomial(torch.softmax(model.word_logits(h), -1), 1, generator=gen))
                t2 = t3 = time.perf_counter()
            elif head == 'asym':
                k = int(torch.multinomial(torch.softmax(model.cout(h), -1), 1, generator=gen)); t2 = time.perf_counter()
                m, pv, _ = rs.dist(tuple(hist[-6:]), k); w = int(m[np.searchsorted(np.cumsum(pv), np.random.rand() * pv.sum()).clip(0, len(m) - 1)])
                t3 = time.perf_counter()
            else:
                k = int(torch.multinomial(torch.softmax(model.cout(h), -1), 1, generator=gen)); mm = members[k]
                wl = h @ model.E.weight[mm].T + model.bias[mm]
                w = int(mm[torch.multinomial(torch.softmax(wl, -1), 1, generator=gen)]); t2 = t3 = time.perf_counter()
            tb += t1 - t0; to += t2 - t1; tr_ += t3 - t2
            hist.append(w); x = torch.cat([x[:, 1:], torch.tensor([[w]])], 1); cc = torch.cat([cc[:, 1:], cc[:, -1:]], 1)
    nparam = log['n_params']
    o = dict(body_us=tb / N * 1e6, output_us=to / N * 1e6, resolve_us=tr_ / N * 1e6, total_us=(tb + to + tr_) / N * 1e6,
             param_bytes=4 * nparam)
    if head == 'asym':
        o['res_packed'], o['res_xz'] = [int(v) for v in D['meta_' + args['scheme']]]; o['dict_bytes'] = 2 * nV
    out[name] = o; print(name, json.dumps(o), flush=True)
json.dump(out, open('nn/gen.json', 'w'))
