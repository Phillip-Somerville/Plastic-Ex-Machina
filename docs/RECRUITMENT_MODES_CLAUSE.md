```
PLASTIC EX MACHINA: SUBSTRATE SPECIFICATION
Clause: Recruitment Modes (revision 2)
Status: endorsed in principle (Phill & Chas, 31 Dec 2026); revised per their
five refinements. Architectural specification. No new implementation authorised.

1. PURPOSE
The substrate may be recruited by a faculty in response to experience or in
its absence. This clause keeps internally generated activity from ever being
mistaken for experience. Repeated interrogation of an experience SHALL NOT
manufacture additional experiential occurrences. The clause protects the
substrate when recruited by future numerical faculties; it does not prescribe
how those faculties think, and claims no benefit for offline recruitment.

2. DECLARATION
Every recruitment SHALL declare two independent dimensions.
2.1 Cue origin
  EXTERNAL   The cue is an encounter from outside the machine.
  INTERNAL   The cue is generated within the machine.
2.2 Operation
  RETRIEVAL      Returns conserved material as recorded, addressed by the cue.
  REPLAY         Revisits conserved passages in their recorded order.
  RECOMBINATION  Joins threads not joined in the conserved record. Its product
                 is hypothetical.
Any combination is permitted (e.g. EXTERNAL RECOMBINATION, INTERNAL RETRIEVAL).
A recruitment with either dimension absent or unrecognised SHALL be refused,
not assigned a default.
2.3 Derivation status
Every product SHALL carry a status: EXPERIENTIAL SOURCE or MACHINE-DERIVED.
Status is inherited: any operation with a machine-derived input yields a
machine-derived product. No change of cue origin, operation, retention or
re-admission SHALL convert machine-derived material into experiential evidence.

3. PROVENANCE
Each recruitment SHALL expose its cue origin, operation, derivation status,
recruiting faculty and version, estate generation, derivation version and the
source addresses recruited. A RECOMBINATION product SHALL identify the joins it
introduced. Machine-derived lineage SHALL be traceable to its first derived step.

4. SEPARATION OF WEIGHTS
Five classes are distinguished and SHALL NOT be merged in storage:
  (a) Experiential occurrence counts: changed only by admission (section 5).
  (b) Derived contextual distributions: derived from the literal record under a
      declared derivation. Authorised teaching and reinterpretation may change
      them, logged and reconstructable by replay, without creating occurrences.
  (c) Recruitment statistics: records of recruitment, partitioned by cue origin
      and operation.
  (d) Reflective procedural weights: weights a faculty derives from its own
      recruitment; machine-derived.
  (e) Neural weights: frozen within a generation; changed only by a new
      generation under separate acceptance.
4.1 Recruitment in any mode SHALL NOT increment (a).
4.2 (c) and (d) are optional ledgers. A faculty combining classes SHALL do so at
    read time, disclose the combination, and never write merged values back.
4.3 Removing an optional ledger SHALL restore exactly the behaviour obtained
    without it, given the same faculty, configuration and estate.

5. ADMISSION
5.1 Admission is the only act that creates experiential occurrences. Education
    and personal admission share the same obligations: exact literal
    conservation, iterator certification, append-only record and provenance.
5.2 Each admitted passage SHALL record, independently: admission route (e.g.
    education build, live ingestion, operator-supplied definition, conservation
    of a turn), derivation version, and evidence eligibility.
5.3 Routes need not share a derivation procedure. Nothing here asserts their
    equivalence; the registered live-ingestion equivalence failure stands.
5.4 Records of interaction (conversation turns, feedback) are not admissions.

6. RETENTION OF DERIVED PRODUCTS
6.1 Retaining any product of recruitment is a separate, explicit act, never a
    consequence of recruitment.
6.2 It SHALL be logged append-only, reversible, and traceable to sources,
    cue origin and operation.
6.3 Retained hypothetical or reflective material remains machine-derived and
    separately identifiable. It SHALL NOT enter (a) or experiential evidence,
    even when conserved by the operator.
6.4 Any acceptance criterion is supplied by the recruiting faculty and recorded
    with the act. The substrate does not judge merit.
6.5 Retention is not neural consolidation, which is out of scope.

7. READ-ONLY DEFAULT
INTERNAL-cue and RECOMBINATION sessions SHALL run in transient state. Digests of
the conserved stores and all ledgers SHALL be identical before and after; any
discrepancy is an immediate stop.

8. CONFORMANCE (tests of integrity, not utility)
  (a) refusal of an undeclared cue origin or operation;
  (b) unchanged digests across transient sessions;
  (c) unchanged experiential occurrence counts after repeated recruitment of
      one thread;
  (d) exact restoration after removal of optional derived ledgers;
  (e) machine-derived status persisting through operations and changes of cue
      origin, and retained products excluded from (a) and from evidence;
  (f) traceable provenance.

9. RELEASE SCOPE
Reserved in this specification, not prerequisites for the open-source research
release: INTERNAL cue origin, REPLAY, RECOMBINATION, ledgers (c) and (d). The
release's existing faculties are EXTERNAL RETRIEVAL. No replay demonstration is
included: no existing read-only faculty performs replay as recruitment (exact
replay reconstruction is restoration, a different act).

10. OUT OF SCOPE
Dreaming, scheduling of offline activity, generation of internal cues, predictive
scoring, neural consolidation, and any claim of improved competence.

ANNEX: READ-ONLY INSPECTION OF EXISTING WRITE PATHS (Version 0.1, gen2)
Method: code reading of every write statement, then content fingerprints of
every store on scratch restores of checkpoint 2.
I1 Interrogation: 175 calls (recall, ask, repair, anticipate, associate, unit,
   passages, 25 each on one thread). Passages, units, occurrence and type
   counts, symbols, tags and history identical. Only effect: 150 appended
   conversation-turn records (records of interaction, 5.4). Conforms to 4.1.
I2 The associative store defines a table `recruitment(object, n, last)`. No code
   path writes it; it is empty. It is a reserved class (c) ledger.
I3 Teaching changes class (b) only (type counts, type symbols, tags, thread
   history, entry components), plus admission of the definition text as an
   operator-supplied passage (route: definition). Occurrence counts, n_occ and
   occurrence symbols are identical to an estate where that definition was
   merely admitted. Conforms to 4(b) and 5.
I4 Reinterpretation (by code reading): rewrites type tags, type symbols and type
   counts only. Conforms to 4(b).
I5 CONFLICT WITH 6.3: conserving a machine turn (feedback with designate =
   conserve) admits it through ordinary ingestion with source dialogue:machine.
   Its tokens enter the shared occurrence counts (test: 3,140 -> 3,200).
   Anticipation excludes such passages at read time; lookup and recall counts
   do not. Neither sealed checkpoint contains one. Not changed. Requires a
   migration decision before this clause is adopted.
```
