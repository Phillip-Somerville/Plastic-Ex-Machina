import json, glob, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
E = {}
for f in glob.glob('nn2/eval_*.json'):
    r = json.load(open(f)); a = r['args']
    if a['split'] != 0 or a['steps'] != 2000: continue
    m = a['head'] + ('' if a['head'].startswith('lit') else '/' + a['scheme'])
    E.setdefault(m, {})[a['d']] = r
S = {'lit_untied': ('Literal, untied', '#257de0', '-', 'o'), 'lit_tied': ('Literal, tied', '#f47230', '-', 'o'),
     'asym/SY': ('Linguistic, static dictionary', '#00b894', '-', 's'), 'hier/SY': ('Linguistic, class softmax', '#f2a600', '-', 's'),
     'asym/SY.brown': ('Brown, static dictionary', '#ee7fac', '--', '^'), 'hier/SY.brown': ('Brown, class softmax', '#008a17', '--', '^')}
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#bbbbbb', 'xtick.color': '#666666', 'ytick.color': '#666666'})
fig, ax = plt.subplots(1, 3, figsize=(16, 5.4))
panels = [('test', 'Neural only', 'd'), ('test_kn6', 'Mixed with the same order-6 count model', 'd'), ('test', 'Neural only, against measured training time', 'wall')]
for j, (key, title, xk) in enumerate(panels):
    a = ax[j]
    for m, (lab, col, ls, mk) in S.items():
        if m not in E: continue
        ds = sorted(E[m]); ys = [E[m][d]['neural'][key] for d in ds]
        xs = ds if xk == 'd' else [E[m][d]['train_s'] for d in ds]
        a.plot(xs, ys, color=col, ls=ls, marker=mk, ms=8, lw=2, label=lab, markeredgecolor='white', markeredgewidth=1.5)
        if xk == 'wall':
            for x, y, d in zip(xs, ys, ds): a.annotate(str(d), (x, y), textcoords='offset points', xytext=(6, 4), fontsize=8, color='#666666')
    if xk == 'd': a.set_xscale('log', base=2); a.set_xticks([64, 128, 256]); a.set_xticklabels(['64', '128', '256']); a.set_xlabel('Model width', color='#191919')
    else: a.set_xlabel('Measured training wall-clock (s, 2,000 steps; labels = width)', color='#191919')
    a.set_title(title, loc='left', fontsize=11, color='#191919'); a.grid(axis='y', color='#eeeeee'); a.spines[['top', 'right']].set_visible(False)
    if j == 0: a.set_ylabel('Test bits per token', color='#191919')
ax[0].legend(frameon=False, fontsize=9)
fig.suptitle('VSSM width sweep, split 0, 2,000 steps, one seed (lower is better)', x=.01, ha='left', fontsize=12, color='#191919')
fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig('nn2/width_sweep.png', dpi=130)
