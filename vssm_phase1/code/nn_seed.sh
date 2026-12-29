cd /home/claude/vssm
while [ ! -f nn/post.txt ]; do sleep 10; done
r(){ python3 nn_train.py --steps 2000 --every 100 --seed 1 "$@" > "nn/log_s1_$(echo $@ | tr ' ' '_' | tr -d '-').txt" 2>&1; }
r --head asym --scheme SY
r --head lit_untied
r --head hier --scheme SY
echo FIN > nn/seed.txt
