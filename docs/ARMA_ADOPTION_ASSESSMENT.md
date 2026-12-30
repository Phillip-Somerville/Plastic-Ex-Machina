# Arm A: operational adoption assessment

30 Dec 2026. An assessment only. **Nothing in the machine has been modified.**

## Where the generator sits today

- **The live generator is the SPR seed-0 model**, `neural/spr_type_s0_n3000`, inside the sealed education estate `education-gen1`. It is covered by `FROZEN.json` and the conservation check.
- **It is loaded by `estate/seqmodel.FrozenModel`**, selected through `PEM_MODEL`. The loader hard-codes the SPR architecture, with its word table.
- **Its only operational use is `Machine.prospective_surprise`:** symbol bits per token at ingestion, plus the packaging probe.
- **Extraction, acquisition and lift are not operational.** They exist only in the read-only experimental harness.

**Consequence:** swapping the generator alone delivers only Arm A's symbol-prediction gain. That is −0.05 to −0.07 bits per token overall, and about −0.53 after novel words.

The registered full-system result (P2, with P3) needs two further steps:
1. operationalising the sealed resolver, acquisition and lift;
2. validating live ingestion as the operational form of acquisition.

## Proposed path

Each stage needs separate authorisation and runs between conservation checks.

1. **New education generation; gen1 untouched.** Add nothing to `education-gen1/neural`, because that would break its seal. Instead, build `education-gen2`:
   - literal and associative stores byte-identical to gen1;
   - `neural/` holds the Arm A seed-0 checkpoint (sealed sha `a691f232…`) with its maps and probe, plus the SPR checkpoint as the conserved comparison instrument;
   - its own `FROZEN.json`.

   gen1 stays the exact rollback target.
2. **Loader.** `FrozenModel` reads the architecture from the checkpoint configuration (`sym` or `spr`). The `sym` path takes symbols only. The SPR path stays unchanged.
   - Gates:
     - the SPR probe and validation figures reproduce bit-for-bit;
     - Arm A's logits equal the frozen harness's on validation windows;
     - same-symbol word substitution leaves Arm A's outputs unchanged.
3. **Provenance.** Every surprise score and ingest event records the generation, model name and checkpoint sha.
   - Scores already recorded under SPR are not recomputed; they stay labelled with their model.
   - Personal estates created under gen1 bind to gen2 by an appended binding record, never by rewriting their creation metadata.
   - Whether the current ingest events record model identity needs checking first.
4. **Rollback.** Switching the generation back restores SPR scoring exactly, because no weights change and no conserved history is altered.
   - A rollback drill runs before adoption: gen2 → gen1 → identical SPR probe bits, with conserved history byte-identical throughout.
5. **The full system, separately.** Operational resolution, acquisition and lift use only the sealed configuration (ladder, D = 0.75, λ = 0.5). This rests on live-ingestion validation: operational acquisition means newly ingested personal threads, which is not what was tested (admission of already conserved held-out threads). Until that is validated, P3 is not claimed in operation.

## Specific risks

- **Interface dependence.** Arm A depends entirely on the type symbols. Any future change to the symbol schema or classifier matters more to Arm A than to SPR, and needs re-evaluation.
- **Teaching interacts more strongly.** Taught symbols currently affect retrospective classification only; the prospective path is unaffected. If teaching were ever to reach the prospective symbol stream, it would directly change what Arm A sees, with no word residual to buffer it. That is untested and must stay gated.
- **Scope.** The results come from one corpus, one budget and two seeds. Adoption rests on this configuration, not on any general claim.
- **Unknown symbols.** Prospective symbols for unseen words fall back to `('unknown', syn)`. The after-novel advantage suggests this is favourable, but operational text may differ from the test distribution.

## Recommendation

Proceed, if authorised, with stages 1–4 as one migration: new generation, loader, provenance and rollback drill.

Hold stage 5 until live ingestion is validated under its own registration. The tensor-geometry investigation, teaching and education from accrued experience are unaffected and remain separate.
