"""WHERE THE BOT'S TIME GOES IN A STEP CHOSEN WITH NO SHOT ON OFFER (simulated; clear_close_table.py's moments): is a shot on offer at the place the step promised one (`need`), what the mob did meanwhile, and the user's
own time beside the walk. Run after clear_close.py.

    python tools/brain/clear_close_parts.py"""
import sys,glob,bisect; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import numpy as np
import clear_close_table as T
from collections import Counter,defaultdict
V=162.5; rng=np.random.default_rng(1)
def ci(rows,f):
    by=defaultdict(list)
    for r in rows: by[r['min']].append(r)
    K=list(by); return np.percentile([f([x for k in rng.integers(0,len(K),len(K)) for x in by[K[k]]]) for _ in range(600)],(2.5,97.5)).round(2)
for mp,w in T.MAPS.items():
    R=[]; mins=0
    for f in sorted(glob.glob(str(T.OUT/f'sim_off_{mp}_*.pkl'))):
        h=T.sim(f); mins+=h.minutes; M=[m for m in T.moments(h) if not m['shots_before']]
        now=[r[1] for r in h.rows]
        for m in M:
            if m['what'] not in('step, shot back','walk on'): continue
            sd=-m['side'] if m['off']>0 else m['side']
            s=next((s for s in m['case']['steps'] if s['side']==sd),None)
            if s is None: continue
            tc=m['q']['t']; a=bisect.bisect_right(now,m['t0']+.01); b=bisect.bisect_left(now,tc)
            on=next((i for i in range(a,b) if h.rows[i][7]=='s' and now[i]>=h.rows[i][6]-0.2),None)
            x0=h.x[min(len(h.t)-1,int(np.searchsorted(h.t,m['u'])))]
            # the look at which `need` is walked
            j=next((i for i in range(a,b) if h.rows[i][2] is not None and (h.rows[i][2]-m['case']['x_cast'])*s['side']>=s['need']-3),None)
            mob0=m['case']['x_cast']+m['m']['dx']; mv=None; gone=None
            if j is not None:
                q=next((k for k in h.rows[j][8] if k[0]==m['m']['id']),None)
                gone= q is None or q[6]<1 or not q[5]
                mv=None if q is None else (q[2]-mob0)*s['side']
            R.append(dict(min=m['minute'],wait=m['wait'],need=s['need'],off=m['off'],on=None if on is None else max(0,now[on]-m['u']),rest=None if on is None else tc-max(now[on],m['u']),there=None if j is None else max(0,now[j]-m['u']),shot_there=None if j is None else any(h.rows[k][7]=='s' for k in range(j,min(b,j+2))),gone=gone,mv=mv,hit=m['hit'],good=m['good'],anchor=0))
    A=[r for r in R if r['on'] is not None]
    print(w,len(R),f'{len(R)/mins:.2f}/min','to the shot on offer mean %.2f p50 %.2f; from there to the star mean %.2f p50 %.2f p10 %.2f p90 %.2f'%(np.mean([r['on'] for r in A]),np.median([r['on'] for r in A]),*[f([r['rest'] for r in A]) for f in (np.mean,np.median,lambda v:np.percentile(v,10),lambda v:np.percentile(v,90))]),'need/v mean %.2f'%np.mean([r['need']/V for r in R]))
    J=[r for r in R if r['there'] is not None]
    print('   reached the promised place:',len(J),'a shot on offer there',sum(r['shot_there'] for r in J),'; none there:',Counter('mob dead or doomed' if r['gone'] else 'mob came after us >15 px' if r['mv'] is not None and r['mv']>15 else 'mob went away >15' if r['mv'] is not None and r['mv']<-15 else 'mob stood' for r in J if not r['shot_there']))
    for n,g in (('shot there',[r for r in J if r['shot_there']]),('none there',[r for r in J if not r['shot_there']])):
        print('     ',n,len(g),'wait mean %.2f'%np.mean([r['wait'] for r in g]),ci(g,lambda q:np.mean([r['wait'] for r in q])),'walked p50 %.0f need p50 %.0f'%(np.median([r['off'] for r in g]),np.median([r['need'] for r in g])),'hit %.2f'%np.mean([r['hit'] for r in g]))
    ov=lambda q:np.mean([r['wait']-r['need']/V for r in q])
    print('   wait - need/v mean %.2f'%ov(R),ci(R,ov))
U=[]
for s in ('CFt','K3t','K4','K1','K2','REF','N5'):
    h=T.user(s)
    U+=[dict(min=m['minute'],o=m['wait']-m['off']/V,w=m['wait']) for m in T.moments(h) if not m['shots_before'] and m['what'] in('step, shot back','walk on')]
print('user wait - walked/v mean %.2f'%np.mean([r['o'] for r in U]),ci(U,lambda q:np.mean([r['o'] for r in q])),'wait %.2f'%np.mean([r['w'] for r in U]),ci(U,lambda q:np.mean([r['w'] for r in q])),len(U))
