import json, glob, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
S = {'lit_untied_LIT': ('Literal, untied', '#257de0', '-'), 'lit_tied_LIT': ('Literal, tied', '#f47230', '-'),
     'asym_SY': ('Linguistic, static dictionary', '#00b894', '-'), 'hier_SY': ('Linguistic, class softmax', '#f2a600', '-'),
     'asym_SY.brown': ('Brown, static dictionary', '#ee7fac', '--'), 'hier_SY.brown': ('Brown, class softmax', '#008a17', '--')}
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#bbbbbb', 'xtick.color': '#666666', 'ytick.color': '#666666'})
fig, ax = plt.subplots(1, 3, figsize=(16, 5.4), sharey=True)
for j, (k, xl, sc) in enumerate([('step', 'Gradient steps', 1), ('flops', 'Analytic training compute (TFLOP, incl. optimiser)', 1e12), ('train_s', 'Measured training wall-clock (s)', 1)]):
    a = ax[j]
    for m, (lab, col, ls) in S.items():
        r = json.load(open(f'nn2/eval_{m}_cad0_s0_sp0_d128_n4000.json')); c = [p for p in r['curve'] if p['step'] >= 400]
        a.plot([p[k] / sc for p in c], [p['bits'] for p in c], color=col, ls=ls, lw=2, label=lab)
    a.set_xlabel(xl, color='#191919'); a.grid(axis='y', color='#eeeeee'); a.spines[['top', 'right']].set_visible(False); a.set_ylim(4.7, 5.7)
ax[0].set_ylabel('Held-out bits per token (validation sample)', color='#191919'); ax[0].legend(frameon=False, fontsize=9)
fig.suptitle('VSSM 4,000-step learning curves, split 0, width 128, one seed (neural only; lower is better)', x=.01, ha='left', fontsize=12, color='#191919')
fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig('nn2/length_curves.png', dpi=130)
