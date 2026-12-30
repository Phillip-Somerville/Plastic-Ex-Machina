# Extractive experiment: memory amendment before scoring

**What happened.** The first attempt at the registered run (frozen commit `4c5cba1`) was killed by the operating system for lack of memory before it wrote any output. No endpoint was computed, displayed or saved. The conservation check before the attempt passed.

**Cause.** The training-evidence cache stored two dense 869-element vectors for every distinct context queried, about half a million contexts.

**Amendment.** That cache now holds sparse per-symbol aggregates. Dense vectors are built only on demand, for the broad contexts that need them. Generator log-probabilities are held in single precision and promoted to double precision per position, which the frozen code also did before using them.

**What is unchanged.** No arithmetic, definition, parameter, threshold, condition or endpoint. On the registered validation check run (3,000 targets, both seeds, both generator states), the amended code reproduces the frozen code exactly: 56 of 56 output arrays, maximum absolute difference 0.0.

**Checksums.** The original freeze, `experiments/extractive/PREREGISTRATION.sha256`, is preserved. The amended files are checksummed in `experiments/extractive/PREREGISTRATION_AMENDED.sha256`.
