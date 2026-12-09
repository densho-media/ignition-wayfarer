import sys, numpy as np
sys.path.insert(0,'phase3'); sys.path.insert(0,'phase2'); sys.path.insert(0,'phase4')
import case3 as cs3, failsafe3 as fs, analysis as an
d,b,hs,_=cs3.load_case(sys.argv[1],None,None,None,{},n=3)
b.attach(hs[0]['cfg']['bodies']); l,_=fs.lam_at(b,1.0); r,f=an.solve(b); u=fs.utils(b,f,1.0)
i=int(np.argmax(u[:len(b.meta)])); print(sys.argv[2] if len(sys.argv)>2 else '', 'lam',round(l,3),'umax',round(float(u.max()),2),b.meta[i]['group'], 'mass',round(b.structure_mass()[0]/1e3,1), flush=True)
