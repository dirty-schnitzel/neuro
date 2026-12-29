"""HOW MANY OF THE MOMENTS (clear_close_table.py) ARE A MOB THAT DIES HALF A SECOND LATER, how many follow a hit.

    python tools/brain/clear_close_dying.py"""
import sys,glob,bisect; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import numpy as np
import clear_close_table as T
from collections import Counter
def dies(h,m,s=0.5):
    now=[r[h.clock] for r in h.rows]; i=bisect.bisect_right(now,m['t0']+.01); j=bisect.bisect_left(now,m['u']+s)
    for r in h.rows[i:j]:
        q=next((k for k in r[8] if k[0]==m['m']['id']),None)
        if q is not None and not q[5]: return True
    return False
def thrown(h,m): return bool(((h.hits>m['u']-0.9)&(h.hits<=m['u']+0.05)).any())
for g,H in (('user swamp',[T.user(s) for s in('CFt','K3t')]),('user rest',[T.user(s) for s in('K4','K1','K2','REF','N5')]),*[('sim '+w,[T.sim(f) for f in sorted(glob.glob(str(T.OUT/f'sim_off_{m}_*.pkl')))]) for m,w in T.MAPS.items()]):
    M=[(h,m) for h in H for m in T.moments(h) if not m['shots_before']]; mins=sum(h.minutes for h in H)
    d=[dies(h,m) for h,m in M]; t=[thrown(h,m) for h,m in M]
    f=lambda q: f"{len(q)} = {len(q)/mins:.2f}/min, wait {np.mean([min(m['wait'],6) for _,m in q]):.2f}, hit {np.mean([m['hit'] for _,m in q]):.2f}"
    print(g,len(M),'| its mob dies within .5 s:',f([x for x,k in zip(M,d) if k]),'| a hit in the .9 s before:',f([x for x,k in zip(M,t) if k and 1]),'| neither',f([x for x,k,l in zip(M,d,t) if not k and not l]))
    print('    casts a minute %.1f, kills a minute %.1f; steps wait of dying ones by kind'%(sum(len(h.casts) for h in H)/mins,sum(h.kills for h in H)/mins),Counter(m['what'] for (h,m),k in zip(M,d) if k).most_common(5))
