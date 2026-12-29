#!/usr/bin/env bash
# Regenerate the frozen VSSM Phase I substrate (folds, labels, schemes, neural data) from public sources.
# Usage: scripts/regenerate_phase1.sh WORKDIR   (needs python3, nltk, numpy, git, make, curl)
set -euo pipefail
W=$(realpath -m "$1"); R=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$W"/nltk_data/{corpora,taggers} "$W"/ext "$W"/run
P=https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages
for f in corpora/gutenberg corpora/wordnet corpora/cmudict taggers/averaged_perceptron_tagger_eng; do
  curl -sfL -o "$W/$(basename $f).zip" "$P/$f.zip"; unzip -qo "$W/$(basename $f).zip" -d "$W/nltk_data/$(dirname $f)"; done
chmod -R go-w "$W/nltk_data"
[ -x "$W/ext/brown-cluster/wcluster" ] || (cd "$W/ext" && git clone -q --depth 1 https://github.com/percyliang/brown-cluster.git && make -s -C brown-cluster)
cd "$W/run"
HOME="$W" python3 "$R/vssm_phase1/code/prep.py"
for a in "0 429" "1 423" "2 427"; do set -- $a
  "$W/ext/brown-cluster/wcluster" --text data/$1/brown.in --c $2 --threads 1 --output_dir data/$1/brSY >/dev/null; done
python3 "$R/vssm_phase1/code/schemes.py" all
mkdir -p nn && HOME="$W" python3 "$R/vssm_phase1/code/nn_prep.py"
python3 -I "$R/benchmarks/kjv/kjv_resolution.py" data 0 "$W/kjv_split0.json"
