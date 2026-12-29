cd /home/claude/vssm
while [ ! -f fin4.txt ]; do sleep 10; done
python3 prune.py > prune.log 2>&1
while ! grep -q ALL br2.log; do sleep 10; done
python3 schemes.py all
python3 run.py 1 E SYP.brown 3,4 > runs1e.log 2>&1 &
python3 run.py 2 E SYP.brown 3,4 > runs2e.log 2>&1; wait
python3 fourway.py 0 SYP.brown 3,4,5,6 > f4b_0.log 2>&1 &
python3 fourway.py 1 SYP.brown 3,4,5,6 > f4b_1.log 2>&1; wait
python3 fourway.py 2 SYP.brown 3,4,5,6 > f4b_2.log 2>&1
echo FIN > fin5.txt
