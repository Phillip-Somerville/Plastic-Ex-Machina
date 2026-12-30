# Accretion measurement — results (fixed 288-passage protocol)

Run once under `experiments/accretion/run_accretion.sh`, between conservation and seal checks (both ok before and after). Material sha b01f0fba…. Raw results: `experiments/accretion/results/accretion.json`. Measurement only — no predictive scoring, optimisation or adaptive change.

**Environment.** Python 3.13.18, Linux, Intel Xeon 2.10 GHz × 2 CPUs, 8.2 GB, SQLite 3.55.0, numpy 2.5.3, torch 2.16.0 (generator frozen, Arm A), nltk 3.10.4, commit de49757.

**Final state (288 passages).** 355,933 tokens; 19,333 units; 18,570 lexemes; 3,051,350 posting rows. literal.sqlite 9.84 MB, associative.sqlite 11.10 MB.

| Measure | Trajectory (1 → 288 passages) |
|---|---|
| Marginal storage | ≈ 50–110 bytes per token per increment (first increment 0: SQLite page granularity) |
| New units per token (new vs repeated literal) | 0.487 → 0.245 (10) → 0.144 (25) → 0.058 (50) → 0.046 (100) → 0.042 (200) → 0.030 (288) |
| Ingestion latency | 4.58 s first; then mean ≈ 0.6–1.1 s, max ≈ 1.5 s |
| Ingest peak RSS | 891 → 964 MB |
| Cold first distribution | 11–18 s (includes education base build ≈ 8–11 s) |
| Warm distribution (median) | 100 ms → 242 (100) → 378 (200) → 711 (250) → 1,259 ms (288) |
| Availability query (median) | ≈ 1.3–2.3 s |
| Eviction → rebuild | 0.11 → 4.55 s; identical after rebuild at every point |
| Personal index | 3,838 → 498,475 keys; complete build 0.07 → 11 s; working memory (tracemalloc peak) 1 → 165 MB |
| Incremental vs complete | incremental 0.01–1.6 s; equal to complete at all 9 points |
| Probe peak RSS | 1,551 → 1,994 MB |
| Full replay reconstruction | 200.7 s, peak 964 MB, identical |

**Reading.** Storage grows linearly and modestly; new-literal cost falls steeply as the library repeats itself. Warm interrogation latency grows super-linearly with the personal index and is the first cost that will need attention; no optimisation was made. Reconstruction, eviction and incremental construction were exact throughout. One procedural note: the wrapper's first attempt stopped before measuring because its seal reference predated the third designation entry; a fresh reference was taken and the first attempt's logs moved aside.
