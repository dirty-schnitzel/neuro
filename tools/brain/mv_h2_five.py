"""PLAN-movement, measurement H, wave 2: means of 5 windows with K3 in the range; four features that K3 leaves standing (picked
AFTER looking at v2: jumps, air share, pauses, speed spread) with their class control; K3's own range by bot family.

    python tools/brain/mv_h2_five.py      (after mv_h2_features.py K1 K2 K3)
"""
import sys; sys.path.insert(0,"tools/brain")
import numpy as np, mv_h_test as T, mv_h2_test as M, mv_h_lib as H
M.use(60)
six=["REF","K1","K2","K3"]
five=lambda v:[v[i:i+5].mean() for i in range(len(v)-4)]
MOVE=[f for f in T.ALL if f in ("jumps","air_share","pauses","speed_cv","walk_share","nowalk_p50","kill_leave","lrl_k","move_share","atk_moving","nowalk_p90")]
STILL=["jumps","air_share","pauses","speed_cv"]
for nm,ref in (("REF+K",six),("+M",six+["M1","M2","M3"])):
  for fn,fs in (("all",T.ALL),("four that hold",STILL)):
    u={s:M.outside([r for r in ref if r!=s],s,fs) for s in ref}
    b={s:np.mean([M.outside([r for r in ref if r!=h],s,fs) for h in ref],0) for s in M.V2}
    ut={s:np.mean([M.outside([r for r in ref if r!=h],s,fs) for h in ref],0) for s in M.UT}
    fu=[x for v in u.values() for x in five(v)]; fb=[x for v in b.values() for x in five(v)]
    U=np.concatenate(list(u.values()));B=np.concatenate(list(b.values()))
    print(nm,fn,"5-window user max",round(max(fu),3),{s:round(max(five(v)),3) for s,v in u.items() if len(v)>4},"v2 min/p10/p50",np.percentile(fb,[0,10,50]).round(3),"n",len(fu),len(fb),"| window auc",round(H.auc(B,U),3),"utility",round(H.auc(np.concatenate(list(ut.values())),U),3),
      "| flagged >=2 of 4" if len(fs)==4 else "", ({s:round((v>=.5).mean(),3) for s,v in u.items()},round((B>=.5).mean(),3),round((np.concatenate(list(ut.values()))>=.5).mean(),3)) if len(fs)==4 else "")
# K3's own range alone, 4 features, halves
print("the four on the user's spearman (range REF+K+M)")
ref=six+["M1","M2","M3"]
g=lambda ss,fs:np.concatenate([M.outside(ref,s,fs) for s in ss])
for nm,ss in {"user spearman Line 1":T.MELEE_L1,"user spearman all":["SP","SP2","SPC"]+list(H.PLAY),"JJ2":["JJ2"],"v2 spear":T.BOTS["v2spear"],"v2 claw":["v2CLa","v2CLb","v2CLc"],"utility":M.UT}.items():
    v=g(ss,STILL); print(nm,"n",len(v),"two or more of the four outside",round((v>=.5).mean(),3),{f:round(float(np.mean((M.outside(ref,ss[0],[f])if len(ss)==1 else g(ss,[f]))>0)),2) for f in STILL})
print("K3's own range (odd / even blocks of 5), the utility brain and v2 by family")
src=T.SRC.copy(); T.SRC=src.astype("U12"); i=np.flatnonzero(src=="K3"); odd=(np.arange(len(i))//5)%2==1; T.SRC[i[odd]]="odd"; T.SRC[i[~odd]]="even"; M.MIN=8
for fn,fs in (("all",T.ALL),("the 8",M.SMALL),("the four",STILL)):
    u=np.concatenate([M.outside(["odd"],"even",fs),M.outside(["even"],"odd",fs)]); th=np.quantile(u,.95)
    f2=lambda ss:np.concatenate([(M.outside(["odd"],b,fs)+M.outside(["even"],b,fs))/2 for b in ss])
    print(fn,{k:(round(H.auc(f2(v),u),3),"at 5 %",round((f2(v)>th).mean(),3)) for k,v in {**{k:v for k,v in T.BOTS.items()},"v2claw":["v2CLa","v2CLb","v2CLc"]}.items()})
