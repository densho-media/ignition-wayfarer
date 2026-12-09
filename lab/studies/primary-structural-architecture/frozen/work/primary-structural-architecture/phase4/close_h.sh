#!/bin/bash
# usage: close_h.sh <start hardened closure> <tag> <snapshot file in inputs/> <mats key>
# robust re-closure on the snapshot -> WSI hardening + sized hard groups copied from the start -> strength sizing -> per-event bypass -> strength sizing -> handoff
cd /home/user/ignition-wayfarer/work/primary-structural-architecture
D=/tmp/claude-0/-home-user/894e668f-0c77-55bf-bc0a-e95b93f77862/scratchpad; export OMP_NUM_THREADS=1
H0=$1; T=$2; SNAP=$3; MK=$4; L=$D/close_$T.log
python3 phase4/robust_close4.py $H0 ${T}_r $MK work/primary-structural-architecture/inputs/$SNAP > $L 2>&1
python3 $D/addhard.py results/p3_closure/${T}_r.json $H0 ${T}_h >> $L 2>&1
C=results/p3_closure/${T}_h.json
python3 phase4/harden_size4.py $C --all --passes 10 >> $L 2>&1
python3 phase4/bypass4.py $C --tag $T --events --stations -55.25 0.75 56.75 --lam-dmg 1.35 --passes 12 --cap 1.25 >> $L 2>&1
C=results/p3_closure/$T.json
python3 phase4/harden_size4.py $C --all --passes 10 >> $L 2>&1
python3 $D/hlam.py $C final >> $L 2>&1
python3 phase3/handoff3.py $C >> $L 2>&1
python3 phase4/export_members4.py $C >> $L 2>&1
echo CLOSEDONE >> $L
