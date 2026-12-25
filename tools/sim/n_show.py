import json,collections,sys
L=[json.loads(l) for l in open(rf"F:\dev\maple-corpus\work\simulator-plan\n\numbers_{sys.argv[1]}.jsonl")]
c=collections.OrderedDict()
for r in L:
    if r["v"] is None: continue
    k=(r["v"],r["c"],round(r["mx"]/12)); c.setdefault(k,[]).append(r)
for k,v in c.items(): print(k,len(v),v[0]["t"],v[-1]["t"],[z["Y"] for z in v[:6]],[z["X"] for z in v[:3]],"e",v[0]["e"],max(z["e"] for z in v))
