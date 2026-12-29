import json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R = {k: json.load(open(f'nn/{k}.json')) for k in ['lit_untied_LIT_cad0_s0', 'lit_tied_LIT_cad0_s0', 'asym_SY_cad0_s0', 'hier_SY_cad0_s0', 'asym_SY.brown_cad0_s0', 'hier_SY.brown_cad0_s0']}
S = {'lit_untied_LIT_cad0_s0': ('Literal, untied', '#257de0', '-'), 'lit_tied_LIT_cad0_s0': ('Literal, tied', '#f47230', '-'),
     'asym_SY_cad0_s0': ('Linguistic tuples, static dictionary', '#00b894', '-'), 'hier_SY_cad0_s0': ('Linguistic tuples, neural in-tuple', '#f2a600', '-'),
     'asym_SY.brown_cad0_s0': ('Brown clusters, static dictionary', '#ee7fac', '--'), 'hier_SY.brown_cad0_s0': ('Brown clusters, neural in-cluster', '#008a17', '--')}
rows = [['lit_untied_LIT_cad0_s0', 'lit_tied_LIT_cad0_s0', 'asym_SY_cad0_s0', 'hier_SY_cad0_s0'],
        ['asym_SY_cad0_s0', 'hier_SY_cad0_s0', 'asym_SY.brown_cad0_s0', 'hier_SY.brown_cad0_s0']]
xs = [('step', 'Gradient steps', 1), ('flops', 'Training compute (TFLOP, analytic)', 1e12), ('train_s', 'Training wall-clock (s, this CPU)', 1)]
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#bbbbbb', 'axes.labelcolor': '#191919', 'xtick.color': '#666666', 'ytick.color': '#666666'})
fig, ax = plt.subplots(2, 3, figsize=(15, 8.6), sharey=True)
for i, row in enumerate(rows):
    for j, (key, xl, sc) in enumerate(xs):
        a = ax[i, j]
        for k in row:
            c = [p for p in R[k]['curve'] if p['step'] >= 200]
            a.plot([p[key] / sc for p in c], [p['bits'] for p in c], color=S[k][1], ls=S[k][2], lw=2, label=S[k][0])
        a.set_ylim(4.9, 6.2); a.grid(axis='y', color='#eeeeee'); a.spines[['top', 'right']].set_visible(False)
        if i == 1: a.set_xlabel(xl, color='#191919')
        if j == 0: a.set_ylabel('Held-out bits per token', color='#191919')
    ax[i, 0].legend(frameon=False, loc='upper right')
ax[0, 0].set_title('Literal vs linguistic factorisation', loc='left', fontsize=11, color='#191919')
ax[1, 0].set_title('Linguistic vs Brown classes', loc='left', fontsize=11, color='#191919')
fig.suptitle('VSSM neural pilot: learning curves (validation sample, 25.6k tokens; one seed; lower is better)', x=.01, ha='left', fontsize=12, color='#191919')
fig.text(.01, .005, 'Neural in-tuple models: analytic compute assumes an efficient class softmax; this implementation computed the full vocabulary, so its wall-clock is inflated.', fontsize=8.5, color='#666666')
fig.tight_layout(rect=(0, .02, 1, .96)); fig.savefig('nn/curves.png', dpi=130)
