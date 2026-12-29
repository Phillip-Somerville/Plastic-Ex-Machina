cd /home/claude/vssm
while [ ! -f out/0_B.json ]; do sleep 5; done
pkill -f go.sh; sleep 1; pkill -f 'run.py 1'
(python3 run.py 1 A LIT,LIT+cad,S,Y,P,SY,SYP,S+cad,Y+cad,P+cad,SY+cad,SYP+cad 2,3,4,5; python3 run.py 1 B S.shuf0,S.strat0,S.strat1,S.brown,SY.shuf0,SY.strat0,SY.strat1,SY.brown,SYP.shuf0,SYP.strat0,SYP.strat1 3,4) > runs1.log 2>&1 &
(python3 run.py 2 A LIT,LIT+cad,S,Y,P,SY,SYP,S+cad,Y+cad,P+cad,SY+cad,SYP+cad 2,3,4,5; python3 run.py 2 B S.shuf0,S.strat0,S.strat1,S.brown,SY.shuf0,SY.strat0,SY.strat1,SY.brown,SYP.shuf0,SYP.strat0,SYP.strat1 3,4) > runs2.log 2>&1 &
wait
while ! grep -q ALL br.log; do sleep 10; done
python3 schemes.py all; python3 run.py 0 C SYP.brown 3,4 > runs0c.log 2>&1
echo FIN > fin.txt
