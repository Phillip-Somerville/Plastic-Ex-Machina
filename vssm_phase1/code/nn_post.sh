cd /home/claude/vssm
while [ ! -f nn/fin.txt ]; do sleep 10; done
python3 nn_gen.py lit_untied_LIT_cad0_s0 lit_tied_LIT_cad0_s0 lit_comp_LIT_cad0_s0 asym_SY_cad0_s0 asym_SYP_cad0_s0 asym_SY.brown_cad0_s0 hier_SY_cad0_s0 hier_SY.brown_cad0_s0 > nn/gen.log 2>&1
for m in lit_untied_LIT_cad0_s0 lit_tied_LIT_cad0_s0 asym_SY_cad0_s0 asym_SYP_cad0_s0; do python3 nn_interp.py $m >> nn/interp.log 2>&1; done
echo FIN > nn/post.txt
