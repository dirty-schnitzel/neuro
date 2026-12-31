"""STEPS AWAY FROM A MOB WHOSE SHOT THE BRAIN HAS JUST DECLINED (combat.py, A MOB BEHIND US), and the bot less the user in seconds to the next star, 95 %. Reads clear_close_table.py's moments.pkl.

    python tools/brain/clear_close_passed.py"""
import pickle,glob,numpy as np
from collections import Counter,defaultdict
O=r'F:\dev\maple-corpus\work\movement-plan\clear\r4\close'
M=pickle.load(open(O+r'\moments.pkl','rb')); rng=np.random.default_rng(1)
def ci(v,f):
    by=defaultdict(list)
    for m in v: by[m['minute']].append(m)
    K=list(by); return np.percentile([f([x for k in rng.integers(0,len(K),len(K)) for x in by[K[k]]]) for _ in range(800)],(2.5,97.5)).round(2)
W=lambda q:np.mean([min(m['wait'],6) for m in q]) if q else np.nan
for g in ('bot sim, the Swamp','bot sim, Line 1'):
    v=[m for m in M[g] if not m['shots_before']]
    p=[m for m in v if 'passed' in {r for (s,sd),r in m['m']['why'].items()}]
    q=[m for m in v if m not in p]
    vx=[m['case']['vx']*m['case']['steps'][0]['side'] for m in p]
    print(g,'the step is from a mob whose shot was declined:',len(p),'of',len(v),'wait %.2f'%W(p),ci(p,W),'others %.2f'%W(q),'hit',np.mean([m['hit'] for m in p]).round(2),Counter(m['what'] for m in p).most_common(4),'next star at that mob',sum(m['q']['target']==m['m']['id'] for m in p),'at its side',sum(m['at_mob'] for m in p),'gap p50',np.median([m['gap'] for m in p]),'walking on at the choice',sum(x>60 for x in vx),'came',Counter(m['cause'] for m in p).most_common(3))
    d=[pickle.load(open(f,'rb'))['figures'] for f in glob.glob(O+rf"\sim_off_{ {'S':10003111,'1':10003061}['S' if 'Swamp' in g else '1'] }_*.pkl")]
    print({k:round(np.mean([x[k] for x in d]),3) for k in ('EXP an hour','kills an hour','touches a kill','hits a minute')})
nf=lambda v:[m for m in v if m['what']!='floor']
U=lambda ks:nf([m for k in ks for m in M[k] if not m['shots_before']])
def diff(a,b):
    A,B=defaultdict(list),defaultdict(list)
    for m in a: A[m['minute']].append(m)
    for m in b: B[m['minute']].append(m)
    f=lambda D:W([x for k in rng.integers(0,len(D),len(D)) for x in D[list(D)[k]]])
    return W(a)-W(b),np.percentile([f(A)-f(B) for _ in range(800)],(2.5,97.5)).round(2)
print('Swamp sim - CF K3',diff(U(['bot sim, the Swamp']),U(['CFt','K3t'])),'- all users',diff(U(['bot sim, the Swamp']),U(['CFt','K3t','K4','K1','K2','REF','N5'])))
print('Line1 sim - K1 REF',diff(U(['bot sim, Line 1']),U(['K1','REF'])))
live=['bot live, N3','bot live, N1','bot live, N2']; print('live new - CF K3',diff(U(live),U(['CFt','K3t'])))
print('K1+REF moments a minute no floor',len(U(['K1','REF']))/(24.7+62.3))
