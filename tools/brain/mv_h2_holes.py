"""PLAN-movement, measurement H, wave 2: K3 checks - the no-walk stretches with the position holes kept; what the user and v2 do in
the stretches of 1.5 s or more; already walking at the last kill; K3 with and without its ground floor (node 60).

    python tools/brain/mv_h2_holes.py     (after mv_h2_features.py K1 K2 K3)
"""
import sys; sys.path.insert(0,"tools/brain")
import numpy as np, json, mv_h_lib as H, mv_h2_features as M
for n in ("REF","K1","K2","K3","M3"):
    s=M.stream(n,["K1","K2","K3"],True)
    un=(s.place=="?")|np.isnan(s.x); holes=[(a,b) for a,b in H.runs_of(un) if (b-a)*.05>=1]
    a=[(q-p)*.05 for p,q in H.runs_of(~s.walk&s.play)]
    h=np.zeros(len(s.t),bool)
    for p,q in holes: h[p:q]=True
    keys_quiet=H.near_times(s.t,s.keydown,.1,.3)|s.L|s.R|s.U|s.D|H.near_times(s.t,s.atk,.1,1.)
    keep=s.play.copy()
    for p,q in holes:
        for u,v in H.runs_of(h&~keys_quiet):
            pass
    long=np.zeros(len(s.t),bool)
    for u,v in H.runs_of(h&~keys_quiet):
        if (v-u)*.05>=3: long[u:v]=True
    keep=s.play|(h&~long)
    b=[(q-p)*.05 for p,q in H.runs_of(~s.walk&keep)]
    print(n,"holes>=1s",len(holes),"s",round(h.sum()*.05),"nowalk p50/p90/max as cut",np.percentile(a,[50,90,100]).round(2),"holes kept",np.percentile(b,[50,90,100]).round(2),"walk share",round(s.walk[s.play].mean(),3),round(s.walk[keep].mean(),3),"over 3 s /min",round(sum(x>3 for x in a)/(s.play.sum()*.05/60),2),round(sum(x>3 for x in b)/(keep.sum()*.05/60),2))
# what the user does in K3's no-walk stretches over 1.5 s, beside v2's
for grp in (["REF"],["K1"],["K2"],["K3"],["M3"],[f"v2L1{c}" for c in "abcdef"],["v2CLa","v2CLb","v2CLc"]):
    tot=at=ju=ro=idle=0; n=0; lat=[]
    for g in grp:
        s=M.stream(g,["K1","K2","K3"],True); A=H.near_times(s.t,s.atk,0,.8)
        for a,b in H.runs_of(~s.walk&s.play):
            if (b-a)*.05<1.5: continue
            n+=1; tot+=b-a; r=s.place[a:b]=="r"; ro+=r.sum(); air=s.place[a:b]=="a"; k=A[a:b]; at+=(k&~r).sum(); ju+=(air&~k).sum(); idle+=(~r&~k&~air).sum()
    print(grp[0],"stretches >=1.5 s",n,"share of them: shooting",round(at/tot,2),"in the air, no shot",round(ju/tot,2),"rope",round(ro/tot,2),"nothing",round(idle/tot,2))
e=json.load(open("F:/dev/maple-corpus/work/movement-plan/H2/events_aligned.json"))
for g in (["REF"],["K1"],["K2"],["K3"],["M3"],[f"v2L1{c}" for c in "abcdef"],["v2CLa","v2CLb","v2CLc"]):
    v=np.array([x[1] for s in g for x in e[s]["_go"]]); print(g[0],"go n",len(v),"already",round((v==0).mean(),3),"p50/p90",np.percentile(v,[50,90]).round(2),">1s",round((v>1).mean(),3))
    k=np.array([x for s in g for x in e[s]["_kill_change"]])
s=M.stream("K3",["K1","K2","K3"],True); E=M.events(s)
raw=np.array([s.rawnode[e[0]] for e in E["go"]]); v=np.array([6. if np.isnan(e[1]) else e[1] for e in E["go"]])
print("K3 go without node 60",(raw!=60).sum(),(v[raw!=60]==0).mean().round(3),np.percentile(v[raw!=60],[50,90]))
import collections; k=np.where((s.place=="s")&(s.rawnode>0),np.arange(len(s.t)),0); last=s.rawnode[np.maximum.accumulate(k)]
ok=s.play&(last!=60); print("K3 raised floors only: walk share",s.walk[ok].mean().round(3),"blind",s.walk[s.play&(last==60)].mean().round(3))
for nm,m in (("raised",last!=60),("node 60",last==60)):
    st=[(b-a)*.05 for a,b in H.runs_of(~s.walk&s.play) if m[a]]; i=np.searchsorted(s.t,s.atk).clip(0,len(s.t)-1)
    q=m[i]; mv=(np.abs(np.nan_to_num(s.v[i]))>50)|(s.place[i]=="a"); mins=(s.play&m).sum()*.05/60
    print(nm,"min",round(mins,1),"nowalk p50/p90",np.percentile(st,[50,90]).round(2),"atk moving",mv[q].mean().round(3),"air",(s.place[i]=="a")[q].mean().round(3),"jumps/min",round(sum(m[e["i"]] for e in s.jumps)/mins,1))
