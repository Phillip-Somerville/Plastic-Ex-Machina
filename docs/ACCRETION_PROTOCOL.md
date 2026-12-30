# Accretion measurement: fixed protocol (work package C1)

**Descriptive resource measurement only.** There is no predictive scoring: no bits, no endpoint, nothing compared against an outcome. It is authorised to run after engineering acceptance of stages 1–4.

## Material and increments

- **Material:** the 288 public-domain passages of the live-ingestion Part II draw, concatenated in registered order: the 6 relevant works (142 passages) then the 6 unrelated works (146).
  - File: `/home/claude/accretion/material_288.json`, SHA-256 `b01f0fba…`.
  - Built from `partII_rel.json` (`fb30cc6b…`) and `partII_unrel.json` (`1441415c…`).
  - About 300,000 words of Project Gutenberg fiction, outside every education generation.
- **Cumulative increments:** 1, 10, 25, 50, 100, 150, 200, 250, 288 passages.
- **Estate:** one fresh scratch personal estate bound to `education-gen2`. It is never designated and never operational.
- **Ingestion:** through the operational ingestion faculty, with the operational generator (Arm A seed 0), one passage at a time, sequentially. No teaching, correction or reinterpretation.

## Measurements at each increment

| Quantity | Procedure |
|---|---|
| **Persistent storage** | Bytes of `literal.sqlite` and `associative.sqlite`. Counts of units, passages, tokens, lexemes, symbols, posting rows and posting total. |
| **Marginal storage** | For the increment: new bytes per token, and new literal units per token (distinct acquisition against repeated occurrence: a repeated form adds no unit). |
| **Ingestion latency** | Wall time per `ingest` call over the increment: mean, median, maximum. |
| **Working memory** | In a fresh subprocess: resident memory before and after building the education base, and after building the personal evidence index. |
| **Peak index-construction memory** | `tracemalloc` peak during the complete personal-index build. |
| **Complete against incremental construction** | Time for a complete build, against adding only the increment to an index of the previous passages. The two indices must be equal; a mismatch is reported. |
| **Interrogation latency** | `Substrate.distribution` on 5 fixed contexts, warm, after one warm-up call; and `Substrate.availability` (`?w`) on 3 fixed literals ("the", "said", "house"). |
| **Cold against warm operation** | In a fresh process: time from start to ready, and the first (cold) `distribution` call, which builds the education base and the personal index. Then the warm calls. |
| **Cache eviction cost** | Clear the personal and historical caches; time the next call (the rebuild); check its result is identical to before eviction. |
| **Peak process memory** | Peak resident memory of the measuring subprocess and of the ingesting process. |
| **Full reconstruction** (final increment only) | Wall time and peak resident memory of the exact replay (`replay_reconstruct`), plus the identity check of every derived table. |

**Fixed contexts:**
- "The man looked at the"
- "She opened the door and"
- "In the morning they went to the"
- "It was a long and"
- "He said that the"

## Command

```
python3 experiments/accretion/measure.py /home/claude/accretion/material_288.json 1,10,25,50,100,150,200,250,288 OUT_DIR --replay-at-end
```

## Reporting

- **Raw output:** `accretion.json`, with every point, the material checksum, the generator identity and the environment (Python, OS, CPU model and count, memory, SQLite, numpy, torch, NLTK, torch threads, code commit).
- **Run once,** by `experiments/accretion/run_accretion.sh`, between conservation and seal checks, with the personal estate verified at the end. These extended measures were added at joint request, before the run.
- **Timings come from one run** on a shared machine. They are reported with that caveat, with no claim of precision beyond the order of magnitude.
- **Nothing is optimised** in response to the results.

**Conservation:** checked before and after the run, together with both seals and the designation.

**Harness smoke test** (dry-run works, increments 1, 4 and 8; values not reported):
- all fields were produced;
- incremental construction equalled complete construction at every point;
- the replay was identical.
