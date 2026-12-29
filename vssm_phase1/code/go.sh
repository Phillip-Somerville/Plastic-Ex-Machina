cd /home/claude/vssm
for sp in 0 1 2; do python3 run.py $sp A LIT,LIT+cad,S,Y,P,SY,SYP,S+cad,Y+cad,P+cad,SY+cad,SYP+cad 2,3,4,5; python3 run.py $sp B S.shuf0,S.shuf1,S.shuf2,S.strat0,S.strat1,S.strat2,S.brown,SY.shuf0,SY.shuf1,SY.shuf2,SY.strat0,SY.strat1,SY.strat2,SY.brown,SYP.shuf0,SYP.shuf1,SYP.shuf2,SYP.strat0,SYP.strat1,SYP.strat2 3,4; done > runs.log 2>&1
echo FIN >> runs.log
