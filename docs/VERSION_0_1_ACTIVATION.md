# Plastic Ex Machina, Version 0.1: Stage 5 activation record and operating instructions

## Activation record

Activated on 30 Dec 2026 at 23:28 (Melbourne), under the Stage 5 activation authorisation, after joint acceptance of the implementation (`d9cc6c0`) and of gates A1–A11.

**What changed:** one append-only entry, the third, in `estates/OPERATIONAL.json`:

| Field | Value |
|---|---|
| education | `education-gen2` |
| generator | `sym_type_s0_n3000` (Arm A seed 0, sha `a691f232…`) |
| reciprocal | **on** |

The two earlier entries are unchanged. Nothing else was modified.

**Configuration:**
- sealed six-level ladder, D = 0.75, Witten–Bell class base, normalised spelling model;
- lift with λ = 0.5;
- configuration hash `c92f118b…`;
- education evidence: the 956-passage training partition;
- personal evidence: experiential passages before the cursor.

**Machine-derived passages are excluded from experiential evidence**, including machine turns the operator designates for conservation, as confirmed at activation.

**Every output** carries the label "prospective, derived (not recall); live route productive, equivalence to admission not established", together with:
- the generation and its seal;
- the generator sha;
- the configuration hash;
- the evidence revision and cursor;
- the estate identity;
- a bound anticipation id.

### Post-activation verification

| Check | Result |
|---|---|
| Conservation (standing baseline) | ok, before and after activation |
| Generation seals | gen1 and gen2 both match their freeze values |
| Literal conservation | Verification estate: 5 passages, 55 units, certificates, literals and postings exact |
| Server, started from the designation | Status reports generation `education-gen2` (`GENERATION.json`), architecture `sym`, sha `a691f232…`, and the activation entry. Anticipation status: active. |
| API | Prospective anticipation with full provenance |
| Immediate recruitment | Before ingest, "fountain" was not anticipated (0 personal passages). Straight after one ingested passage, it is the top literal in `noun.artifact/NN` at 48.8% within the symbol. It is attested twice at every context level in personal evidence and 0 in education, with the cursor advanced to event 4. |
| UI | 25 of 25 acceptance checks, with the Anticipate pane active and labelled |
| Command line | `pem.py anticipate` returns a prospective anticipation from the designated generator |
| Resources | Server start 4.2 s. First anticipation 9.3 s (builds the training base, about 570 MB); later calls about 0.05–0.25 s. Each personal estate's index is held in memory (about 0.1 GB per estate at about 150 passages). |

### Verdicts unchanged

- Live ingestion is productive, but its equivalence to admission was **not** established.
- The formula derivation difference remains.
- Every earlier experimental verdict stands.

**Not authorised and still separate:**
- hosting;
- library scaling;
- procedural-weight management;
- teaching integration;
- neural consolidation;
- any further predictive scoring, training, optimisation, formula normalisation or architectural expansion.

## Operating instructions (for Phill)

### What the machine is

A local web application. It holds:
- the **education estate**, `education-gen2`: frozen and never changed;
- your **personal estate**: everything you feed it, conserved exactly;
- the frozen **symbolic generator** (Arm A).

It learns from what you give it without changing any weights.

**The panes:**

| Pane | Use |
|---|---|
| Feed | Give it text |
| Converse | Talk with it |
| Teach | Answer its questions about unfamiliar words |
| Associate | See a word's neighbours |
| Reinterpret | See how a passage has been read over time |
| Library | Browse what is conserved |
| External | Record another system's answer, kept apart from experience |
| Anticipate | See what it expects next, and the conserved occurrences behind each expectation |

### Running it

It needs a computer with Python 3.11 or later; this was tested with Python 3.13, torch 2.16, flask 3.1, numpy 2.5, scipy 1.18 and nltk 3.10. The iPad is the screen; it can't run the machine itself. Until hosting is authorised, the machine runs on a computer on your network, and the iPad opens it in Safari.

**1. Files.** Copy to the computer, keeping the folder names:
- the repository (`Phillip-Somerville/plastic-ex-machina`, branch `stage-c`);
- an `estates` folder containing:
  - `education-gen1` (about 93 MB, the rollback generation);
  - `education-gen2` (about 73 MB);
  - `OPERATIONAL.json`;
- the NLTK data folder (about 56 MB).

The estates and NLTK data are in this workspace at `/home/claude/estates` and `/home/claude/stageA/nltk_data`. They should be archived off the workspace, which is not a permanent home: ask me to package them as one archive.

**2. Install, once:**

```
pip install flask numpy scipy torch safetensors nltk
```

**3. Start:**

```
python3 app/server.py --education operational --personal ESTATES/personal --nltk NLTK_DATA --host 0.0.0.0 --port 8080
```

- `--education operational` reads the current entry of `ESTATES/OPERATIONAL.json`: education-gen2, Arm A, anticipation on.
- The personal estate is created on first start.
- On the iPad, open `http://<the computer's address>:8080` in Safari.

**4. Use.** The first Anticipate request after each start takes about 10 seconds; later ones are immediate.

**Reading the Anticipate pane:**
- **Within the symbol:** how likely each literal is, given the anticipated symbol.
- **Overall:** that probability combined with the symbol's own.
- **Conserved support:** the actual conserved occurrences behind it, as education and personal counts at each context.
- A literal marked *no conserved occurrence in this context (smoothed)* is an inference, not something you or the corpus said.

**Command line** (on the same computer):

```
PEM_EDUCATION=operational PEM_PERSONAL=ESTATES/personal PEM_NLTK=NLTK_DATA python3 estate/pem.py anticipate "your text so far"
```

### Turning anticipation off, or rolling back

Every change is a new appended entry; nothing earlier is edited. From the repository folder:

```
# Anticipation off (the rest of the machine unchanged):
python3 -c "import sys; sys.path.insert(0,'estate'); import generation as G; G.designate('education-gen2', 'anticipation off', path='ESTATES/OPERATIONAL.json', reciprocal='off')"

# Roll back to the previous generation (SPR); anticipation is then unavailable:
python3 -c "import sys; sys.path.insert(0,'estate'); import generation as G; G.designate('education-gen1', 'rollback to gen1', path='ESTATES/OPERATIONAL.json', reciprocal='off')"
```

Restart the server afterwards. Your personal experience and every recorded score are kept, and each switch is recorded in your personal estate as a `bind` event.

### Keeping your estate safe

- **Export it regularly:** `pem.py export ESTATES/personal OUT.pex --passphrase P`. Restore with `pem.py restore OUT.pex NEW_FOLDER --passphrase P`.
- **Never edit or delete files inside `education-gen1` or `education-gen2`.** They are sealed, and the machine checks their checksums.
