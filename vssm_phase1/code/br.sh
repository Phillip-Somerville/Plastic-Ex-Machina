cd /home/claude/vssm
run(){ s=$SECONDS; /home/claude/dl/brown-cluster/wcluster --text data/$1/brown.in --c $3 --threads 1 --output_dir data/$1/br$2 >/dev/null 2>&1; echo "done $1 $2 $3 $((SECONDS-s))s"; }
run 0 SY 429 & run 1 SY 423 & wait
run 2 SY 427 & run 0 SYP 1593 & wait
echo ALL
