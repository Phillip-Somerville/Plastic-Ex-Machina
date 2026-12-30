```
PLASTIC EX MACHINA: I5 CORRECTION PROPOSAL
Machine-derived conservation without evidence eligibility
Status: proposal for review. Nothing implemented; no estate changed.

1. THE DEFECT (from the read-only inspection, extended to every reader)
Conserving a machine turn admits it through ordinary ingestion with source
dialogue:machine. Its tokens are then counted everywhere except anticipation:

  Reader                          Source of counts           Machine passages
  lookup (counted occurrences)    posting S                  counted
  symbol neighbours, repair       posting S/L/R              counted
  association (VSSM, literal,     posting 0-4; all threads   counted
    LSA)
  recruitment (recruit.py)        all personal paragraphs    counted as experience
  exploration (explore.py)        all threads                counted as experience
  recall (BM25)                   all threads                ranked with experience
  estate verify (recount)         roles education-train,     counted
                                  personal
  anticipation and extraction     evidence index             EXCLUDED (correct)
  (sealed resolver)

Neither sealed generation (gen1, gen2) nor either checkpoint contains a
machine-derived passage. The defect is latent in every estate examined.

2. THE CORRECTION (minimal)
2.1 One eligibility predicate, in one module, imported by every reader:
      evidence_eligible(passage) := passage.source not in MACHINE_SOURCES
    MACHINE_SOURCES = ('dialogue:machine',), the set anticipation already uses.
    It reads only conserved, immutable fields. No literal record is rewritten.
    External experience, operator turns (dialogue:operator) and operator-supplied
    definitions remain eligible, exactly as now. External-model turns remain
    unconservable, as now.
2.2 Ingestion writes the counts of an ineligible passage to a separate derived
    table, posting_derived (same schema as posting), never to posting.
    posting = recount of eligible threads; posting_derived = recount of
    ineligible threads. Both are derived and exactly reconstructable.
2.3 Every reader in the table takes its passages and counts through the
    predicate. Machine-derived material is interrogable only on explicit
    request (include_machine_derived), returned in a separately labelled part
    of the response, never merged into eligible counts, scores or
    distributions.
2.4 Literal conservation is unchanged: the turn's text, certificates, units,
    thread, provenance (turn, conversation, designation) and its export and
    restore are exactly as now.
2.5 Units first introduced by a machine-derived passage stay in the alphabet
    (literal conservation). Lookup reports them with zero counted occurrences
    and their machine-derived occurrences separately.
2.6 Applying the rule to an estate that already holds machine-derived
    passages is a recount: logged as an event (rule version, before and after
    digests of posting and posting_derived), exact, and reversible by recounting
    under the previous rule. The literal store, thread_history and the event
    log are never edited.

3. REVISED SPECIFICATION TEXT
Replace section 5 of Recruitment Modes revision 2 with:

5. CONSERVATION AND EVIDENCE ADMISSION
5.1 Literal conservation and admission into experiential evidence are distinct
    acts. Conservation records a text exactly, with certificates, provenance
    and an append-only record, and makes it recoverable and interrogable.
    Admission into evidence additionally makes its occurrences count in (a) and
    in every distribution derived from (a).
5.2 Everything admitted into evidence is conserved. Not everything conserved
    is admitted. Machine-derived material may be conserved; it SHALL NOT be
    admitted into evidence.
5.3 Each conserved passage SHALL record, independently: conservation route
    (e.g. education build, live ingestion, operator-supplied definition,
    conservation of a turn), derivation version, and evidence eligibility.
    Eligibility SHALL be determined by one declared rule over conserved,
    immutable fields, applied identically by every faculty.
5.4 Education and personal admission share the obligations of conservation.
    They need not share a derivation procedure. Nothing here asserts their
    equivalence; the registered live-ingestion equivalence failure stands.
5.5 Records of interaction (conversation turns, feedback) are neither
    conservation of passages nor admission until designated.

Add to section 3 (provenance):
3.1 The provenance of retrieved source material and the derived status of a
    product are separate attributes. Recruitment SHALL NOT alter the provenance
    of the sources it retrieves, whatever its cue origin or operation. An
    interpretation, hypothetical or recombined product carries its own
    machine-derived status and cites its sources' unchanged provenance.

Sections 2 (INTERNAL, REPLAY, RECOMBINATION), 4(c) and 4(d) remain reserved
architectural provisions, not release prerequisites.

4. ACCEPTANCE TESTS (proposed; run on scratch estates only)
C1 Conservation. A conserved machine turn is byte-exact, its certificates
   verify, it survives export and restore, and it is returned on explicit
   request, labelled machine-derived, with its turn and conversation.
C2 Exclusion. For an estate with a conserved machine turn and a control estate
   identical except that the turn was never conserved: posting, every count,
   distribution and score from every reader in section 1 is identical.
C3 Consistency. Every reader obtains passages through the one predicate
   (inspected), and C2 holds for each reader separately.
C4 Eligibility retained. Experience, operator turns and definitions count
   exactly as in Version 0.1 (counts and responses identical to the current
   code).
C5 Historical identity. On gen2 and both checkpoints, which hold no
   machine-derived passage: posting byte-identical, posting_derived empty, all
   routes byte-identical to the current code (an A8 rerun), adoption gates G1-G5,
   the Stage 5 gates and the regression suites unchanged.
C6 Reconstruction and reversal. posting and posting_derived each equal a
   recount partitioned by the predicate. Restore from plain dumps reproduces
   both. Recounting under the previous rule reproduces the Version 0.1 posting
   exactly. The literal store, thread_history and events are unchanged by any
   recount.
C7 Provenance. Retrieving an eligible source under any cue leaves its
   provenance unchanged. A derived product carries machine-derived status and
   cites its sources.
C8 Conservation and seals checked before and after.

5. INCORPORATION INTO THE SUBSTRATE ADOPTION PROCEDURE
It can be incorporated without a separate data migration, because no sealed
generation or checkpoint holds a machine-derived passage: the correction leaves
every stored index byte-identical (C5). It is, however, a code change outside
the designation-selected anticipation path (query, recall, association,
recruitment, exploration and verify serve both paths), so it would enter the
adoption record as a third approved exception class, effective for estates
with conserved machine turns, alongside the two already approved. Version 0.1
stays preserved as released. Any personal estate that already contains
conserved machine turns would need the logged, reversible recount of 2.6 at
adoption; I cannot inspect personal estates outside this workspace.

6. OPEN DECISIONS FOR REVIEW
D1 Should unfamiliar-word questions be raised from machine-derived passages?
   (Today conservation does not run the question hook; proposed: never.)
D2 Recall on explicit request: a separate index over machine-derived passages
   (proposed), or the same index with eligible results ranked first?
D3 The name and placement of posting_derived (associative store, proposed).
```
