cd /home/claude/vssm
run(){ s=$SECONDS; /home/claude/dl/brown-cluster/wcluster --text data/$1/brown.in --c $3 --threads 1 --output_dir data/$1/br$2 >/dev/null 2>&1; echo "done $1 $2 $3 $((SECONDS-s))s"; }
run 1 SYP 1587; run 2 SYP 1585; echo ALL
