"""Letter h, probe: what each capture holds (mob kinds, states, hits). python tools/sim/h_probe.py"""
import sys, collections, pickle, time
sys.path[:0]=["tools/brain","."]
import mv_i0_card as I
I._clean_cap()
from capload import Cap
C=dict(K3="20261222_205124_card#0",JJ2="20261210_001917_1#0",K4="20261222_230306_card#0",M1="20261126_200826_2#0",M2="20261126_202434_4#0",N5="20261222_235309_card#0",J3="20261213_101643_2#0",J4="20261218_001422_1#0",SP="20261128_194822_4#0",L0="20261121_000219_2#0")
for s in sys.argv[1:] or C:
    t0=time.time()
    c=Cap(C[s]); 
    st=collections.Counter(); hits=collections.Counter(); prev={}; kinds=collections.Counter(); ids=collections.defaultdict(set)
    for ms in c.mobs:
        for m in ms:
            st[m[5]]+=1; ids[m[1]].add(m[0])
            if m[5]=="hit" and prev.get(m[0])!="hit": hits[m[1]]+=1
            prev[m[0]]=m[5]
    print(s,c.stay["map"],"n",c.n,"dur",round(c.dur),"kept",c.kept,"profile",getattr(c.profile,"name",None),dict(st),"hits",dict(hits),"ids",{k:len(v) for k,v in ids.items()},"players",sum(len(p)>0 for p in c.players),"me ok",round(1-__import__("numpy").isnan(c.me[:,0]).mean(),3),round(time.time()-t0,1),flush=True)
