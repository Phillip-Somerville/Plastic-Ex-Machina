cd /home/claude/vssm




run(){
  sp=$1; d=$2; n=$3; h=$4; s=${5:-SY}; nm="${h}_$([ ${h:0:3} = lit ] && echo LIT || echo $s)_cad0_s1_sp${sp}_d${d}_n${n}"
  [ -f nn2/eval_$nm.json ] && return
  [ -f nn2/$nm.json ] || python3 nn_train2.py --split $sp --d $d --steps $n --every $((n/20)) --head $h --scheme $s --seed 1 > nn2/log_$nm.txt 2>&1
  python3 nn_eval2.py $nm >> nn2/evals.log 2>&1
  echo "done $nm $(date +%H:%M)" >> nn2/progress.log
}
six(){ run $1 $2 $3 asym SY; run $1 $2 $3 asym SY.brown; run $1 $2 $3 hier SY; run $1 $2 $3 hier SY.brown; run $1 $2 $3 lit_tied; run $1 $2 $3 lit_untied; echo "SET1 $1 $2 $3 $(date +%H:%M)" >> nn2/progress.log; }
six 0 128 2000
six 1 128 2000
six 2 128 2000
six 0 64 2000
six 0 256 2000
six 0 128 4000
echo ALLDONE1 >> nn2/progress.log
