cd /home/claude/vssm
r(){ python3 nn_train.py --steps 2000 --every 100 "$@" > "nn/log_$(echo $@ | tr ' ' '_' | tr -d '-').txt" 2>&1; }
r --head asym --scheme SY
r --head lit_tied
r --head asym --scheme SYP
r --head asym --scheme SY.brown
r --head lit_untied
r --head lit_comp
r --head hier --scheme SY
r --head hier --scheme SY.brown
r --head asym --scheme SY --cad 1
r --head lit_tied --cad 1
echo FIN > nn/fin.txt
