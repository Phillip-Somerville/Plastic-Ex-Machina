cd /home/claude/vssm
while [ ! -f find.txt ]; do sleep 10; done
for sp in 0 1 2; do python3 fourway.py $sp LIT,S,SY,SYP,SY.brown 3,4,5,6 > f4_$sp.log 2>&1; done
echo FIN > fin4.txt
