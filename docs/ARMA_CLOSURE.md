# Arm A: closure

Closed positively under the registered decision hierarchy, by joint acceptance on 30 Dec 2026.

**Record:**
- registration `82dcd23`;
- results `48d5b05` (`docs/ARMA_RESULTS.md`);
- sealed checkpoints and digests (`experiments/armA/results/checkpoint_seal.json`);
- conservation checks before and after both training and scoring, all ok.

## Accepted

- **Every registered endpoint is met, and seed 1 replicates:** P1, P2, P3a, P3b (with robustness support), P3c and P4.
- **Non-inferiority, not superiority.** P2 was registered as non-inferiority. That Arm A came out ahead of SPR (C3 −0.086 and −0.091 bits per token, with the whole interval below zero) is a descriptive observation only, not a registered superiority result.
- **Architectural conclusion.** At this training budget, and within the existing symbolic interface, dedicated lexical neural parameters are unnecessary for maintaining the predictive competence of the complete acquisition-and-lift system.

## Findings retained

- **Parameters.** An 89.8% reduction in neural parameters: 628,325 against 6,185,957.
- **Symbol prediction before lift improved:** −0.054 and −0.069 bits per token.
- **Lift gives an additional benefit on ambiguous symbolic classes:** E3(A) − E3(SPR) = −0.050 and −0.039.
- **Complementarity across histories of differing lexical determinacy.** Arm A's symbol advantage grows with determinacy, while its additional lift benefit shrinks.
- **Predictive competence after novel words improved:** symbol bits −0.536 and −0.529.

## Explicitly not claimed

- No mechanism is attributed: not regularisation, overfitting or geometric simplification. None was tested. (The speculative account in the first draft of the results was withdrawn before sealing.)
- No general reasoning.
- No result at other budgets, other capacities or other symbolic interfaces.
- Word-blindness holds only relative to the information carried by the type symbols.

## Status

- **Recommended:** Arm A is the preferred candidate for operational adoption. Any adoption is subject to a separate architectural review of migration, rollback, live ingestion and teaching. No change to the operational machine is authorised.
- **No further training or experimental refinement** is authorised.
- **Conserved comparison instruments.** The inherited SPR checkpoints are kept as such: frozen, read-only and unmodified. The same applies to the Arm A checkpoints.
- **Still separate or untested:**
  - the tensor-geometry investigation, which remains independent;
  - neural education from accrued personal experience;
  - the predictive contribution of teaching;
  - live ingestion validation.
- **All previous verdicts stand.** The iterator paths, conservation safeguards and historical provenance are intact.
